"""Semantic checks for modern Codex configuration and diagnostics."""

import tomllib

import pytest

from codex_linker import doctor
from codex_linker.args import parse_args
from codex_linker.emit import to_toml
from codex_linker.render import build_config_dict
from codex_linker.state import LinkerState


def test_default_config_is_responses_and_keeps_root_and_tui_separate():
    args = parse_args(
        [
            "--provider",
            "fixture",
            "--profile",
            "work.laptop",
            "--model",
            "fictional-model",
        ]
    )
    state = LinkerState(
        base_url="http://127.0.0.1:1234/v1", provider="fixture", profile="work.laptop"
    )
    config = build_config_dict(state, args)
    config["profiles"]["work.laptop"]["disable_response_storage"] = False
    parsed = tomllib.loads(to_toml(config))

    assert parsed["model_providers"]["fixture"]["wire_api"] == "responses"
    assert parsed["profile"] == "work.laptop"
    assert parsed["preferred_auth_method"] == "apikey"
    assert "profile" not in parsed["tui"]
    assert parsed["profiles"]["work.laptop"]["disable_response_storage"] is False


@pytest.mark.parametrize(
    ("response", "error", "valid"),
    [
        (
            {
                "status": "completed",
                "output": [
                    {
                        "type": "message",
                        "content": [{"type": "output_text", "text": "pong"}],
                    }
                ],
            },
            None,
            True,
        ),
        ({"status": "failed", "error": {"message": "fixture"}}, None, False),
        ({"choices": [{"text": "legacy output"}]}, None, False),
        (None, "HTTP 404", False),
    ],
)
def test_responses_diagnostic_validates_the_actual_endpoint(
    monkeypatch, response, error, valid
):
    seen = []

    def fixture(url, payload, headers, timeout):
        seen.append((url, payload))
        return response, error

    monkeypatch.setattr(doctor, "_http_post_json", fixture)
    assert (
        doctor._probe_responses_echo("http://127.0.0.1:1234/v1", "fixture", {}, 1)[0]
        == valid
    )
    assert len(seen) == 1
    assert seen[0][0] == "http://127.0.0.1:1234/v1/responses"
    assert seen[0][1]["model"] == "fixture"
    assert seen[0][1]["store"] is False
