"""DrawingsInGit. The drawings and boards of a checkout as git knows them, asked once for all of them, so one the graph
keeps no stamp of is drawn over only when git holds it as it is (card 335eeb2ad3ed)."""

from __future__ import annotations

from pathlib import Path

from harness.git.checkout import Checkout
from harness.git.git import Git
from harness.markdown.format import Format
from harness.process.whole_path import whole_path
from harness.whiteboard import Whiteboard

# Each drawing, board and page, its suffix in any letters (git's icase pathspec): a page is drawn by a render as a
# drawing is, so a person's committed edit of one is kept the same way (card e2a3eca59432).
_DRAWINGS = tuple(f":(glob,icase)**/*{suffix}" for suffix in (Format("drawio").extension, Whiteboard.SUFFIX, Format("html").extension))


class DrawingsInGit:
    """The drawings and boards of the checkout that holds folder; none of a folder in no checkout, and none git ignores."""

    def __init__(self, folder: Path) -> None:
        self._folder = Path(folder)

    @property
    def is_there(self) -> bool:
        """Whether the folder is there: the worktree of a new ticket's session may not be made yet."""
        return self._folder.is_dir()

    def all(self) -> list[Path]:
        """Each drawing git holds, and each it does not hold yet."""
        return self._listed(0, "ls-files", "--cached", "--others", "--exclude-standard", *_DRAWINGS)

    def uncommitted(self) -> list[Path]:
        """Each drawing that is not in git as it is now: changed since it was committed, or never committed."""
        # Each entry is two letters of status and a space before the path.
        return self._listed(3, "status", "--porcelain=v1", "--no-renames", "--untracked-files=all", *_DRAWINGS)

    def _listed(self, path_at: int, *args: str) -> list[Path]:
        """The files git lists for args that are on disk, each entry's path, from the checkout's folder, starting at path_at."""
        checkout = Checkout.holding(self._folder)
        if not checkout.is_clone:
            return []
        named = dict.fromkeys(whole_path(checkout.folder / entry[path_at:]) for entry in Git(checkout.folder).listed(*args))
        return [path for path in named if path.is_file()]
