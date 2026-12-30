"""Shared, restrictive persistence and public serialization for KIM remotes."""

from __future__ import annotations

import json
import os
import pathlib
import tempfile
from typing import Any


def default_remotes_path() -> pathlib.Path:
    return pathlib.Path.home() / ".config" / "kim" / "remotes.json"


def load_remotes(path: pathlib.Path | None = None) -> dict[str, Any]:
    target = path or default_remotes_path()
    if not target.exists():
        return {}
    value = json.loads(target.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("remote store must contain a JSON object")
    return value


def save_remotes(remotes: dict[str, Any], path: pathlib.Path | None = None) -> None:
    target = path or default_remotes_path()
    target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    os.chmod(target.parent, 0o700)
    fd, temporary_name = tempfile.mkstemp(prefix=".remotes-", suffix=".tmp", dir=target.parent)
    temporary = pathlib.Path(temporary_name)
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(remotes, stream, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, target)
        os.chmod(target, 0o600)
    except BaseException:
        try:
            os.close(fd)
        except OSError:
            pass
        temporary.unlink(missing_ok=True)
        raise


def public_remote(remote: dict[str, Any]) -> dict[str, Any]:
    """Return a remote record with private client key material removed."""
    result = dict(remote)
    result.pop("tls_key", None)
    return result
