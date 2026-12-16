"""*GitCitation*, the only source citation catalog pages give: a git blob URL in the repository the catalog shows."""
from __future__ import annotations

import inspect
import threading
from collections.abc import Callable
from pathlib import Path

from harness.git.git import Git, RepoConnectError

# A function, method, or class whose definition a citation points at, by its source file and lines.
type CitedDefinition = Callable[..., object] | type

_REPO_ROOT = Path(__file__).resolve().parents[2]


class GitCitation:
    """Git blob URLs, the only source citation catalog pages give, and the only link to a file a board in Claude opens.
    An SSH remote and a trailing ``.git`` are written as the plain https address of the repository. A path is cited
    from the root of the checkout it is in."""

    def __init__(self, repo_url: str = "", ref: str = "", root: Path = _REPO_ROOT) -> None:
        self.repo_url = self._https(repo_url)
        self.ref = ref
        self.root = Path(root).resolve()

    @classmethod
    def from_checkout(cls, repo_root: Path | None = None) -> GitCitation:
        """The checkout's origin and the commit it has checked out."""
        git = Git(repo_root or _REPO_ROOT)
        return cls(git.run("remote", "get-url", "origin"), git.run("rev-parse", "HEAD"), repo_root or _REPO_ROOT)

    @classmethod
    def from_branch(cls, folder: Path) -> GitCitation | None:
        """The origin of the checkout folder is in and the branch it has checked out, so a link follows the branch as
        it is pushed; none when folder is in no checkout, or its checkout has no origin. Asked of git once for as long
        as the checkout keeps the branch it has out and its configuration (*BranchCitations*)."""
        return BRANCH_CITATIONS.of(folder, cls._asked_of_git)

    @classmethod
    def _asked_of_git(cls, folder: Path) -> GitCitation | None:
        git = Git(folder)
        try:
            return cls(git.run("remote", "get-url", "origin"), git.run("symbolic-ref", "--short", "HEAD"), Path(git.run("rev-parse", "--show-toplevel")))
        except RepoConnectError:
            return None

    def blob_url(self, path: Path, lines: tuple[int, int] | None = None) -> str:
        try:
            relative = path.resolve().relative_to(self.root)
        except ValueError:
            relative = path
        url = f"{self.repo_url.rstrip('/')}/blob/{self.ref}/{relative.as_posix()}"
        if lines:
            start, end = lines
            url += f"#L{start}-L{end}" if end != start else f"#L{start}"
        return url

    def blob_url_for_callable(self, func: CitedDefinition) -> str:
        source_file = Path(inspect.getsourcefile(func))  # type: ignore[arg-type]
        _, start_line = inspect.getsourcelines(func)  # type: ignore[arg-type]
        end_line = start_line + len(inspect.getsource(func).splitlines()) - 1  # type: ignore[arg-type]
        return self.blob_url(source_file, (start_line, end_line))

    def _https(self, repo_url: str) -> str:
        url = repo_url.strip()
        if url.startswith("git@"):
            hostname, _, path = url[len("git@"):].partition(":")
            url = f"https://{hostname}/{path}"
        return url[: -len(".git")] if url.endswith(".git") else url


class BranchCitations:
    """The citation of the branch each folder's checkout has out (``GitCitation.from_branch``), kept for as long as the
    checkout's ``HEAD`` holds the same words and its configuration, where its origin is written, is unchanged: a board of
    the story map cites the branch on every draw, before an edit is answered too, and the three git processes each draw
    started took 0.05 s of a story's rename on this repository's story map (card c682c9808a5b). The process keeps one
    (``BRANCH_CITATIONS``)."""

    def __init__(self) -> None:
        self._kept: dict[Path, tuple[tuple[object, ...], GitCitation | None]] = {}
        self._guard = threading.Lock()

    def of(self, folder: Path, asked: Callable[[Path], GitCitation | None]) -> GitCitation | None:
        """The citation of folder's checkout as asked says it, asked again only once its checkout changed branch or
        configuration."""
        key = _checkout_state(Path(folder))
        with self._guard:
            kept = self._kept.get(Path(folder))
        if kept is not None and kept[0] == key:
            return kept[1]
        citation = asked(folder)
        with self._guard:
            self._kept[Path(folder)] = (key, citation)
        return citation


def _checkout_state(folder: Path) -> tuple[object, ...]:
    """What says which branch the checkout folder is in has out and where its origin is: the folder that holds its
    ``.git``, the words of its ``HEAD``, and the size and time of change of its configuration; a worktree's ``.git`` file
    names its own ``HEAD`` and the configuration of the repository it shares (``commondir``). Empty for a folder in no
    checkout."""
    for top in (folder, *folder.parents):
        dot = top / ".git"
        if dot.is_dir():
            return (str(top), _bytes_of(dot / "HEAD"), _changed(dot / "config"))
        if dot.is_file():
            text = _bytes_of(dot).decode("utf-8", "replace").strip()
            own = Path(text.removeprefix("gitdir:").strip()) if text.startswith("gitdir:") else None
            if own is None:
                return (str(top), text)
            own = own if own.is_absolute() else top / own
            common = _bytes_of(own / "commondir").decode("utf-8", "replace").strip()
            shared = (own / common) if common else own
            return (str(top), str(own), _bytes_of(own / "HEAD"), _changed(shared / "config"))
    return ()


def _bytes_of(file: Path) -> bytes:
    try:
        return file.read_bytes()
    except OSError:
        return b""


def _changed(file: Path) -> tuple[int, int]:
    try:
        stat = file.stat()
    except OSError:
        return (0, 0)
    return (stat.st_mtime_ns, stat.st_size)


BRANCH_CITATIONS = BranchCitations()
