#!/usr/bin/env python3
"""Stage distro-Python packages from an exact, independently checksum-verified wheel."""

import argparse
import configparser
from email.parser import BytesParser
import hashlib
import io
from pathlib import Path
import re
import stat
import subprocess
import tempfile
import zipfile

NAME = "codex-cli-linker"
BASE = "/usr/lib/codex-cli-linker"
WRAPPER = b"""#!/usr/bin/python3 -I
import sys
sys.path.insert(0, "/usr/lib/codex-cli-linker")
from codex_linker import main
raise SystemExit(main())
"""


def verified_wheel(raw, version, expected_hash):
    if (
        not re.fullmatch(r"[a-fA-F0-9]{64}", expected_hash)
        or hashlib.sha256(raw).hexdigest() != expected_hash.lower()
    ):
        raise ValueError("Wheel does not match the independently verified SHA256")
    prefix = f"codex_cli_linker-{version}"
    dist = f"{prefix}.dist-info/"
    data_license = f"{prefix}.data/data/share/licenses/{NAME}/license.md"
    limit = 16_000_000
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        checked = {}
        for item in z.infolist():
            name = item.filename
            parts = name.split("/")
            if (
                item.orig_filename != name
                or not re.fullmatch(r"[A-Za-z0-9._/-]+", name)
                or any(part in {"", ".", ".."} for part in parts)
                or stat.S_IFMT(item.external_attr >> 16) not in {0, stat.S_IFREG}
                or name in checked
                or item.file_size > limit
            ):
                raise ValueError("Unsafe wheel member")
            limit -= item.file_size
            if (
                re.fullmatch(
                    r"codex_linker/(?:[A-Za-z_][A-Za-z0-9_]*/)*[A-Za-z_][A-Za-z0-9_]*\.py",
                    name,
                )
                or re.fullmatch(re.escape(dist) + r"(?:[^/]+|licenses/[^/]+)", name)
                or name == data_license
            ):
                checked[name] = z.read(item)
            else:
                raise ValueError(f"Unexpected wheel member: {name}")
    metadata = BytesParser().parsebytes(checked[dist + "METADATA"])
    wheel = BytesParser().parsebytes(checked[dist + "WHEEL"])
    if metadata.get_all("Name") != [NAME] or metadata.get_all("Version") != [version]:
        raise ValueError("Wheel metadata does not match the requested project/version")
    # Optional test/dev extras are deliberately not installed.
    for req in metadata.get_all("Requires-Dist", []):
        if not re.fullmatch(
            r"""[^;]+;\s*(?:\(\s*)?(?:python_version\s*(?:[<>]=?|==|!=)\s*['"][\d.]+['"]\s+and\s+)?extra\s*==\s*['"]dev['"](?:\s*\))?""",
            req,
        ):
            raise ValueError("Wheel declares an unexpected runtime dependency")
    if wheel.get_all("Root-Is-Purelib") != ["true"] or wheel.get_all("Tag") != [
        "py3-none-any"
    ]:
        raise ValueError("Expected a universal pure-Python wheel")
    if metadata.get_all("Requires-Python") not in ([">=3.8"], [">=3.10"], [">=3.11"]):
        raise ValueError("Unexpected wheel Python requirement")
    parser = configparser.ConfigParser(interpolation=None)
    parser.read_string(checked[dist + "entry_points.txt"].decode())
    if parser.sections() != ["console_scripts"] or dict(parser["console_scripts"]) != {
        NAME: "codex_linker:main"
    }:
        raise ValueError("Unexpected wheel entry point")
    if "codex_linker/__init__.py" not in checked:
        raise ValueError("Missing import package")
    license_text = checked.pop(data_license)
    if not license_text.strip():
        raise ValueError("Missing project license")
    return checked, license_text


def write(path, content, mode=0o644):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    path.chmod(mode)


def run(*args):
    subprocess.run([str(x) for x in args], check=True)


def build(a):
    if not re.fullmatch(
        r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*))?", a.version
    ):
        raise ValueError("Expected a numeric project release version")
    if a.wheel.name != f"codex_cli_linker-{a.version}-py3-none-any.whl":
        raise ValueError("Expected the exact published universal wheel")
    items, license_text = verified_wheel(a.wheel.read_bytes(), a.version, a.sha256)
    with tempfile.TemporaryDirectory() as scratch:
        tmp = Path(scratch)
        deb_name = f"{NAME}_{a.version}_all.deb"
        rpm_name = f"{NAME}-{a.version}-1.noarch.rpm"
        if a.format in ("deb", "both"):
            tree = tmp / "deb"
            for name, body in items.items():
                write(tree / BASE.lstrip("/") / name, body)
            write(tree / "usr/bin" / NAME, WRAPPER, 0o755)
            write(tree / "usr/share/doc" / NAME / "copyright", license_text)
            write(
                tree / "DEBIAN/control",
                (
                    f"Package: {NAME}\nVersion: {a.version}\nArchitecture: all\n"
                    "Maintainer: Codex CLI Linker maintainers <supermarsx@users.noreply.github.com>\nSection: utils\nPriority: optional\n"
                    "Depends: python3 (>= 3.11)\n"
                    "Description: Configuration tool for linking Codex CLI to compatible servers\n"
                ).encode(),
            )
            run("dpkg-deb", "--root-owner-group", "--build", tree, tmp / deb_name)
        if a.format in ("rpm", "both"):
            top = tmp / "rpm"
            tree = top / "SOURCES/payload"
            for name, body in items.items():
                write(tree / BASE.lstrip("/") / name, body)
            write(tree / "usr/bin" / NAME, WRAPPER, 0o755)
            write(tree / "usr/share/licenses" / NAME / "license.md", license_text)
            spec = f"""Name: {NAME}
Version: {a.version}
Release: 1
Summary: Configuration tool for linking Codex CLI to compatible servers
License: MIT
BuildArch: noarch
Requires: python3 >= 3.11
%description
Configuration tool for linking Codex CLI to compatible servers.
%install
mkdir -p "%{{buildroot}}"
cp -a "%{{_sourcedir}}/payload/." "%{{buildroot}}/"
%files
/usr/bin/{NAME}
{BASE}
%license /usr/share/licenses/{NAME}/license.md
"""
            write(top / "SPECS/package.spec", spec.encode())
            run(
                "rpmbuild",
                "-bb",
                "--define",
                f"_topdir {top}",
                "--define",
                "__os_install_post %{nil}",
                top / "SPECS/package.spec",
            )
            source = top / "RPMS/noarch" / rpm_name
            write(tmp / rpm_name, source.read_bytes())
        a.out.mkdir()
        for filename in (deb_name, rpm_name):
            if (tmp / filename).exists():
                write(a.out / filename, (tmp / filename).read_bytes())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--version", required=True)
    p.add_argument("--wheel", type=Path, required=True)
    p.add_argument("--sha256", required=True)
    p.add_argument("--format", choices=("deb", "rpm", "both"), default="both")
    p.add_argument("--out", type=Path, required=True, help="New directory for output")
    build(p.parse_args())
