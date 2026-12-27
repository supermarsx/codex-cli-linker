"""Synthetic release-contract checks; no remote GitHub writes."""

import hashlib
import importlib.util
from pathlib import Path

import pytest

release_spec = importlib.util.spec_from_file_location(
    "release_gate", Path(__file__).resolve().parents[1] / "scripts/ci/release_gate.py"
)
gate = importlib.util.module_from_spec(release_spec)
release_spec.loader.exec_module(gate)


def test_release_requires_increasing_stable_version():
    assert not gate.plan("0.2.0", "0.2.0")
    assert not gate.plan("0.2.0", "0.1.99")
    assert gate.plan("0.2.0", "0.2.1")
    with pytest.raises(ValueError):
        gate.plan("0.2.0", "0.2.1rc1")


@pytest.fixture
def packages(tmp_path):
    source = tmp_path / "packages"
    for group, filename in gate.BINARIES.items():
        path = source / group / filename
        path.parent.mkdir(parents=True)
        path.write_text(filename, encoding="utf-8")
    python = source / "python-dist"
    python.mkdir()
    for filename in [
        "codex_cli_linker-0.2.1-py3-none-any.whl",
        "codex_cli_linker-0.2.1.tar.gz",
    ]:
        (python / filename).write_text(filename, encoding="utf-8")
    distro = source / "linux-dist"
    distro.mkdir()
    for filename in [
        "codex-cli-linker_0.2.1_all.deb",
        "codex-cli-linker-0.2.1-1.noarch.rpm",
    ]:
        (distro / filename).write_text(filename, encoding="utf-8")
    return source


def test_manifest_and_receipt_require_all_exact_digests(tmp_path, packages):
    out = tmp_path / "out"
    gate.stage(packages, out, "0.2.1")
    assert len(list(out.iterdir())) == 11
    assets = [
        {"name": p.name, "size": p.stat().st_size, "digest": "sha256:" + gate.digest(p)}
        for p in out.iterdir()
    ]
    doc = {"tag_name": "v0.2.1", "draft": True, "prerelease": False, "assets": assets}
    gate.verify_draft(out, doc, "0.2.1")
    assets[0]["digest"] = "sha256:" + hashlib.sha256(b"wrong").hexdigest()
    with pytest.raises(ValueError, match="Uploaded assets"):
        gate.verify_draft(out, doc, "0.2.1")


def test_missing_native_artifact_cannot_stage(tmp_path, packages):
    archive = packages / "native-windows-arm64"
    for member in archive.iterdir():
        member.unlink()
    with pytest.raises(ValueError, match="Incorrect package inventory"):
        gate.stage(packages, tmp_path / "out", "0.2.1")
    assert not (tmp_path / "out").exists()


def test_calendar_allocation_and_stamping(tmp_path):
    base = "base"
    rows = [
        "third 1798761600",
        "second 1767225600",
        "first 1767225600",
        "base 1767225600",
    ]
    assert gate.allocate(rows[2:], base) == "26.1"
    assert gate.allocate(rows[1:], base) == "26.2"
    assert gate.allocate(rows, base) == "27.1"
    with pytest.raises(ValueError):
        gate.allocate(rows, "missing")
    project = tmp_path / "pyproject.toml"
    project.write_text('[project]\nname = "codex-cli-linker"\nversion = "0.2.0"\n')
    gate.stamp(project, "26.1")
    assert gate.package_version(project.read_text()) == "26.1"


def test_missing_distro_package_cannot_stage(tmp_path, packages):
    (packages / "linux-dist" / "codex-cli-linker_0.2.1_all.deb").unlink()
    with pytest.raises(ValueError, match="Incorrect package inventory"):
        gate.stage(packages, tmp_path / "out", "0.2.1")
    assert not (tmp_path / "out").exists()
