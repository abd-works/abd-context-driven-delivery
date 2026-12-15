"""SessionFiles - the files of one session: the ones its practices declare, the ones in its folder, and the ones it reads."""

from __future__ import annotations

import os
import stat
import time
import weakref
import zlib
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from pathlib import Path
from typing import TYPE_CHECKING, Iterable, NamedTuple

from harness.graph.file_lines import long_path, walk
from harness.process.whole_path import whole_path, whole_paths_kept
from space.repo.cdd_written import CDD_WRITTEN
from space.session.files.file_deletion import FileDeletion
from space.session.files.file_manager import FileEntry, FileManager, FileText, PathOutsideRootsError, inside_version_control, is_link
from space.session.files.working_copy_files import WORKING_COPY_FILES
from space.session.practices.practice_session_output import publication_of
from space.session.session_log import LOG_FILE
from space.session.session_record import SESSION_FILE

if TYPE_CHECKING:
    from space.session.practices.file_listing import FileListing
    from space.session.session import Session


class NamedPathNotFoundError(FileNotFoundError):
    """Raised when a call names a path that is not in its session's project, or, for a reader that reads only under the
    session's root, such as its graph, not under that root: working on it would work on nothing, and an empty result
    reads as if all were well. It names the path, the project it was read from, and the root when the root refused it."""

    def __init__(self, named: str, project: Path, root: Path | None = None) -> None:
        self.named = named
        self.project = project
        self.root = root
        where = f" under the session's root {root}" if root is not None else ""
        super().__init__(f"nothing{where} at {named}, read from {project}; name paths from the project's root, or absolute")


class EmptyPathNamedError(ValueError):
    """Raised when a call names an empty path, or one of only spaces, as a file or folder to work on: read from the
    project's root it would be the root itself, so the call would work on the whole project nobody named."""

    def __init__(self, named: str) -> None:
        self.named = named
        super().__init__(f"an empty path names no file or folder (named {named!r}); name paths from the project's root, or absolute")


class RootDeleteRefused(PermissionError):
    """A delete aimed at one of the session's roots, the folder it works in or a folder a practice writes under, or at a
    folder holding one: deleting it would take every file the session works on there, and leave its practices reading
    and writing into nothing. It names the path refused, and the root it holds when it is not the root itself."""

    def __init__(self, path: str, root: str) -> None:
        if root:
            reason = f"{path} holds {root}, one of the session's roots, which is not deleted: delete the files and folders beside it"
        else:
            reason = f"{path} is one of the session's roots, which is not deleted: delete the files and folders in it"
        super().__init__(reason)
        self.path = path


class PathOutsideAreasError(PermissionError):
    """A delete of a file none of the session's areas holds, or of a folder holding one: the session works on its areas
    alone, so what lies outside them is another's work. It names the path, and the file in it that is outside them."""

    def __init__(self, path: str, outside: str) -> None:
        holds = "" if outside == path else f" holds {outside}, which"
        super().__init__(f"{path}{holds} is in none of the session's areas, so it is not deleted: put it in an area first, with Add to area in the file menu or session.add_to_area")
        self.path = path


# When each file was last written, and its size, as the disk had them: a file with the same stamp holds the same text.
FileStamps = dict[Path, tuple[int, int]]


class FilesLookedAt(NamedTuple):
    """The files one look at the disk found under a folder, those of them that are links themselves, whose real path is
    another file's, and the stamp of each."""

    files: list[Path]
    links: frozenset[Path]
    stamps: FileStamps


class HeldByFidelity(NamedTuple):
    """The files each fidelity held of those it was asked about, by its slug, with what that was worked out from: the
    fidelities' folders and the graph as it was, and each file asked about with its stamp, none for one not listed."""

    made_from: tuple
    asked: dict[Path, tuple[int, int] | None]
    held: dict[str, set[Path]]


class SessionFiles:
    """The files one session works with, read through two file managers that name paths from two tops: the session's
    own, named from its workpath, which a page lists and reads; and one named from the project's top, which reads and
    finds the files the board names that way. The folder files are its log, handoffs, kept notes, and reports. The files a practice declares are each fidelity's own, through its
    FidelitySessionOutput."""

    def __init__(self, session: Session) -> None:
        self._session = session
        self._file_manager: FileManager | None = None
        # The roots, as the practices name them, the held file manager was made for.
        self._roots_named: frozenset[Path] = frozenset()
        self._project_files: FileManager | None = None
        self._project_roots_named: tuple[Path | str, ...] = ()
        # The files of the working copies the session reads, listed once for every search and listing of its files.
        self._listing = WORKING_COPY_FILES
        # The files the session's branch changed, which the board's changed-files filter reads.
        self.branch_changes = BranchChanges(session)
        # The files changed since the last commit, which the guidance panel's Changes counts and shows alone.
        self.uncommitted = UncommittedFiles(session)
        # Each folder's files as last looked at on the disk, with the listing they were looked at for: looking at some
        # 7,000 files takes seconds, so the look is kept for as long as the working copy's listing is.
        self._looked: dict[Path, tuple[list[str], FilesLookedAt]] = {}
        # under_root's answer, with the files and the branch's changes it was made from.
        self._under_root: tuple[list[Path], set[Path], list[FileEntry]] | None = None
        # The files each fidelity holds, with what they were worked out from (``_held_by_fidelity``).
        self._by_fidelity: HeldByFidelity | None = None

    @property
    def file_manager(self) -> FileManager:
        """The session's file manager, held in memory, reading under the session's roots: the folder each practice works
        in, as the repository's ``.context/config.json`` names it or by the practice's default, the folder its declared
        outputs sit under, and each folder those outputs are written in, such as the ``story_tests`` beside the Stories
        root's ``.context``. A new one when those roots change."""
        practices = self._session.own_practices.values()
        named = frozenset(
            {practice.folder for practice in practices}
            | {practice.output_root for practice in practices}
            | {folder for practice in practices for folder in practice.output_folders}
        )
        if self._file_manager is None or self._roots_named != named:
            # Resolving a path asks the file system, so the roots are resolved only when the roots named change.
            roots = tuple(sorted({Path(root).resolve() for root in named}))
            self._file_manager = FileManager(self._session.work_root, roots, self._session.record, self._listing)
            self._roots_named = named
        return self._file_manager

    @property
    def _from_project(self) -> FileManager:
        """A file manager named from the project's top that reads the repository, the checkout the session works in,
        such as its ticket's worktree beside the repository, whose graph reads files outside the session's roots, like
        the examples module a story test imports; the session's roots; and the session's own folders, its record folder,
        which a ticket's session keeps in the main checkout's ``.sessions`` outside its worktree, and its work folder;
        held, and a new one when those change."""
        repo_root = self._session.repo.root
        roots = (repo_root, Path(self._session.checkout.root), *self.file_manager.roots, *self._own_folders)
        if self._project_files is None or self._project_roots_named != roots:
            self._project_files = FileManager(repo_root, roots, self._session.record, self._listing)
            self._project_roots_named = roots
        return self._project_files

    def find(self, pattern: str) -> list[Path]:
        """The files pattern names, written from the top of the session's checkout, wherever they are in it: the
        file manager named from the project's top searches it."""
        return self._from_project.find(pattern)

    def find_each(self, patterns: Iterable[str]) -> dict[str, list[Path]]:
        """The files each of patterns names, by pattern, as ``find`` finds them, with the session's roots worked out
        once for all of them: worked out again for each pattern, a fidelity that declares twenty patterns took a
        quarter of a second to list."""
        searched = self._from_project
        return {pattern: searched.find(pattern) for pattern in dict.fromkeys(patterns)}

    @property
    def _own_folders(self) -> tuple[Path, ...]:
        """The session's record folder and its work folder, once when they are the same folder."""
        folders = (self._session.record_folder, self._session.work_folder)
        return tuple(dict.fromkeys(folder for folder in folders if folder is not None))

    def in_folder(self) -> list[FileEntry]:
        """Every file in the session's record folder and its work folder, each with its path from the project. What a
        change to session.json leaves beside it, its lock file and a killed writer's staged text, is no file of the
        session's work, so it is left out."""
        repo = self._session.repo
        record = self._session.record
        files = sorted(path for folder in self._own_folders if folder.is_dir() for path in _files_below(folder) if not record.is_left_beside(path))
        return [FileEntry(repo.path_from_top(path), True) for path in files]

    def in_workpath(self) -> list[FileEntry]:
        """Every file directly in the folder the session works in, each with its path from the project; its folders
        are left out, so a workpath of the whole repository lists only the repository's top files."""
        repo = self._session.repo
        files = sorted(path for path in self._session.work_root.iterdir() if path.is_file())
        return [FileEntry(repo.path_from_top(path), True) for path in files]

    def under_root(self) -> list[FileEntry]:
        """Every file under the folder the session works in, its folders included, each with its path from the project
        and whether the session's branch changed it: in a repository the files git tracks or would track there, so what
        .gitignore leaves out, such as node_modules or a build, is left out; elsewhere every file under it but those
        folders' kind."""
        root = self._session.work_root
        # Git says which files there are and which the branch changed in about the same time, so both are asked at once.
        with ThreadPoolExecutor(max_workers=1) as beside:
            changes = beside.submit(self.branch_changes.files)
            looked = self._look_at(root)
            changed = changes.result()
        held = self._under_root
        if held is not None and held[0] is looked.files and held[1] is changed:
            return held[2]
        entries = self._entries_of(root, looked, changed)
        self._under_root = (looked.files, changed, entries)
        return entries

    def _entries_of(self, root: Path, looked: FilesLookedAt, changed: set[Path]) -> list[FileEntry]:
        """Each file looked found under root, in path order, with its path from the project and whether it is in changed,
        the real paths of the files the branch changed."""
        from_top = self._session.repo.path_from_top
        marked = self._changed_under(root, looked, changed)
        return [FileEntry(from_top(path), True, path in marked) for path in sorted(looked.files)]

    def _changed_under(self, root: Path, looked: FilesLookedAt, changed: set[Path]) -> set[Path]:
        """The files looked found under root that are in changed, as looked names them. A file is listed under no linked
        folder, so its real path is root's with its own name below it, and only root's and a link's own are asked of the
        disk: asked for each of some 8,000 files, it was most of the seconds a page waited for its list."""
        if not changed:
            return set()
        real = root.resolve()
        named = {root / path.relative_to(real) for path in changed if path.is_relative_to(real)}
        return (named - looked.links) | {link for link in looked.links if link.resolve() in changed}

    def named_from_work_root(self, paths: Iterable[str]) -> list[str]:
        """paths, each named from the project's top as a listing names it, named from the folder the session works in, as
        the nodes of its graph name their files."""
        top = os.path.relpath(self._session.repo.root, self._session.work_root)
        return [Path(os.path.normpath(os.path.join(top, path))).as_posix() for path in paths]

    def in_roots(self) -> list[FileEntry]:
        """Every file in the session's folders: under the folder it works in, as ``under_root`` lists it, and in each
        root outside it, a file a person added as a root itself; each once, in path order, with whether the branch
        changed it."""
        work_root = self._session.work_root.resolve()
        outside = [root for root in self._roots if root != work_root and work_root not in root.parents]
        listed = self.under_root()
        if not outside:
            return listed
        changed = self.branch_changes.files()
        files = {Path(entry.path): entry for entry in listed}
        for entry in (entry for root in outside for entry in self._entries_of(root, self._look_at(root), changed)):
            files.setdefault(Path(entry.path), entry)
        return [files[path] for path in sorted(files)]

    def listed_by(self, listing: FileListing, entries: list[FileEntry]) -> list[FileEntry]:
        """entries, files of the session's folders, each with the fidelities whose files it is and the link it is
        published at, as listing lists them for the selection (``of_root``): Session files, the rule
        ticket.files_under_workpath answers by. The files the session's areas are written in are asked for first, since
        that has the graph read them, and which fidelity holds a file is the graph's to say once it has read it: asked the
        other way round, the first list of a server differed from the next, and the next worked both out again."""
        self._session.filter.area_files
        return [listing.of_root(entry) for entry in self._placed(entries)]

    def every_one_by(self, listing: FileListing, entries: list[FileEntry]) -> list[FileEntry]:
        """entries, files of the session's folders, each with the link it is published at, every one listed whatever is
        selected (``of_any``): All files, which no practice, fidelity or format filter narrows. No fidelity is asked
        which files are its: deciding that reads the session's knowledge graph, so a listing of some 8,000 files would
        wait out the graph's first read after a restart, minutes on a whole repository, for fidelities All files never
        filters on (card ae8177b9ed81)."""
        repo = self._session.repo.root
        return [listing.of_any(entry.linked(publication_of(repo / entry.path))) for entry in entries]

    def _placed(self, entries: list[FileEntry]) -> list[FileEntry]:
        """entries, each with the fidelities whose files it is (none for a file no fidelity declares) and the link it is
        published at."""
        repo = self._session.repo.root
        files = [repo / entry.path for entry in entries]
        held = self._held_by_fidelity(files)
        return [entry.belonging_to([slug for slug, own in held.items() if file in own]).linked(publication_of(file)) for entry, file in zip(entries, files)]

    def _held_by_fidelity(self, files: list[Path]) -> dict[str, set[Path]]:
        """The files among files each fidelity of the session's practices holds, by its slug, each fidelity asked once
        about all of them: what it reads to decide, such as its roots' real paths, is worked out once, not again for each
        of some 6,000 files. None of a fidelity whose practice works in no session, nor of a practice switched off in the
        session, which a page hides the fidelities of and which would otherwise read the graph for nothing, as DDD's
        claims do (card 16954ff0f043). Kept while those fidelities, the folders they write in, and what the graph holds
        and has read stay as they are, and asked again only about the files added or changed since: a list asked again
        asked every fidelity about every file again."""
        outputs = {
            fidelity.slug: fidelity.session_output
            for practice in self._session.own_practices.values() if practice.enabled
            for fidelity in practice.fidelities if fidelity.session_output is not None
        }
        root = self._session.work_root
        stamps = self.stamps_at(root)
        asked = {file: stamps.get(file) for file in files}
        made_from = ({slug: output.roots for slug, output in outputs.items()}, self._graph_as_read())
        kept = self._by_fidelity
        if kept is None or kept.made_from != made_from:
            kept = HeldByFidelity(made_from, {}, {slug: set() for slug in outputs})
        changed = [file for file, stamp in asked.items() if stamp is None or kept.asked.get(file) != stamp]
        if changed or len(asked) != len(kept.asked):
            stay = asked.keys() - changed
            with whole_paths_kept(self.whole_paths_at(root)):
                held = {slug: (kept.held[slug] & stay) | set(output.written.held_among(changed)) for slug, output in outputs.items()}
            kept = HeldByFidelity(made_from, asked, held)
        self._by_fidelity = kept
        return kept.held

    def _graph_as_read(self) -> tuple | None:
        """What tells the session's graph as it is now from the same one once it holds, or has read, anything else, and
        from one made again; none while it is not made, which asking never makes."""
        if self._session.session_graph.node_counter is None:
            return None
        graph = self._session.session_graph.graph
        # The manifest, made again for each file the graph reads, says which files those are.
        read = weakref.ref(graph.manifest) if graph.manifest is not None else None
        return weakref.ref(graph), graph.build.revision, graph.render_stamps.revision, read

    def files_at(self, root: Path) -> list[Path]:
        """The file root is, or every file under the folder it is, as ``under_root`` lists a folder's files: each once,
        under its own path, so a file reached through a link under root is left out, listed under its own path when that
        is in a root and not at all when it lies outside every root; what a change to a session.json leaves beside it is
        no one's work and is left out; and a root inside a .git folder lists nothing, as git lists nothing there."""
        return self._look_at(root).files

    def stamps_at(self, root: Path) -> FileStamps:
        """Each file ``files_at`` lists for root with its stamp, so what was worked out from them is told from what must
        be worked out again; the same one while the listing is kept."""
        return self._look_at(root).stamps

    def whole_paths_at(self, root: Path) -> dict[str, Path]:
        """The whole path of each file ``files_at`` lists for root but a link, by the path it lists: a file is listed
        under no linked folder, so its whole path is root's with its own name below it, and the disk is not asked."""
        looked, real = self._look_at(root), whole_path(root)
        named = {str(path): path for path in looked.files if path not in looked.links}
        return named if real == root else {name: real / path.relative_to(root) for name, path in named.items()}

    def _look_at(self, root: Path) -> FilesLookedAt:
        """The files ``files_at`` lists for root, with those of them that are links."""
        if inside_version_control(root.parts):
            return FilesLookedAt([], frozenset(), {})
        if root.is_file():
            found = root.lstat()
            return FilesLookedAt([root], frozenset([root] if is_link(root) else []), {root: _stamp_of(found)})
        if not root.is_dir():
            return FilesLookedAt([], frozenset(), {})
        if not self._session.repo.is_clone:
            return self._on_disk(root, self._walked_under(root))
        names = self._listing.tracked_under(root)
        held = self._looked.get(root)
        if held is not None and held[0] is names:
            return held[1]
        looked = self._on_disk(root, [root / name for name in names])
        self._looked[root] = (names, looked)
        return looked

    def _on_disk(self, root: Path, listed: list[Path]) -> FilesLookedAt:
        """The files among listed, files under root, that are on the disk under their own path and someone's work."""
        record = self._session.record

        @cache
        def is_under_a_link(folder: Path) -> bool:
            # A linked folder between root and a file would lead the listing to the file twice, or to one outside root.
            return folder != root and (is_link(folder) or is_under_a_link(folder.parent))

        links, stamps = set(), {}
        for path in listed:
            found = _file_at(path)
            if found is None or record.is_left_beside(path) or is_under_a_link(path.parent):
                continue
            stamps[path] = _stamp_of(found)
            if stat.S_ISLNK(found.st_mode):
                links.add(path)
        return FilesLookedAt(list(stamps), frozenset(links), stamps)

    def _walked_under(self, root: Path) -> list[Path]:
        return [path for path in _files_below(root) if not UNREAD_FOLDERS.intersection(path.relative_to(root).parts)]

    def read(self, path: str) -> FileText:
        """The text of path, a file in the session's repository or under a folder its practices write to, such as its
        ticket's worktree beside the repository, with the version a write of it gives back; no text when the file is
        gone. A path inside a .git folder is refused (*VersionControlPathRefused*)."""
        return self._from_project.read(path)

    def write(self, path: str, text: str, version: str = "") -> FileText:
        """Save text as path, a file in the session's repository or under a folder its practices write to, named from
        the project's top as ``read`` names it; version is the one ``read`` answered, none for a new file. A file changed
        on disk since that read is refused (*FileChangedSinceReadError*), as is the session's own session.json
        (*SessionRecordWriteRefused*), which only its record writes, and a path inside a .git folder."""
        return self._from_project.write(path, text, version)

    def delete(self, named: str | Path) -> str:
        """Delete the file or folder named, a folder with every file in it, and answer its path from the project. What
        may be deleted lies under the session's roots: a path outside them is refused (*PathOutsideRootsError*), as is a
        root itself (*RootDeleteRefused*), a path not there (*NamedPathNotFoundError*), and, by the file manager, the
        session's own session.json or a folder holding it, and anything inside a .git folder. Once the session has
        areas, a file none of them holds, or a folder holding one, is refused too (*PathOutsideAreasError*), but for what
        lies in the session's own folders."""
        target = self._deletable(named)
        FileDeletion(str(named), target, self._session.record).run()
        self._listing.changed()
        return self._session.repo.path_from_top(target)

    def _deletable(self, named: str | Path) -> Path:
        """The path named, a link itself and not what it points to, once it lies under the session's roots and neither is
        nor holds one of them: every path a delete removes is checked before anything is deleted."""
        if not str(named).strip():
            raise EmptyPathNamedError(str(named))
        target = self._from_project.unfollowed(str(self._session.checkout.root / named))
        if not os.path.lexists(target):
            raise NamedPathNotFoundError(str(named), self._session.checkout.root)
        if not self.in_root(target):
            raise PathOutsideRootsError(str(named))
        root = next((root for root in self._roots if root == target or (target in root.parents and root.exists())), None)
        if root is not None:
            held = "" if root == target else self._session.repo.path_from_top(root)
            raise RootDeleteRefused(str(named), held)
        self._refuse_outside_areas(target)
        return target

    def _refuse_outside_areas(self, target: Path) -> None:
        outside = self._outside_areas(target)
        if outside is not None:
            raise PathOutsideAreasError(self._session.repo.path_from_top(target), outside)

    def _outside_areas(self, target: Path) -> str | None:
        """The first file at target, a file or a folder, that none of the session's areas holds, from the project's top;
        none when they hold it whole, or when it lies in one of the session's own folders, which no area needs to hold."""
        if any(folder.resolve() in (target, *target.parents) for folder in self._own_folders):
            return None
        areas, from_top = self._session.filter.area_files, self._session.repo.path_from_top
        if areas.holds(from_top(target)):
            return None
        files = _files_below(target) if target.is_dir() and not is_link(target) else [target]
        return next((name for name in map(from_top, sorted(files)) if not areas.holds(name)), None)

    def existing(self, named: str | Path) -> Path:
        """The path named, read as the session reads every path its agent writes (``SessionPaths.path_named``), once
        something is there; refused otherwise. An empty name is refused (*EmptyPathNamedError*), never read as the
        project's root."""
        if not str(named).strip():
            raise EmptyPathNamedError(str(named))
        path = self._session.paths.path_named(named)
        if not path.exists():
            raise NamedPathNotFoundError(str(named), self._session.checkout.root)
        return path

    def from_root(self, named: str | Path) -> str:
        """The path named, which must be there under one of the session's roots, written from the session's root the way
        the session's graph names its files, a file above it with ``..``, such as a story test in the story_tests a
        fidelity writes to; a path outside every root is refused, since the graph would read nothing for it."""
        path = self.existing(named)
        if not self.in_root(path):
            raise NamedPathNotFoundError(str(named), self._session.checkout.root, self._session.work_root)
        return self.written_from_root(path)

    def written_from_root(self, path: Path) -> str:
        """path, resolved, written from the session's root as the session's graph names its files, whether or not
        anything is there now: a file just deleted is still named so, for the graph to drop what it read from it."""
        return Path(os.path.relpath(path, self._session.work_root)).as_posix()

    def in_root(self, path: Path) -> bool:
        """Whether path lies under one of the session's roots: the folders its file manager reads, its root among them."""
        return any(path == root or root in path.parents for root in self._roots)

    @property
    def _roots(self) -> tuple[Path, ...]:
        """The session's roots, resolved: the folder it works in and each folder its file manager reads."""
        return (Path(self._session.work_root).resolve(), *self.file_manager.roots)


def _files_below(folder: Path) -> list[Path]:
    """Every file in folder and the folders below it, however long its path, each named under folder."""
    return [Path(found, name) for found, _folders, names in walk(folder) for name in names]


def _stamp_of(found: os.stat_result) -> tuple[int, int]:
    return found.st_mtime_ns, found.st_size


def _file_at(path: Path) -> os.stat_result | None:
    """What the disk says of path, a file or a link to one, itself and not what it points to, in one look; none when it
    holds neither."""
    try:
        found = os.lstat(long_path(path))
    except OSError:
        return None
    is_there = long_path(path).is_file() if stat.S_ISLNK(found.st_mode) else stat.S_ISREG(found.st_mode)
    return found if is_there else None


# The folders a root outside a repository never lists files from: version control, dependencies, builds, caches.

# How long a session keeps the files its branch changed before git is asked again.
CHANGED_KEPT_SECONDS = 3.0


# How long git's answer of the files not committed is kept, so a page's list, its count and its wait ask once.
UNCOMMITTED_KEPT_SECONDS = 2.0


# The folders a walk under a root that is not a repository leaves out: tools, caches, and builds hold no one's work.
UNREAD_FOLDERS = frozenset({".git", "node_modules", "dist", "build", "__pycache__", ".venv", ".pytest_cache"})


class BranchChanges:
    """The files one session's branch changed since it left the default branch, which the board's changed-files filter
    reads."""

    def __init__(self, session: Session) -> None:
        self._session = session
        # When git was last asked, and the files it answered; nothing before the first ask.
        self._held: tuple[float, set[Path]] | None = None

    def files(self) -> set[Path]:
        """The files the session's branch changed since it left the default branch, with its uncommitted changes when
        it is checked out; none for a project that is no clone. The main session works in the repository's own folder,
        on whatever branch that folder has checked out, so its changes are that branch's, as a ticket's are its own
        branch's. Asking git takes a moment, and a page lists many fidelities at once, so the answer is kept for
        CHANGED_KEPT_SECONDS."""
        repo = self._session.repo
        if not repo.is_clone:
            return set()
        held = self._held
        if held is not None and time.monotonic() - held[0] < CHANGED_KEPT_SECONDS:
            return held[1]
        branch = repo.branch_named(self._session.name)
        if branch.is_default:
            branch = repo.current_branch
        # A branch checked out in a worktree of its own, such as a ticket's, has its changed files there, not in the
        # clone the session was reached through.
        checkout = branch.checkout if branch.exists else None
        root = checkout.root if checkout is not None else repo.root
        changed = {(root / path).resolve() for path in branch.changed_files()}
        self._held = (time.monotonic(), changed)
        return changed


class UncommittedFiles:
    """The files of one session's folders changed or added since the last commit of the checkout it works in, which the
    guidance panel's Changes counts and shows alone: those there to open, so not one deleted, and never a file CDD itself
    writes as it works, such as a session's log and its session.json, which a press in the panel changes."""

    # The files CDD keeps of each session, changed by working in it.
    _OF_SESSIONS = (LOG_FILE, SESSION_FILE)

    def __init__(self, session: Session) -> None:
        self._session = session
        # When git was last asked, and the files it answered; nothing before the first ask.
        self._held: tuple[float, list[Path]] | None = None

    def files(self) -> list[Path]:
        """The files, in path order; none in a folder that is no clone, where nothing is ever committed. Kept for
        UNCOMMITTED_KEPT_SECONDS."""
        held = self._held
        if held is None or time.monotonic() - held[0] >= UNCOMMITTED_KEPT_SECONDS:
            held = self._held = (time.monotonic(), self._asked())
        return held[1]

    @property
    def from_top(self) -> list[str]:
        """The files, each named from the project's top, as a page lists it."""
        return [self._session.repo.path_from_top(path) for path in self.files()]

    @property
    def from_work_root(self) -> list[str]:
        """The files, each named from the folder the session works in, as the nodes of its graph name theirs."""
        root = self._session.work_root
        return [Path(os.path.relpath(path, root)).as_posix() for path in self.files()]

    @property
    def mark(self) -> str:
        """A short text that differs whenever the files do, so a page can wait for the next change."""
        return f"{zlib.crc32(chr(10).join(map(str, self.files())).encode()):08x}"

    def _asked(self) -> list[Path]:
        repo = self._session.repo
        if not repo.is_clone:
            return []
        checkout = self._session.checkout.own_worktree or repo
        roots = (self._session.work_root, *self._session.session_files.file_manager.roots)
        named = [checkout.root / path for path in checkout.working_tree.uncommitted() if not CDD_WRITTEN.holds(path) and Path(path).name not in self._OF_SESSIONS]
        return sorted(path for path in named if any(path.is_relative_to(root) for root in roots) and path.is_file())
