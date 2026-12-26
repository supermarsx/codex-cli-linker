"""Exercise console status messages without a real terminal or config."""

import io
from contextlib import redirect_stdout

from codex_linker import ui


def test_redirected_cp1252_console_preserves_error_message():
    target = io.BytesIO()
    with io.TextIOWrapper(target, encoding="cp1252") as stream:
        with redirect_stdout(stream):
            ui.err("Cannot use --dry-run. \N{CHECK MARK}")
        stream.flush()
        assert target.getvalue() == b"x Cannot use --dry-run. \\u2713\n"


def test_utf8_console_keeps_status_symbol():
    target = io.BytesIO()
    with io.TextIOWrapper(target, encoding="utf-8") as stream:
        with redirect_stdout(stream):
            ui.ok("ready")
        stream.flush()
        assert target.getvalue().decode("utf-8") == "✓ ready\n"
