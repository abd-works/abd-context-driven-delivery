"""Clean CDD out of an IDE folder: remove the files the last install wrote there, as /clean runs it."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[1]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))


def main(argv: list[str] | None = None) -> int:
    """Remove the last install's files from the IDE folder named, or with none named from the folder a plain install
    goes to, and say which folder and which files."""
    from harness.installation.installer import Installer

    args = _parser().parse_args(argv)
    installer = Installer.create(args.ide, args.path, repo=_REPO)
    removed = installer.clean()
    print(f"cleaned {installer.path}: {len(removed)} files removed")
    for relative in removed:
        print(f"  {relative}")
    return 0


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Remove the files the last CDD install wrote into an IDE folder.")
    parser.add_argument("--ide", default=None, help="IDE name: Cursor, VS Code, Kilo, or Claude. Default is the saved install's.")
    parser.add_argument("--path", default=None, help="IDE config directory. Default is the folder a plain install goes to.")
    return parser


if __name__ == "__main__":
    sys.exit(main())
