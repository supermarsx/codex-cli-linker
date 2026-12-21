"""Safe I/O helpers (atomic writes, backups, and well-known paths).

This module provides a tiny set of cross‑platform, dependency‑free utilities
for file writes and housekeeping:
 - Well‑known paths under ``CODEX_HOME`` (default: ``~/.codex``)
 - Atomic text writes with fsync to reduce corruption risk
 - Optional timestamped backups on overwrite
 - Merging keys into ``auth.json`` without leaking secrets elsewhere
 - Cleanup helpers to remove configs or backup files

Design goals
- Never surprise the user: only write where explicitly requested; keep
  backups unless asked not to.
- Be robust: prefer atomic renames, create parent directories as needed, and
  tolerate transient errors without crashing the CLI.
"""

from __future__ import annotations
import os
import shutil
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional, Sequence

from .ui import info, warn, ok

CODEX_HOME = Path(os.environ.get("CODEX_HOME", str(Path.home() / ".codex")))
CONFIG_TOML = CODEX_HOME / "config.toml"
CONFIG_JSON = CODEX_HOME / "config.json"
CONFIG_YAML = CODEX_HOME / "config.yaml"
LINKER_JSON = CODEX_HOME / "linker_config.json"
AUTH_JSON = CODEX_HOME / "auth.json"


def _copy_unique_backup(path: Path) -> Optional[Path]:
    """Copy the existing file before replacement; never clobber a backup."""
    if path.is_symlink():
        raise OSError(f"Refusing to back up a symlink: {path.name}")
    if not path.exists():
        return None
    if not path.is_file():
        raise OSError(f"Expected a regular file: {path.name}")
    dt_obj = getattr(sys.modules.get("codex_cli_linker"), "datetime", datetime)
    if hasattr(dt_obj, "now"):
        now_fn = dt_obj.now
    elif hasattr(dt_obj, "datetime") and hasattr(dt_obj.datetime, "now"):
        now_fn = dt_obj.datetime.now
    else:  # pragma: no cover
        now_fn = datetime.now
    stamp = now_fn().strftime("%Y%m%d-%H%M")
    for number in range(1000):
        suffix = f".{stamp}" + (f".{number}" if number else "") + ".bak"
        bak = path.with_suffix(path.suffix + suffix)
        try:
            fd = os.open(bak, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            continue
        try:
            with os.fdopen(fd, "wb") as target, path.open("rb") as source:
                shutil.copyfileobj(source, target)
                target.flush()
                os.fsync(target.fileno())
        except Exception:
            bak.unlink(missing_ok=True)
            raise
        info(f"Backed up existing {path.name} -> {bak.name}")
        return bak
    raise OSError(f"No free backup name for {path.name}")


def backup(path: Path) -> Optional[Path]:
    """Back up and remove a file, keeping the original if backup fails."""
    try:
        bak = _copy_unique_backup(path)
        if bak is not None:
            path.unlink()
        return bak
    except OSError as exc:
        warn(f"Backup failed: {exc}")
        return None


def do_backup(path: Path) -> Optional[Path]:
    """Perform a backup and announce it, returning the backup path if created."""
    return backup(path)


def atomic_write_with_backup(path: Path, text: str) -> Optional[Path]:
    """Atomically write UTF‑8 text to ``path`` with fsync and a backup.

    Writes to a temporary file in the same directory, fsyncs the file
    descriptor when possible, then renames into place. If the target already
    exists, a timestamped ``.bak`` is created first.

    Returns the backup path when a backup is created; otherwise ``None``.
    Propagates write errors after cleaning up the temporary file.
    """
    fd, tmppath = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            try:
                os.fsync(f.fileno())
            except Exception:  # pragma: no cover
                pass
        bak = _copy_unique_backup(path)
        os.replace(tmppath, path)
        return bak
    except Exception:
        try:
            os.remove(tmppath)
        except Exception:  # pragma: no cover
            pass
        raise


def atomic_write(path: Path, text: str) -> None:
    """Atomically write UTF‑8 text to ``path`` with fsync (no backup)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmppath = tempfile.mkstemp(
        prefix=path.name + ".", suffix=".tmp", dir=str(path.parent)
    )
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
            f.flush()
            try:
                os.fsync(f.fileno())
            except Exception:
                pass
        os.replace(tmppath, path)
    except Exception:
        try:
            os.remove(tmppath)
        except Exception:
            pass
        raise


def write_auth_json_merge(path: Path, kv: Dict[str, Any]) -> bool:
    """Merge one or more keys into ``auth.json`` safely.

    Returns ``True`` if any existing key value was overwritten (changed),
    ``False`` if only new keys were added or all values were identical.
    Creates a ``.bak`` only when overwriting; otherwise writes without backup
    to reduce noise.
    """
    try:
        import json as _json

        current: Dict[str, Any] = {}
        if path.exists():
            try:
                current = _json.loads(path.read_text(encoding="utf-8")) or {}
                if not isinstance(current, dict):
                    current = {}
            except Exception:
                current = {}
        changed_overwrite = False
        out = dict(current)
        for k, v in kv.items():
            if k in current and current.get(k) != v:
                changed_overwrite = True
            out[k] = v
        text = _json.dumps(out, indent=2) + "\n"
        if changed_overwrite:
            atomic_write_with_backup(path, text)
        else:
            atomic_write(path, text)
        return changed_overwrite
    except Exception:
        raise


def remove_config(no_backup: bool, *, paths: Optional[Sequence[Path]] = None) -> None:
    """Remove only the selected config paths, preserving a backup by default."""
    if paths is None:
        home = Path(os.environ.get("CODEX_HOME", str(CODEX_HOME)))
        paths = tuple(home / f"config.{ext}" for ext in ("toml", "json", "yaml"))
    removed = 0
    for path in paths:
        if not path.exists():
            continue
        if no_backup:
            try:
                path.unlink()
                info(f"Deleted {path.name}")
            except OSError as exc:  # pragma: no cover
                warn(f"Failed to delete {path}: {exc}")
                continue
        elif do_backup(path) is None:
            continue
        removed += 1
    if removed:
        ok(f"Removed {removed} config file(s)")
    else:
        info("No config files removed.")


def delete_all_backups(confirm: bool) -> None:
    """Delete every ``*.bak`` under ``CODEX_HOME`` when ``confirm`` is True.

    Without explicit confirmation, prints a summary and exits with code 1 to
    avoid accidental data loss.
    """
    home = Path(os.environ.get("CODEX_HOME", str(CODEX_HOME)))
    backups = list(home.rglob("*.bak"))
    if not confirm:
        warn("Refusing to delete backups without --confirm-delete-backups")
        if backups:
            info(f"Found {len(backups)} backup file(s) under {home}")
        sys.exit(1)
    if not backups:
        info("No backup files found.")
        return
    deleted = []
    for bak in backups:
        try:
            bak.unlink()
            deleted.append(bak)
        except Exception as e:  # pragma: no cover
            warn(f"Failed to delete {bak}: {e}")
    ok(f"Deleted {len(deleted)} backup file(s)")
    for bak in deleted:
        print(f"  {bak}")


__all__ = [
    "CODEX_HOME",
    "CONFIG_TOML",
    "CONFIG_JSON",
    "CONFIG_YAML",
    "LINKER_JSON",
    "AUTH_JSON",
    "backup",
    "do_backup",
    "atomic_write_with_backup",
    "atomic_write",
    "write_auth_json_merge",
    "remove_config",
    "delete_all_backups",
]
