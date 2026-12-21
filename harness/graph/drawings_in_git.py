"""DrawingsInGit. The drawings and boards of a checkout as git knows them, asked once for all of them, so one the graph
keeps no stamp of is drawn over only when git holds it as it is (card 335eeb2ad3ed)."""

from __future__ import annotations

from pathlib import Path

from harness.git.checkout import Checkout
from harness.git.git import Git, GitListing
from harness.graph.drawn_mark import MARKED_SUFFIXES
from harness.process.whole_path import whole_path

# Each drawing, board and page a tool marks, its suffix in any letters (git's icase pathspec).
_DRAWINGS = tuple(f":(glob,icase)**/*{suffix}" for suffix in sorted(MARKED_SUFFIXES))
# Each drawing git holds, and each it does not hold yet.
_ALL = ("ls-files", "--cached", "--others", "--exclude-standard", *_DRAWINGS)
# Each drawing not in git as it is now, two letters of status and a space before its path.
_UNCOMMITTED = ("status", "--porcelain=v1", "--no-renames", "--untracked-files=all", *_DRAWINGS)


class DrawingsInGit:
    """The drawings and boards of the checkout that holds folder; none of a folder in no checkout, and none git ignores."""

    def __init__(self, folder: Path) -> None:
        self._folder = Path(folder)
        # The listings started ahead (``start``), by the arguments git was given, each taken once.
        self._started: dict[tuple[str, ...], tuple[Path, GitListing]] = {}

    def start(self) -> None:
        """Start git listing the drawings (``all``) and those not in git as they are now (``uncommitted``), so git
        lists them while the graph is restored, which ``all`` and ``uncommitted`` then take once: asked after the
        restore, the two took about 0.8 s of every cdd server's start (card bdf717056bba). A folder that is not there
        yet, or in no checkout, starts nothing."""
        if not self.is_there:
            return
        checkout = Checkout.holding(self._folder)
        if not checkout.is_clone:
            return
        for args in (_ALL, _UNCOMMITTED):
            self._started[args] = (checkout.folder, Git(checkout.folder).listing_started(*args))

    def dropped(self) -> None:
        """Stop and drop each listing started ahead that was never taken, as ``uncommitted`` is not when every drawing
        has its stamp."""
        started, self._started = self._started, {}
        for _folder, listing in started.values():
            listing.dropped()

    @property
    def is_there(self) -> bool:
        """Whether the folder is there: the worktree of a new ticket's session may not be made yet."""
        return self._folder.is_dir()

    def all(self) -> list[Path]:
        """Each drawing git holds, and each it does not hold yet."""
        return self._listed(0, *_ALL)

    def uncommitted(self) -> list[Path]:
        """Each drawing that is not in git as it is now: changed since it was committed, or never committed."""
        return self._listed(3, *_UNCOMMITTED)

    def _listed(self, path_at: int, *args: str) -> list[Path]:
        """The files git lists for args that are on disk, each entry's path, from the checkout's folder, starting at
        path_at: what the listing started ahead for args listed, once, else what git lists now."""
        started = self._started.pop(args, None)
        if started is not None:
            folder, entries = started[0], started[1].entries()
        else:
            checkout = Checkout.holding(self._folder)
            if not checkout.is_clone:
                return []
            folder, entries = checkout.folder, Git(checkout.folder).listed(*args)
        named = dict.fromkeys(whole_path(folder / entry[path_at:]) for entry in entries)
        return [path for path in named if path.is_file()]
