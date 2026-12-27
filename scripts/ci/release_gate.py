"""Plan stable releases and validate exact package artifact inventories."""

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tomllib
from datetime import datetime, timezone
from pathlib import Path

BINARIES = {
    f"native-{system}-{arch}": f"codex-cli-linker-{system}-{arch}{suffix}"
    for system, suffix in (("windows", ".exe"), ("macos", ""), ("linux", ""))
    for arch in ("x64", "arm64")
}
PART = r"(?:0|[1-9][0-9]*)"
VERSION = re.compile(rf"{PART}\.{PART}(?:\.{PART})?\Z")
CALENDAR_VERSION = re.compile(r"[1-9][0-9]\.[1-9][0-9]*\Z")
BASELINE = "c90e5fe903fe3731033b82dd814e9069fc9c4099"


def allocate(rows, baseline=BASELINE):
    years = []
    for row in rows:
        sha, stamp = row.split()
        if sha == baseline:
            break
        years.append(datetime.fromtimestamp(int(stamp), timezone.utc).year)
    else:
        raise ValueError("Calendar baseline missing from first-parent history")
    if not years or not 2010 <= years[0] <= 2099 or years[0] < max(years):
        raise ValueError("Invalid or regressing release year")
    return f"{years[0] % 100:02d}.{years.count(years[0])}"


def stamp(path, version):
    if not CALENDAR_VERSION.fullmatch(version):
        raise ValueError("Expected YY.N")
    source = path.read_text(encoding="utf-8")
    previous = package_version(source)
    pattern = rf'(\[project\][^\[]*?\nversion = "){re.escape(previous)}(")'
    updated, count = re.subn(pattern, lambda m: m[1] + version + m[2], source)
    if count != 1 or package_version(updated) != version:
        raise ValueError("Cannot safely stamp project version")
    path.write_text(updated, encoding="utf-8")


def number(value):
    if not isinstance(value, str) or not VERSION.fullmatch(value):
        raise ValueError(f"Expected stable YY.N or legacy X.Y.Z version: {value!r}")
    return tuple(map(int, value.split(".")))


def package_version(src):
    value = tomllib.loads(src)["project"]["version"]
    number(value)
    return value


def plan(before, after):
    return number(after) > number(before)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def stage(source, destination, version):
    number(version)
    expected = {group: {asset} for group, asset in BINARIES.items()}
    expected["python-dist"] = {
        f"codex_cli_linker-{version}-py3-none-any.whl",
        f"codex_cli_linker-{version}.tar.gz",
    }
    expected["linux-dist"] = {
        f"codex-cli-linker_{version}_all.deb",
        f"codex-cli-linker-{version}-1.noarch.rpm",
    }
    if {p.name for p in source.iterdir()} != set(expected):
        raise ValueError("Artifact groups do not match the release matrix")
    files = []
    for group, names in expected.items():
        path = source / group
        if not path.is_dir() or path.is_symlink():
            raise ValueError(f"Artifact group is not a real directory: {group}")
        members = list(path.iterdir())
        if {p.name for p in members} != names:
            raise ValueError(f"Incorrect package inventory in {group}")
        for p in members:
            if p.is_symlink() or not p.is_file() or p.stat().st_size == 0:
                raise ValueError(f"Artifact is missing or empty: {p.name}")
            files.append(p)
    destination.mkdir()
    with (destination / "SHA256SUMS.txt").open(
        "x", encoding="ascii", newline="\n"
    ) as out:
        for path in sorted(files, key=lambda p: p.name):
            dest = destination / path.name
            shutil.copyfile(path, dest)
            out.write(f"{digest(dest)}  {dest.name}\n")


def verify_draft(directory, response, version):
    if (
        response.get("tag_name") != f"v{version}"
        or response.get("draft") is not True
        or response.get("prerelease") is not False
    ):
        raise ValueError("Draft metadata doesn't match expected stable tag")
    expected = {
        p.name: (p.stat().st_size, "sha256:" + digest(p)) for p in directory.iterdir()
    }
    assets = response["assets"]
    actual = {a["name"]: (a["size"], a["digest"]) for a in assets}
    if len(assets) != len(expected) or actual != expected:
        raise ValueError("Uploaded assets do not match the verified local inventory")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=("plan", "stamp", "stage", "verify"))
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path, nargs="?")
    parser.add_argument("--target")
    args = parser.parse_args()
    version = package_version(Path("pyproject.toml").read_text(encoding="utf-8"))
    if args.step == "plan":
        event = json.loads(args.source.read_text(encoding="utf-8"))
        before = event.get("before", "")
        if not re.fullmatch(r"[a-f0-9]{40}", before) or before == "0" * 40:
            raise SystemExit("Expected previous main commit")
        head = event.get("after", "")
        if (
            not re.fullmatch(r"[a-f0-9]{40}", head)
            or head
            != subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
        ):
            raise SystemExit("Expected the exact triggering checkout")
        history = subprocess.check_output(
            ["git", "log", "--first-parent", "--format=%H %ct", head], text=True
        )
        print(f"version={allocate(history.splitlines())}\nrelease=true")
    elif args.step == "stamp":
        stamp(Path("pyproject.toml"), str(args.source))
    elif args.step == "stage":
        stage(args.source, args.destination, version)
    else:
        draft = json.loads(args.destination.read_text(encoding="utf-8"))
        if args.target is not None and draft.get("target_commitish") != args.target:
            raise ValueError("Draft targets a different commit")
        verify_draft(
            args.source,
            draft,
            version,
        )


if __name__ == "__main__":
    main()
