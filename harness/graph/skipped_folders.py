"""Folders a working-copy scan never enters: build output, test-run output, caches, dot-folders, and the example,
fixture, and template folders that hold deliberately faulty, throwaway, or unfinished source.

An `_examples` folder holds each rule's faulty and repaired example, a `fixtures` folder holds test input, a
`catalog-examples` folder holds the source the catalog shows for each practice, a `templates` folder holds the files
an installer or a practice fills in, with placeholders where the values go, and a `seeds` folder holds the files a
practice copies into a tree it writes, such as the Stories helpers a JavaScript story test imports; read as the
project's own code, their faults are reported as the project's. A `design-canvas` folder holds the design canvases the UX
practice renders (``harness.design_canvas.versions.DESIGN_CANVAS_FOLDER``, which this module sits below): each version's
graph data, megabytes of JSON in one script, and the design system's bundles copied in, none of it the project's code. The rule specs copy an example into a folder of its own before they read it.
An `external` folder, at any depth and inside a `.context` too, holds context brought in from outside the project, such
as another team's code or an older app kept for reference: none of it is the project's, so no reading reads it.
An example project, in a `test-area` folder or a dot-folder such as `.examples`, is read as a graph of its own by the specs
and story tests that use it, rooted at its own folder, never as the project's own code (the person, 2026-12-15: "these
example projects do not belong in the KG").
"""

from __future__ import annotations

import re
import threading
from collections import OrderedDict
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Iterator

from harness.graph.file_lines import walk

# The folder beside the code where a folder keeps its documents: model documents, module cards, story maps.
CONTEXT_FOLDER = ".context"

SKIPPED_FOLDERS = frozenset(
    {
        ".codeql",
        ".git",
        "node_modules",
        "__pycache__",
        ".sessions",
        "retired",
        ".context",
        ".venv",
        "dist",
        "build",
        "coverage",
        ".next",
        "out",
        "playwright-report",
        "test-results",
        ".cursor",
        ".pytest_cache",
        ".mypy_cache",
        ".tox",
        "htmlcov",
        "_examples",
        "fixtures",
        "catalog-examples",
        "templates",
        "seeds",
        "design-canvas",
        "external",
        "test-area",
    }
)


def skips_folder(name: str) -> bool:
    """True for a build, test-run, cache, example or fixture folder, and for every dot-folder."""
    return name in SKIPPED_FOLDERS or name.startswith(".")


def scanned_files(root: Path, suffixes: set[str] | None = None, entering_context: bool = False) -> list[Path]:
    """Every file under ``root`` outside skipped folders, sorted; only ``suffixes`` when given. With entering_context,
    each folder's ``.context`` is entered too, where a practice keeps the documents it reads, such as model documents,
    module cards, and story maps. Listed from the walk of root kept in the process (*KeptWalks*)."""
    return list(WALKS.files(root, suffixes, entering_context))


# Splits a folder's path from the top of a walk into its parts, whichever separator the system writes.
_PARTS = re.compile(r"[\\/]")


class _Walk:
    """One walk of the folders under a top folder, entering each ``.context``: each folder walked with the files it
    holds, as the walk listed them; every file under the top with its suffix and whether it lies in a ``.context``; and
    the files each scan asked for, worked out once while the folders stay as they were."""

    def __init__(self, top: Path) -> None:
        self._top = top
        self._lock = threading.Lock()
        self._listed: list[tuple[str, tuple[str, ...]]] | None = None
        self._files: list[tuple[Path, str, bool]] = []
        self._chosen: dict[tuple[frozenset[str] | None, bool], tuple[Path, ...]] = {}

    def files(self, suffixes: set[str] | None, entering_context: bool, walks_again: bool) -> tuple[Path, ...]:
        """The files with one of suffixes, or every one, in a ``.context`` too with entering_context, sorted; the folders
        walked again first when walks_again says."""
        with self._lock:
            if walks_again or self._listed is None:
                self._walked_again()
            key = (None if suffixes is None else frozenset(suffixes), entering_context)
            chosen = self._chosen.get(key)
            if chosen is None:
                chosen = self._chosen[key] = tuple(
                    sorted(path for path, suffix, in_context in self._files if (suffixes is None or suffix in suffixes) and (entering_context or not in_context))
                )
            return chosen

    def _walked_again(self) -> None:
        """Walk the folders again, each listed again only when its time changed (*KeptListings*), and list the files
        again only when a folder or the files in one changed."""
        listed = [(folder, tuple(names)) for folder, folders, names in self._walking()]
        if listed == self._listed:
            return
        self._listed, self._chosen = listed, {}
        # Named from the top as the walk names it, the first folder it walks.
        start = len(listed[0][0]) if listed else 0
        self._files = [
            (Path(folder) / name, Path(name).suffix.lower(), CONTEXT_FOLDER in _PARTS.split(folder[start:]))
            for folder, names in listed
            for name in names
        ]

    def _walking(self) -> Iterator[tuple[str, list[str], list[str]]]:
        for folder, folders, names in walk(self._top):
            folders[:] = [name for name in folders if name == CONTEXT_FOLDER or not skips_folder(name)]
            yield folder, folders, names


# The walks kept at most: one for each folder practices list files under, a few for a session, and one for each
# working copy a spec makes, which the oldest give way to.
_WALKS_KEPT = 64

# The tops walked while one call lists files (``KeptWalks.walked_once``); none outside such a call.
_WALKED: ContextVar[set[str] | None] = ContextVar("harness_graph_walked_once", default=None)


class KeptWalks:
    """The files under each folder as one walk of its folders listed them, kept in the process (``WALKS``), so every
    practice and overlay that lists its candidate files, each by its own suffixes, takes them from one walk: each walked
    the whole working copy again, nine walks for one Files app call, 0.7 s on this repository (card 2f59d5e59009). A
    scan walks the folders again, as a file made or deleted by hand changes them, but a folder's listing is kept by its
    time (*KeptListings*), and the files are listed again only when one changed; while one call lists files
    (``walked_once``) each folder is walked once for all of them."""

    def __init__(self, size: int = _WALKS_KEPT) -> None:
        self._size = size
        self._walks: OrderedDict[str, _Walk] = OrderedDict()
        self._lock = threading.Lock()

    def files(self, root: Path, suffixes: set[str] | None = None, entering_context: bool = False) -> tuple[Path, ...]:
        """Every file under root outside skipped folders, sorted, only suffixes when given, in each ``.context`` too
        with entering_context: the same tuple while the folders stay as they were. None for a folder that is not
        there."""
        if not Path(root).is_dir():
            return ()
        top = str(root)
        walked = _WALKED.get()
        walks_again = walked is None or top not in walked
        if walked is not None:
            walked.add(top)
        return self._walk_of(top, Path(root)).files(suffixes, entering_context, walks_again)

    @contextmanager
    def walked_once(self) -> Iterator[None]:
        """While held, each folder files are listed under is walked once, however many practices list theirs; a walk
        held inside another shares its folders."""
        if _WALKED.get() is not None:
            yield
            return
        token = _WALKED.set(set())
        try:
            yield
        finally:
            _WALKED.reset(token)

    def _walk_of(self, top: str, root: Path) -> _Walk:
        with self._lock:
            kept = self._walks.get(top)
            if kept is None:
                kept = self._walks[top] = _Walk(root)
            self._walks.move_to_end(top)
            if len(self._walks) > self._size:
                self._walks.popitem(last=False)
            return kept


WALKS = KeptWalks()
