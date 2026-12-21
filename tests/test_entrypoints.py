import importlib
import os
import subprocess
import sys
from pathlib import Path


def test_pkg_main_does_not_depend_on_legacy_shim(tmp_path):
    root = Path(__file__).resolve().parents[1]
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from codex_linker import main; raise SystemExit(main())",
            "--help",
        ],
        env={
            **os.environ,
            "PYTHONPATH": str(root / "src"),
            "CODEX_HOME": str(tmp_path),
        },
        cwd=tmp_path,
        text=True,
        capture_output=True,
        check=False,
        timeout=5,
    )
    assert result.returncode == 0, (result.stdout, result.stderr)
    assert "--dry-run" in result.stdout
    assert not list(tmp_path.iterdir())


def test_pkg_main_propagates_cli_exit_code(monkeypatch, tmp_path):
    pkg = importlib.import_module("codex_linker")
    flow = importlib.import_module("codex_linker.main_flow")
    monkeypatch.setattr(flow, "main", lambda: 2)
    assert pkg.main() == 2


def test_cli_facade_exports():
    impl = importlib.import_module("codex_linker.impl")
    cli = importlib.import_module("codex_linker.cli")
    assert cli.main is impl.main
