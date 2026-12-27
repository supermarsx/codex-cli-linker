"""Packaging checks use inert wheel contents only."""

import hashlib
import importlib.util
import io
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
import zipfile

import pytest

SPEC = importlib.util.spec_from_file_location(
    "linux_wheel_release",
    Path(__file__).resolve().parents[1] / "packaging/linux_wheel_release.py",
)
assert SPEC and SPEC.loader
PACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(PACK)

VERSION = "26.5"
STEM = "codex_cli_linker-" + VERSION
PAYLOAD = b'raise Exception("fixture must never execute")'


def wheel(extra=None, requirement=None):
    f = io.BytesIO()
    with zipfile.ZipFile(f, "w") as z:
        z.writestr("codex_linker/__init__.py", PAYLOAD)
        metadata = (
            "Name: codex-cli-linker\n"
            f"Version: {VERSION}\n"
            "Requires-Python: >=3.8\n"
        )
        if requirement:
            metadata += f"Requires-Dist: {requirement}\n"
        z.writestr(STEM + ".dist-info/METADATA", metadata)
        z.writestr(
            STEM + ".dist-info/WHEEL", "Root-Is-Purelib: true\nTag: py3-none-any\n"
        )
        z.writestr(
            STEM + ".dist-info/entry_points.txt",
            "[console_scripts]\ncodex-cli-linker = codex_linker:main\n",
        )
        z.writestr(
            STEM + ".data/data/share/licenses/codex-cli-linker/license.md",
            "MIT fixture",
        )
        if extra:
            z.writestr(extra, "unexpected")
    return f.getvalue()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def test_approved_dev_extra_and_checksum():
    good = wheel(requirement='black; python_version >= "3.10" and extra == "dev"')
    items, license_text = PACK.verified_wheel(good, VERSION, digest(good))
    assert items["codex_linker/__init__.py"] == PAYLOAD
    assert license_text == b"MIT fixture"
    with pytest.raises(ValueError, match="SHA256"):
        PACK.verified_wheel(good, VERSION, "0" * 64)


@pytest.mark.parametrize(
    "raw",
    [
        wheel(extra="../escape"),
        wheel(extra="codex_linker/module.so"),
        wheel(requirement="requests"),
    ],
)
def test_reject_unsafe_wheel(raw):
    with pytest.raises(ValueError):
        PACK.verified_wheel(raw, VERSION, digest(raw))


@pytest.mark.skipif(shutil.which("dpkg-deb") is None, reason="dpkg-deb not available")
def test_real_deb_metadata_and_extraction(tmp_path):
    w = tmp_path / (STEM + "-py3-none-any.whl")
    raw = wheel()
    w.write_bytes(raw)
    out = tmp_path / "out"
    PACK.build(
        SimpleNamespace(
            version=VERSION, wheel=w, sha256=digest(raw), out=out, format="deb"
        )
    )
    deb = out / f"codex-cli-linker_{VERSION}_all.deb"
    control = subprocess.check_output(["dpkg-deb", "-f", str(deb)], text=True)
    assert "Architecture: all" in control
    assert "Depends: python3 (>= 3.11)" in control
    tree = tmp_path / "unpacked"
    subprocess.run(["dpkg-deb", "-x", str(deb), str(tree)], check=True)
    launcher = tree / "usr/bin/codex-cli-linker"
    assert launcher.read_bytes() == PACK.WRAPPER
    assert launcher.stat().st_mode & 0o777 == 0o755
    assert (
        tree / "usr/lib/codex-cli-linker/codex_linker/__init__.py"
    ).read_bytes() == PAYLOAD
    assert (
        tree / "usr/share/doc/codex-cli-linker/copyright"
    ).read_bytes() == b"MIT fixture"
