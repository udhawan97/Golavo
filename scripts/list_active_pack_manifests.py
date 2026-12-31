#!/usr/bin/env python3
"""List active pack manifests in a shell-portable release-build format."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from golavo_core.packstore import active_packs


def active_manifest_paths(root: Path) -> tuple[str, ...]:
    """Return repository-relative POSIX paths for every active manifest."""
    root = root.resolve()
    resolve = lambda declared: (root / declared).resolve()  # noqa: E731
    core = active_packs(root / "packs/snapshots.json", resolve=resolve)
    directories = {pack.directory for pack in core}
    # Isolated packs for the same league are complementary, not replacement snapshots.
    isolated = json.loads((root / "packs/isolated.json").read_text(encoding="utf-8"))
    directories.update(resolve(entry["pack"]) for entry in isolated["snapshots"])
    return tuple(
        sorted((d / "manifest.json").resolve().relative_to(root).as_posix() for d in directories)
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument(
        "--null",
        action="store_true",
        help="separate paths with NUL bytes instead of platform text newlines",
    )
    args = parser.parse_args(argv)

    delimiter = b"\0" if args.null else b"\n"
    paths = active_manifest_paths(args.root)
    if paths:
        sys.stdout.buffer.write(delimiter.join(path.encode("utf-8") for path in paths))
        sys.stdout.buffer.write(delimiter)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
