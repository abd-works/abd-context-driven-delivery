"""Every web package: the folder ``web`` beside a Python package that has generated TypeScript, a practice's such as
``cdd_guidance/practices/stories/web/`` or a domain package's such as ``space/session/web/`` (domain-oriented
packaging). It holds the TypeScript the install generates for the package's classes, in its folder ``generated``, which
git ignores, beside what is kept by hand: the one sub-type of each generated class that needs logic, and the
presentation each app draws the package's objects with, in ``web/<app>/``. The generated folders are written by every
install and copied wherever the checkout's apps run, since git never carries them."""

from __future__ import annotations

import os
import shutil
from pathlib import Path


# The folder in a practice's source folder that holds its web package.
WEB_PACKAGE = "web"
# The folder of a web package that holds what the install generates for the practice.
GENERATED_FOLDER = "generated"
# Folders that hold no Python package of the checkout: installed packages, caches and builds.
_NO_PACKAGES = frozenset({"node_modules", "__pycache__", "dist", "build", "venv"})


class GeneratedWebPackages:
    """The generated folders of every practice's web package in one checkout."""

    def __init__(self, checkout: Path) -> None:
        self.checkout = Path(checkout)

    @property
    def folders(self) -> list[Path]:
        """Each web package's generated folder the checkout holds, a practice's or a domain package's, found by walking
        the checkout past the folders no package is kept in."""
        found: list[Path] = []
        for folder, inside, _ in os.walk(self.checkout):
            if Path(folder).name == WEB_PACKAGE and GENERATED_FOLDER in inside:
                found.append(Path(folder) / GENERATED_FOLDER)
            inside[:] = [name for name in inside if not name.startswith(".") and name not in _NO_PACKAGES and name != GENERATED_FOLDER]
        return sorted(found)

    def copy_into(self, other: Path) -> list[Path]:
        """Copy each generated folder into the same place in the checkout other, in place of what an earlier copy left
        there, as the apps a runtime or a test run's worktree serves import them; answers where they went. A folder that
        is the one copied from is left as it is."""
        copied: list[Path] = []
        for folder in self.folders:
            target = Path(other) / folder.relative_to(self.checkout)
            if target.resolve() != folder.resolve():
                shutil.rmtree(target, ignore_errors=True)
                shutil.copytree(folder, target, dirs_exist_ok=True)
            copied.append(target)
        return copied
