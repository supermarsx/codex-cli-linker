"""Exercise the installed/frozen entrypoint with disposable local data."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile


def main():
    executable = str(Path(sys.argv[1]).resolve())
    with tempfile.TemporaryDirectory() as temp:
        path = Path(temp)
        config = path / "config.toml"
        before = b"model = 'fixture'\n"
        config.write_bytes(before)
        bootstrap = {"PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "PATHEXT"}
        env = {
            key: value for key, value in os.environ.items() if key.upper() in bootstrap
        }
        for key in (
            "CODEX_HOME",
            "HOME",
            "USERPROFILE",
            "APPDATA",
            "LOCALAPPDATA",
            "XDG_CONFIG_HOME",
            "TMPDIR",
            "TMP",
            "TEMP",
        ):
            env[key] = temp
        env["NO_COLOR"] = "1"
        result = subprocess.run(
            [executable, "--dry-run", "--remove-config-no-bak"],
            cwd=path,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        if (
            result.returncode != 2
            or "Cannot use --dry-run" not in result.stdout + result.stderr
            or set(path.iterdir()) != {config}
            or config.read_bytes() != before
        ):
            raise RuntimeError(
                "Packaged dry-run conflict did not refuse without writing"
            )


if __name__ == "__main__":
    main()
