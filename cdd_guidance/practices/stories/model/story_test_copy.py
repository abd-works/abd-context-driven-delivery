"""StoryTestCopy. A project's own copy of ``story_test.py``, the module its Python story tests run through. CDD ships it
as a template, copied once and never written over, since a project may change it, so an older copy stands until a person
copies the template again."""

from __future__ import annotations

import ast
import json
import os
import subprocess
from functools import lru_cache
from pathlib import Path
from typing import Iterator

from cdd_guidance.practices.stories.model.story_test_trial import ANSWERED
from harness.graph.skipped_folders import scanned_files
from harness.process.process import PythonInterpreter

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "py" / "story_test.py"
# Where CDD's own repository keeps that template, which its story tests run through without a copy.
_IN_CDD = Path("cdd_guidance/practices/stories/templates/py/story_test.py")
_TRIAL = Path(__file__).with_name("story_test_trial.py")
_TRIAL_SECONDS = 10
# What a story test writes its stories with, taken from the module that runs it.
_WRITTEN_WITH = frozenset({"story", "background", "scenario", "given"})


class CopyNotTried(RuntimeError):
    """What a copy runs could not be tried, as when it imports a package CDD's Python does not have."""


class CopyStopped(RuntimeError):
    """A copy stops on a story test before it runs any of it."""


class StoryTestCopy:
    """*StoryTestCopy* is the module at path that a story test runs through."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def left_out(self, shape: str, root: Path) -> list[int]:
        """The number of each given in shape, the Backgrounds and scenarios of a story test of the project at root, this
        copy never runs (*StoryTestTrial*): found by running shape through the copy, whatever its age, and not asked of a
        copy that is the template as CDD ships it, which runs them all. Refused when it stops on shape (*CopyStopped*), or cannot be run at all (*CopyNotTried*)."""
        text = self.path.read_text(encoding="utf-8")
        if text == _template_text():
            return []
        tried = _tried(self.path, text, shape, root)
        if stopped_by := tried.get("stopped_by"):
            raise CopyStopped(stopped_by)
        return tried["left_out"]

    @classmethod
    def run_by(cls, story_test: Path, text: str, root: Path) -> "StoryTestCopy | None":
        """The copy story_test, whose text is given, imports in the project at root: where a relative import leads; else
        the nearest found from the folders above it; else one anywhere in the project, as a runner may put any folder on
        its path. None when the project holds none."""
        module, level = _module_imported(text)
        file = Path(*module.split(".")).with_suffix(".py") if module else Path("__init__.py")
        above = [folder for folder in story_test.parents if folder == root or root in folder.parents]
        folders = above[level - 1 : level] if level else above
        found = next((folder / file for folder in folders if (folder / file).is_file()), None)
        if found is None and not level:
            held = [each for each in scanned_files(root, {".py"}) if each.parts[-len(file.parts) :] == file.parts and _is_copy(each)]
            found = next(iter([*held, *(each for each in [root / _IN_CDD] if each.is_file())]), None)
        return cls(found) if found is not None else None


def _module_imported(text: str) -> tuple[str, int]:
    """The module text, a story test, takes ``scenario`` and its steps from, and how many folders up a relative import
    leads; ``story_test`` when it imports none."""
    for node in ast.walk(ast.parse(text.lstrip("﻿"))):
        if isinstance(node, ast.ImportFrom) and _WRITTEN_WITH & {each.name for each in node.names}:
            return node.module or "", node.level
    return "story_test", 0


def _is_copy(path: Path) -> bool:
    """Whether the file at path turns story tests into Mamba's examples, as a copy does, and is not another module called
    so."""
    return "TransformToSpecsNodeTransformer" in path.read_text(encoding="utf-8", errors="replace")


@lru_cache(maxsize=1)
def _template_text() -> str:
    return TEMPLATE.read_text(encoding="utf-8")


@lru_cache(maxsize=256)
def _tried(copy: Path, text: str, shape: str, root: Path) -> dict:
    """What the trial of copy, while it holds text, says of shape: the last line of what it prints that opens as its
    answer does. Refused (*CopyNotTried*) when none does, as of a copy that ends its process as it loads."""
    printed = TRIAL.output(copy, shape, root).splitlines()
    answer = next((line for line in reversed(printed) if line.startswith(ANSWERED)), None)
    if answer is None:
        raise CopyNotTried(f"it ended before the trial could answer, having printed {next((line.strip() for line in reversed(printed) if line.strip()), 'nothing')!r}")
    return json.loads(answer[len(ANSWERED):])


class TrialProcess:
    """A trial's own process, the project's folders on its path."""

    def output(self, copy: Path, shape: str, root: Path) -> str:
        """What the trial of copy prints for shape."""
        # Run as text and not by its path, which would put the folder it lies in first on Python's path, its ``json``
        # folder over Python's own.
        path = os.pathsep.join([str(copy.parent), str(root)])
        try:
            tried = subprocess.run(
                [PythonInterpreter().console, "-c", _TRIAL.read_text(encoding="utf-8"), str(copy)], input=shape, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=_TRIAL_SECONDS,
                cwd=root, env={**os.environ, "PYTHONPATH": path, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0), check=False,
            )
        except subprocess.TimeoutExpired as error:
            raise CopyNotTried(f"it ran for {_TRIAL_SECONDS} seconds") from error
        if tried.returncode:
            raise CopyNotTried(next(reversed(tried.stderr.strip().splitlines()), "its process ended with an error"))
        return tried.stdout


TRIAL = TrialProcess()
