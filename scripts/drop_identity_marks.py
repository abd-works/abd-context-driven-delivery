"""Take the identity marks (`<!-- id:st-8vte1z -->`) out of every markdown file under a project folder, and out of
every slice of the knowledge graph it keeps, such as its UX map (`ux.json`).

CDD wrote a mark after each heading and each line of an Examples table until 2026-12-07, and reads none since: a marked
heading keeps the mark in its name, so a story on the map and the same story in its scenarios file become two stories,
and a marked line of an Examples table is not read as a line of the table, so its example is missing from the graph.
A slice written then names each step a link reaches by its marked id, and keeps the step's path with the mark spelt
into its story's and scenario's part (`display-plans-id-st-8vte1z/...`), so neither joins the step the graph reads now
and every such link is kept stale. Run this once on a project written before then.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# A mark as CDD wrote it, with the spaces before it: a kind of node (ep, st, sc, ex, …), a dash, and its id.
_IDENTITY_MARK = re.compile(r"[ \t]*<!--\s*id:[a-z]+-[a-z0-9]+\s*-->")
# A mark as a step's path spells it, at the end of its story's or scenario's part: `-id-st-8vte1z`.
_PATH_MARK = re.compile(r"-id-[a-z]+-[a-z0-9]+(?=/|\")")
# Each step path a slice's link keeps: the list of the step_path fact.
_STEP_PATHS = re.compile(r'("step_path":\s*\[)([^\]]*)(\])')
# Folders a project keeps that are not its own markdown.
_SKIPPED_FOLDERS = {".git", "node_modules"}
# Folders whose slices are copies kept for the record, such as a session's checked graphs, written again by no read.
_SKIPPED_SLICE_FOLDERS = {".sessions"}


def main(argv: list[str] | None = None) -> int:
    """Write each markdown file under the folder named without its identity marks, its line endings as they were, and
    say which files changed and how many marks each lost."""
    folder = Path(_parser().parse_args(argv).folder)
    for path in sorted([*folder.rglob("*.md"), *folder.rglob("*.json")]):
        parts = path.relative_to(folder).parts
        if _SKIPPED_FOLDERS.intersection(parts) or (path.suffix == ".json" and _SKIPPED_SLICE_FOLDERS.intersection(parts)):
            continue
        dropped = _drop_marks(path) if path.suffix == ".md" else _drop_slice_marks(path)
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


def _drop_slice_marks(path: Path) -> int:
    """Write the slice of the graph at path without the marks in its node ids and step paths; how many it held. A JSON
    file that is no slice, one with no practices, is left as it is."""
    text = path.read_bytes().decode("utf-8")
    if not _is_slice(text):
        return 0
    unmarked, dropped = _IDENTITY_MARK.subn("", text)
    unmarked, in_paths = _unmarked_step_paths(unmarked)
    if dropped + in_paths:
        path.write_bytes(unmarked.encode("utf-8"))
    return dropped + in_paths


def _unmarked_step_paths(text: str) -> tuple[str, int]:
    """text with each step path its links keep written without the marks in it, and how many there were."""
    pieces: list[str] = []
    dropped = 0
    last = 0
    for found in _STEP_PATHS.finditer(text):
        paths, count = _PATH_MARK.subn("", found.group(2))
        pieces += [text[last:found.start(2)], paths]
        dropped += count
        last = found.end(2)
    return "".join([*pieces, text[last:]]), dropped


def _is_slice(text: str) -> bool:
    """Whether text is a slice of the graph: a JSON object holding its practices."""
    try:
        held = json.loads(text)
    except ValueError:
        return False
    return isinstance(held, dict) and isinstance(held.get("practices"), dict)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Take CDD's identity marks (<!-- id:… -->) out of a project's markdown and its slices of the graph.")
    parser.add_argument("folder", help="The project folder whose markdown files and slices are written without their marks.")
    return parser


if __name__ == "__main__":
    sys.exit(main())
