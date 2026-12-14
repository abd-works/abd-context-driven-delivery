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
`.examples*` folders hold example source the practices read, so they are scanned like any other folder.
"""

from __future__ import annotations

from pathlib import Path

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
    }
)


def skips_folder(name: str) -> bool:
    """True for a build, test-run, or cache folder, and for a dot-folder other than `.examples*`."""
    if name in SKIPPED_FOLDERS:
        return True
    return name.startswith(".") and not name.startswith(".examples")


def scanned_files(root: Path, suffixes: set[str] | None = None, entering_context: bool = False) -> list[Path]:
    """Every file under ``root`` outside skipped folders, sorted; only ``suffixes`` when given. With entering_context,
    each folder's ``.context`` is entered too, where a practice keeps the documents it reads, such as model documents,
    module cards, and story maps."""
    found: list[Path] = []
    if not root.is_dir():
        return found
    for dirpath, dirnames, filenames in walk(root):
        dirnames[:] = [name for name in dirnames if (entering_context and name == CONTEXT_FOLDER) or not skips_folder(name)]
        found.extend(
            Path(dirpath) / name
            for name in filenames
            if suffixes is None or Path(name).suffix.lower() in suffixes
        )
    return sorted(found)
