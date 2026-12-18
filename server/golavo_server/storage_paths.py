"""Direct children of trusted sidecar stores. Keep identifiers out of path syntax."""

from __future__ import annotations

import os
import re
import stat
from pathlib import Path


def storage_name(value: str) -> str:
    """A single portable name, without normalization that could alias another ID."""
    match = re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", value)
    if match is None or value.endswith("."):
        raise ValueError("invalid storage name")
    name = match.group()
    if re.fullmatch(r"CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9]", name.partition(".")[0], re.I):
        raise ValueError("invalid storage name")
    return name


def store_child(parent: Path, name: str) -> Path:
    """Check each level before use, including existing entries and dangling links.

    Call once per component from the configured root. These checks assume other
    local processes do not swap directories between validation and use.
    """
    component = storage_name(name)
    if parent.is_symlink() or parent.is_junction():
        raise OSError("linked storage directory")
    # Check the normalized boundary *before* touching the entry. Keep the
    # separator so a sibling whose name starts like the store is never in it.
    base = os.path.join(os.path.realpath(parent), "")
    candidate = os.path.normpath(os.path.join(base, component))
    if not candidate.startswith(base):
        raise OSError("storage entry outside its parent")
    child = Path(candidate)
    if child.is_junction():
        raise OSError("linked storage entry")
    try:
        entry = child.lstat()
    except FileNotFoundError:
        pass  # A new store or capture can be created by the caller.
    else:
        if not stat.S_ISDIR(entry.st_mode) and not (
            stat.S_ISREG(entry.st_mode) and entry.st_nlink == 1
        ):
            raise OSError("unsafe storage entry")
    if child.resolve().parent != parent.resolve():
        raise OSError("storage entry outside its parent")
    return child
