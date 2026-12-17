"""SessionPaths - how one session names the paths a call gives it: from its project's top, under its root, or in its
``.context`` folder."""

from __future__ import annotations

import os
from pathlib import Path
from typing import TYPE_CHECKING

from harness.guidance.documents import load_document
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from space.session.session import Session


class SessionPaths:
    """The paths of one session's project as its calls and its board name them. The cdd server serves every project
    from its own working folder, so a relative path read as given would name a file in the server's checkout; every
    path a call names is read here, from the session's project."""

    def __init__(self, session: Session) -> None:
        self._session = session
        # Each path text this session has resolved, with the folder it resolved to.
        self._resolved_paths: dict[str, Path] = {}
        # Each path text a page listed, by the project's root, with the whole path it names (``listed``).
        self._listed: dict[str, dict[str, Path]] = {}
        # Each path text a page listed, by the project's root, with its name from the root, None outside it (``in_project``).
        self._in_project: dict[str, dict[str, str | None]] = {}
        # Each path text a page listed, by the project's root and the folder it is named from, with its name from there.
        self._named_from: dict[tuple[str, str], dict[str, str]] = {}
        # The answer the session is giving, and whether each path asked in it is a file.
        self._files_seen: tuple[int, dict[Path, bool]] | None = None

    def resolved(self, path: Path) -> Path:
        """path resolved, once for each path text: a board read asks the same few folders thousands of times, and on
        Windows each resolve asks the disk."""
        named = str(path)
        held = self._resolved_paths.get(named)
        if held is None:
            held = self._resolved_paths[named] = path.resolve()
        return held

    def is_file(self, path: Path) -> bool:
        """Whether path is a file, asked of the disk once for each answer the session gives: one board answer asks it
        of the same few roots for every fidelity of every ticket. A session that gives no answer asks every time."""
        answer = self._session.answer
        if answer is None:
            return path.is_file()
        seen = self._files_seen
        if seen is None or seen[0] != answer:
            seen = self._files_seen = (answer, {})
        found = seen[1].get(path)
        if found is None:
            found = seen[1][path] = path.is_file()
        return found

    def folder_under_root(self, relative: str) -> Path:
        """The folder relative names under the session's root, such as the folder the project's config names for a practice,
        resolved."""
        return self.resolved(self._session.work_root / relative)

    def context_folder(self, module: str = "") -> Path:
        """The .context folder of the session's root, or of a module folder under it, where sketches and grill answers
        go so they outlast the session. A module named as a .context folder is that folder, and a root inside a .context
        or .sessions folder uses that project's .context, so nothing is written into a session's own folder."""
        root = self._session.work_root
        folder = root / module if module else root
        for candidate in (folder, *folder.parents):
            if candidate.name == ".context":
                return candidate
            if candidate.name == ".sessions":
                return candidate.parent / ".context"
        return folder / ".context"

    def sketch(self, module: str = "") -> Path:
        """The session's sketch, in the .context folder of its root or of a module under it: a session is named for the
        subject it works on, so its sketch is too, and one file holds every practice's section."""
        return self.context_folder(module) / self._sketch_name

    def is_sketch(self, file: Path) -> bool:
        """Whether file is the session's sketch, of its root or of a module under it."""
        return file.name == self._sketch_name and file.parent.name == ".context"

    @property
    def _sketch_name(self) -> str:
        return f"{self._session.name or 'main'}-sketch.md"

    def path_named(self, named: str | Path) -> Path:
        """named as a path in this session's project, the way its agent writes one: from the project's root, or
        absolute."""
        return self.paths_named([named])[0]

    def paths_named(self, named: list[str] | list[Path]) -> list[Path]:
        """Each of named as path_named names it, the project's root found once for them all: a page listing every file
        of a repository names thousands, and finding the root asks git and the open sessions which worktree it is."""
        paths = [Path(each) for each in named]
        if all(path.is_absolute() for path in paths):
            return [path.resolve() for path in paths]
        root = self._session.checkout.root
        return [(path if path.is_absolute() else root / path).resolve() for path in paths]

    def document_named(self, content: str = "", paths: list[str] | str | None = None) -> str:
        """The document a call names: content, or the files at paths, read from this session's project."""
        if paths in ("", None, []):
            return load_document(content)
        entries = [paths] if isinstance(paths, (str, Path)) else list(paths)
        return load_document(content, [str(self.path_named(entry)) for entry in entries])

    def from_project(self, path: Path | str) -> str:
        """path as written from the project's top, the way the board names every file and folder."""
        return self._session.repo.path_from_top(path)

    def named_by_tools(self, path: Path | str) -> str:
        """path as a tool names it back, which path_named reads: from the top of the session's own checkout, its
        worktree when it works in one; as it is when it lies outside that. ``from_project`` names it from the main
        clone, where the board is, so a file of a worktree keeps its whole path there."""
        return self._session.checkout.repo.path_from_top(path)

    def listed(self, paths: list[str]) -> list[Path]:
        """Each of paths, files a page lists, as path_named names them, each text looked up on the disk once for the
        session (``whole_path``, which follows a save that puts a new file in its place): the Knowledge Graph app sends
        every file it lists with each node it opens and each tree it reads, and looking up 9,052 of them with every call
        took most of a branch read's 5.5-9.9 s (card 789435d8660d)."""
        root = self._session.checkout.root
        held = self._listed.setdefault(str(root), {})
        for text in paths:
            if text not in held:
                path = Path(text)
                held[text] = whole_path(path if path.is_absolute() else root / path)
        return [held[text] for text in paths]

    def in_project(self, paths: list[str]) -> list[str]:
        """paths, named from the project, as the graph view's graph names its files, which it reads from the project's
        top; any outside the project left out. Each is named from the top once for the session, by the text of the path
        it names, as the system compares paths (``os.path.normcase``): pathlib's is_relative_to and relative_to over
        every folder above each listed file took most of a branch read once they were looked up (card 789435d8660d)."""
        root = str(self._session.checkout.root)
        held = self._in_project.setdefault(root, {})
        missing = [text for text in dict.fromkeys(paths) if text not in held]
        if missing:
            top = os.path.normcase(str(whole_path(root))).rstrip("\\/")
            held.update((text, self._from_top(str(found), top)) for text, found in zip(missing, self.listed(missing)))
        return [name for name in (held[text] for text in paths) if name is not None]

    def named_from(self, folder: str, paths: list[str]) -> list[str]:
        """Each of paths, files a page lists (``listed``), named from folder with forward slashes, as a graph names its
        files from its folder, one above it with ``..``; each named once for the session and folder."""
        held = self._named_from.setdefault((str(self._session.checkout.root), folder), {})
        missing = [text for text in dict.fromkeys(paths) if text not in held]
        if missing:
            held.update((text, Path(os.path.relpath(found, folder)).as_posix()) for text, found in zip(missing, self.listed(missing)))
        return [held[text] for text in paths]

    def _from_top(self, text: str, top: str) -> str | None:
        """text, a whole path, named from top, the project's top folder as ``os.path.normcase`` names it, with forward
        slashes: "." for top itself, None for a path outside it."""
        compared = os.path.normcase(text)
        if compared == top:
            return "."
        if not compared.startswith(top) or compared[len(top)] not in "\\/":
            return None
        return text[len(top) + 1:].replace("\\", "/")
