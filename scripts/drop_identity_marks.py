"""Take the identity marks (`<!-- id:st-8vte1z -->`) out of every markdown file under a project folder.

CDD wrote a mark after each heading and each line of an Examples table until 2026-12-07, and reads none since: a marked
heading keeps the mark in its name, so a story on the map and the same story in its scenarios file become two stories,
and a marked line of an Examples table is not read as a line of the table, so its example is missing from the graph.
Run this once on a project written before then.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

# A mark as CDD wrote it, with the spaces before it: a kind of node (ep, st, sc, ex, …), a dash, and its id.
_IDENTITY_MARK = re.compile(r"[ \t]*<!--\s*id:[a-z]+-[a-z0-9]+\s*-->")
# Folders a project keeps that are not its own markdown.
_SKIPPED_FOLDERS = {".git", "node_modules"}


def main(argv: list[str] | None = None) -> int:
    """Write each markdown file under the folder named without its identity marks, its line endings as they were, and
    say which files changed and how many marks each lost."""
    folder = Path(_parser().parse_args(argv).folder)
    for path in sorted(folder.rglob("*.md")):
        if _SKIPPED_FOLDERS.intersection(path.relative_to(folder).parts):
            continue
        dropped = _drop_marks(path)
        if dropped:
            print(f"{path.relative_to(folder).as_posix()}: {dropped} marks")
    return 0


def _drop_marks(path: Path) -> int:
    """Write path without its identity marks; how many it held."""
    text = path.read_bytes().decode("utf-8")
    unmarked, dropped = _IDENTITY_MARK.subn("", text)
    if dropped:
        path.write_bytes(unmarked.encode("utf-8"))
    return dropped


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Take CDD's identity marks (<!-- id:… -->) out of a project's markdown.")
    parser.add_argument("folder", help="The project folder whose markdown files are written without their marks.")
    return parser


if __name__ == "__main__":
    sys.exit(main())
