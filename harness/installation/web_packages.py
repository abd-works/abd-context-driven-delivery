"""Every practice's web package: the folder ``web`` in the practice's source folder, such as
``cdd_guidance/practices/stories/web/``. It holds the TypeScript the install generates for the practice's nodes, in its
folder ``generated``, which git ignores, beside what is kept by hand: the practice's one sub-type of the base node view
and the presentation each app draws the practice's nodes with. The generated folders are written by every install and
copied wherever the checkout's apps run, since git never carries them."""

from __future__ import annotations

import shutil
from pathlib import Path

from harness.installation.repository_toolsets import RepositoryToolsets

# The folder in a practice's source folder that holds its web package.
WEB_PACKAGE = "web"
# The folder of a web package that holds what the install generates for the practice.
GENERATED_FOLDER = "generated"
# The folder of the guidance package every practice is kept in, by its name.
PRACTICES_FOLDER = "practices"


class GeneratedWebPackages:
    """The generated folders of every practice's web package in one checkout."""

    def __init__(self, checkout: Path) -> None:
        self.checkout = Path(checkout)

    @property
    def folders(self) -> list[Path]:
        """Each practice's generated folder the checkout holds."""
        practices = self.checkout / RepositoryToolsets.GUIDANCE_FOLDER / PRACTICES_FOLDER
        return sorted(practices.glob(f"*/{WEB_PACKAGE}/{GENERATED_FOLDER}")) if practices.is_dir() else []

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
