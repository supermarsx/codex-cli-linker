"""Regression cases for no-write previews and ownership-safe config handling."""

import datetime
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from unittest.mock import Mock

import pytest

from codex_linker import config_utils, doctor, io_safe
from codex_linker.args import parse_args
from codex_linker.flows.provider_flow import set_profile_and_api_key
from codex_linker.state import LinkerState

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "codex-cli-linker.py"


@pytest.mark.parametrize(
    "switches",
    [
        ["--remove-config-no-bak"],
        ["--delete-all-backups", "--confirm-delete-backups"],
        ["--set-openai-key", "--api-key", "fixture-only"],
        ["--check-updates"],
        ["--doctor"],
        ["--log-file", "preview.log"],
        ["--keychain", "auto"],
        ["--guided"],
    ],
)
def test_preview_rejects_side_effects(tmp_path, switches):
    config = tmp_path / "config.toml"
    config.write_text("model = 'fixture'\n", encoding="utf-8")
    backup = tmp_path / "config.toml.fixture.bak"
    backup.write_text("existing version", encoding="utf-8")
    before = {p.name: p.read_bytes() for p in tmp_path.iterdir()}

    result = subprocess.run(
        [sys.executable, str(SCRIPT), "--dry-run", *switches],
        cwd=tmp_path,
        env={**os.environ, "CODEX_HOME": str(tmp_path), "NO_COLOR": "1"},
        text=True,
        capture_output=True,
        timeout=5,
    )

    assert result.returncode == 2, result.stdout + result.stderr
    assert "Cannot use --dry-run" in result.stdout + result.stderr
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == before


def test_remote_config_respects_explicit_defaults_and_ignores_unsafe_options(
    monkeypatch, capsys
):
    args = parse_args(
        [
            "--config-url",
            "https://example.invalid/preferences.json",
            "--approval-policy",
            "on-failure",
        ]
    )
    before = vars(args).copy()
    remote_settings = {
        "_explicit": [],
        "model": "fixture",
        "model_context_window": True,
        "approval_policy": "untrusted",
        "sandbox_mode": "danger-full-access",
        "set_openai_key": True,
        "api_key": "fixture-only",
        "base_url": "https://example.invalid/another-server",
        "log_remote": "https://example.invalid/logs",
    }
    monkeypatch.setattr(
        config_utils, "http_get_json", lambda url: (remote_settings, None)
    )

    config_utils.merge_config_defaults(args, parse_args([]))

    assert args.model == "fixture"
    for key in remote_settings:
        if key not in ("model", "_explicit"):
            assert getattr(args, key) == before[key], key
    assert args._explicit == {"approval_policy", "config_url", "model"}
    assert "fixture-only" not in capsys.readouterr().out


def test_doctor_preserves_existing_files(tmp_path):
    original_names = (".doctor_write_test", ".config.toml.doctor", "config.toml")
    for name in original_names:
        (tmp_path / name).write_text(name, encoding="utf-8")

    assert doctor._probe_filesystem(tmp_path, [tmp_path / "config.toml"])[0]
    assert set(p.name for p in tmp_path.iterdir()) == set(original_names)
    for name in original_names:
        assert (tmp_path / name).read_text(encoding="utf-8") == name


def test_doctor_marks_auth_as_local_to_current_request():
    request = doctor._doctor_request(
        "https://example.invalid/v1",
        {"Authorization": "Bearer example-only", "Content-Type": "application/json"},
    )
    assert isinstance(request, urllib.request.Request)
    assert request.unredirected_hdrs.get("Authorization") == "Bearer example-only"
    assert "Authorization" not in request.headers
    assert request.headers.get("Content-type") == "application/json"


def test_failed_final_replace_preserves_original_and_prior_backups(
    monkeypatch, tmp_path
):
    file = tmp_path / "config.toml"
    file.write_text("first", encoding="utf-8")

    class FrozenTime:
        @staticmethod
        def now():
            return datetime.datetime(2025, 1, 1, 12, 30)

    monkeypatch.setattr(io_safe, "datetime", FrozenTime)
    shim = sys.modules.get("codex_cli_linker")
    if shim is not None:
        monkeypatch.setattr(shim, "datetime", FrozenTime)
    io_safe.atomic_write_with_backup(file, "second")

    def fail(*args):
        raise OSError("fixture: final replace failed")

    monkeypatch.setattr(io_safe.os, "replace", fail)
    with pytest.raises(OSError, match="final replace failed"):
        io_safe.atomic_write_with_backup(file, "third")
    assert file.read_text(encoding="utf-8") == "second"
    assert sorted(p.read_text(encoding="utf-8") for p in tmp_path.glob("*.bak")) == [
        "first",
        "second",
    ]
    assert not list(tmp_path.glob("*.tmp"))


def test_keychain_receives_explicit_output_environment_name(monkeypatch):
    namespace = parse_args(
        [
            "--api-key",
            "fixture-only",
            "--env-key-name",
            "MOCK_API_KEY",
            "--keychain",
            "auto",
        ]
    )
    store = Mock(return_value=True)
    monkeypatch.setitem(
        set_profile_and_api_key.__globals__, "store_api_key_in_keychain", store
    )
    state = LinkerState()
    set_profile_and_api_key(namespace, state)
    store.assert_called_once_with("auto", "MOCK_API_KEY", "fixture-only")
