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
        profile = path / "profile"
        work = path / "work"
        scratch = path / "scratch"
        for directory in (profile, work, scratch):
            directory.mkdir()
        config = profile / "config.toml"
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
        ):
            env[key] = str(profile)
        for key in ("TMPDIR", "TMP", "TEMP"):
            env[key] = str(scratch)
        env["NO_COLOR"] = "1"
        result = subprocess.run(
            [executable, "--no-update-check", "--dry-run", "--remove-config-no-bak"],
            cwd=work,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )
        refused = "Cannot use --dry-run" in result.stdout + result.stderr
        unchanged = config.is_file() and config.read_bytes() == before
        no_extras = set(profile.iterdir()) == {config} and not any(work.iterdir())
        if result.returncode != 2 or not refused or not unchanged or not no_extras:
            raise RuntimeError(
                "Packaged dry-run conflict did not refuse without writing: "
                f"exit={result.returncode}, refusal_message={refused}, "
                f"config_unchanged={unchanged}, no_extra_files={no_extras}"
            )


if __name__ == "__main__":
    main()
