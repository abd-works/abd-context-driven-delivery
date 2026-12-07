"""GraphManifest. What a saved graph was made from, kept inside its ``graph.json`` beside the practices so the two can
never disagree (CDR 0005 §2): the graph key, the file key, and the git key.

- The **graph key** names the saved shape, a fingerprint of the code that made the graph, each practice with the folder
  it was read from, and the pattern overlays applied. Any difference but the code's means the whole graph is made again,
  and says why; a graph made by other code is kept, and its rules run again.
- The **file key** keeps, for every file a full read of the graph reads (each practice's ``candidate_files``), its path
  from the project, its size, its modification time in nanoseconds, and a blake2b-128 hash of its bytes.
- The **git key** keeps the hashes of the checkout's ``HEAD`` and ``index``, and the commit HEAD names, so a checkout,
  pull, reset, stash or merge, made inside CDD or not, makes the next check hash every file.

A check (CDR 0005 §3) hashes every candidate file when the manifest was just opened from its record or the git key
changed; otherwise it hashes only the files whose size or time changed, and those whose time falls within two seconds
of the last check, git's own guard against a change landing in the same tick as the check. A file is changed only when
its hash differs: a time stamp alone never says changed, and after an open or a git change never says unchanged.
"""

from __future__ import annotations

import hashlib
import os
import sys
import threading
import time
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable

from harness.git.git_facts import GitFolder
from harness.graph.graph_rebuilt import REBUILD_SHARE_OF_CHANGED_FILES, GraphRebuilt
from harness.graph.imported_modules import ImportedModules

if TYPE_CHECKING:
    from harness.guidance.guidance import PracticeGuidance

# A content hash is blake2b with a 16-byte (128-bit) digest, written as hex.
_HASH_DIGEST_BYTES = 16
# A file whose modification time falls within this of the last check is hashed again whatever its size and time say:
# it may have changed again within the same clock tick the check read it in.
RACY_WINDOW_NS = 2_000_000_000
# Folders of a code package that hold nothing a graph build runs or reads: caches, installed packages, the inputs specs
# read, the examples story tests import (with the session and app code those examples import in turn), and the web app
# a package serves, its pages, styles and built bundle, which a repin rebuilds though the graph never reads them.
_UNBUILT_CODE_FOLDERS = frozenset({"__pycache__", "node_modules", "_examples", "fixtures", "examples", "app", "dist"})
# Files of a code package a graph build never runs: compiled caches and specs.
_UNBUILT_CODE_ENDINGS = (".pyc", "_spec.py")
# The folder Python finds this project's own packages in (``harness``, ``cdd_guidance``, ``space``, ``tools``).
_CODE_ROOT = Path(__file__).resolve().parents[2]
# The fingerprint this process took of each set of code folders, taken once (``CodeFingerprint.of_code``).
_TAKEN: dict[tuple[Path, ...], CodeFingerprint] = {}
_TAKEN_LOCK = threading.Lock()


class GraphManifestUnreadable(ValueError):
    """A manifest record that is not in the shape this code writes: the saved graph it sits in cannot say what it was
    made from, so the graph is made again whole."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"The saved graph's manifest cannot be read: {reason}")


def content_hash(path: Path) -> str:
    """The blake2b-128 hash of the bytes of the file at path, as hex."""
    with path.open("rb") as file:
        return hashlib.file_digest(file, lambda: hashlib.blake2b(digest_size=_HASH_DIGEST_BYTES)).hexdigest()


class FileState:
    """One candidate file as a file key keeps it: its size, its modification time in nanoseconds, and
    the hash of its content."""

    def __init__(self, size: int, mtime_ns: int, content_hash: str) -> None:
        self.size = size
        self.mtime_ns = mtime_ns
        self.content_hash = content_hash

    @classmethod
    def from_file(cls, path: Path, stat: os.stat_result) -> FileState:
        """The file at path, whose stat is given, with its content hashed now."""
        return cls(stat.st_size, stat.st_mtime_ns, content_hash(path))

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> FileState:
        return cls(int(record["size"]), int(record["mtime_ns"]), str(record["hash"]))

    @property
    def record(self) -> dict[str, Any]:
        return {"size": self.size, "mtime_ns": self.mtime_ns, "hash": self.content_hash}

    def is_stated_unchanged(self, stat: os.stat_result, last_checked_ns: int) -> bool:
        """Whether stat says the file is as this state kept it, so it need not be hashed: the same size and time, and a
        time not within ``RACY_WINDOW_NS`` of the last check, when a change in the same tick would leave both alike."""
        same = stat.st_size == self.size and stat.st_mtime_ns == self.mtime_ns
        return same and self.mtime_ns < last_checked_ns - RACY_WINDOW_NS


class FileCheck:
    """What one check of the candidate files found against a file key: the files whose content hash changed, those the
    key lacked, those the key held that are no longer there, and the key as the files are now. A rename is the old path
    removed and the new one added."""

    def __init__(self, changed: list[str], added: list[str], removed: list[str], key: FileKey) -> None:
        self.changed = sorted(changed)
        self.added = sorted(added)
        self.removed = sorted(removed)
        self.key = key

    @property
    def files_to_read(self) -> list[str]:
        """Every file the graph reads again, by its path from the project: the changed, the added and the removed."""
        return sorted({*self.changed, *self.added, *self.removed})


class FileKey:
    """Every candidate file of one project, by its path from the project, with its size, time and content hash, and
    when the files were last checked."""

    def __init__(self, project: Path, states: dict[str, FileState], checked_ns: int) -> None:
        self._project = Path(project).resolve()
        self._states = dict(states)
        self._checked_ns = checked_ns

    @classmethod
    def of_files(cls, project: Path, files: Iterable[Path]) -> FileKey:
        """The key of files as they are now, each one hashed."""
        return cls(project, {}, 0).checked(files, every=True).key

    @classmethod
    def from_record(cls, project: Path, record: dict[str, Any]) -> FileKey:
        states = {str(path): FileState.from_record(state) for path, state in dict(record["files"]).items()}
        return cls(project, states, int(record["checked_ns"]))

    @property
    def record(self) -> dict[str, Any]:
        return {"checked_ns": self._checked_ns, "files": {path: self._states[path].record for path in sorted(self._states)}}

    @property
    def paths(self) -> list[str]:
        """Each file the key keeps, by its path from the project, sorted."""
        return sorted(self._states)

    def state_of(self, path: str) -> FileState | None:
        """What the key keeps of the file at path, from the project; none for a file it does not keep."""
        return self._states.get(path)

    def keeps_as_is(self, path: Path) -> bool:
        """Whether the key keeps the file at path with the content it holds now."""
        kept = self._states.get(self._name_of(path))
        return kept is not None and path.is_file() and content_hash(path) == kept.content_hash

    def checked(self, files: Iterable[Path], every: bool) -> FileCheck:
        """files, the candidate files as they are listed now, compared with this key: with every, each one is hashed;
        otherwise only those whose size or time changed, or whose time falls within ``RACY_WINDOW_NS`` of the last
        check. A file whose time changed and content did not is not changed; the key answered keeps its new time."""
        checked_ns = time.time_ns()
        states: dict[str, FileState] = {}
        changed: list[str] = []
        added: list[str] = []
        for path in files:
            name = self._name_of(Path(path))
            if name in states:
                continue
            state = self._state_now(Path(path), self._states.get(name), every)
            if state is None:
                continue
            kept = self._states.get(name)
            if kept is None:
                added.append(name)
            elif state.content_hash != kept.content_hash:
                changed.append(name)
            states[name] = state
        removed = [name for name in self._states if name not in states]
        return FileCheck(changed, added, removed, FileKey(self._project, states, checked_ns))

    def read_again(self, files: Iterable[Path]) -> FileKey:
        """This key after the graph read files again outside a check, as a refresh of the files an action wrote reads
        them: each file it keeps that is still there hashed now, before the read, and each that is gone left out. A file
        it never kept stays out, so the next check finds it added and reads it again: reading a file twice is safe,
        while keeping an old hash for a file the graph read since would let a change back to that content go unseen."""
        states = dict(self._states)
        for path in files:
            name = self._name_of(Path(path))
            if name not in states:
                continue
            state = self._state_now(Path(path), None, every=True)
            if state is None:
                del states[name]
            else:
                states[name] = state
        return FileKey(self._project, states, self._checked_ns)

    def _state_now(self, path: Path, kept: FileState | None, every: bool) -> FileState | None:
        """The file at path as it is now, hashed unless kept and its stat say it is unchanged; none when it is gone."""
        try:
            stat = path.stat()
            if kept is not None and not every and kept.is_stated_unchanged(stat, self._checked_ns):
                return kept
            return FileState.from_file(path, stat)
        except FileNotFoundError:
            return None

    def _name_of(self, path: Path) -> str:
        """path as the key names it: from the project, with forward slashes; a path outside the project whole."""
        absolute = path.absolute()
        try:
            return absolute.relative_to(self._project).as_posix()
        except ValueError:
            return absolute.resolve().as_posix()


class GitKey:
    """What a checkout's git says of the state of its files: the hashes of its own ``HEAD`` and
    ``index``, what HEAD names, and the commit HEAD names. A linked worktree's ``.git`` is a file naming its own git
    folder, which holds its HEAD and index; its refs are in the main clone's git folder (*GitFolder*). A folder in no
    checkout has the empty key."""

    def __init__(self, head_hash: str, index_hash: str, head: str, commit: str) -> None:
        self.head_hash = head_hash
        self.index_hash = index_hash
        self.head = head
        self.commit = commit

    @classmethod
    def of_checkout(cls, folder: Path) -> GitKey:
        """The key of the checkout folder sits in: the nearest folder at or above it holding a ``.git``."""
        start = Path(folder).resolve()
        top = next((candidate for candidate in (start, *start.parents) if (candidate / ".git").exists()), None)
        git = GitFolder(top) if top is not None else None
        own = git.own_folder() if git is not None else None
        if own is None or not (own / "HEAD").is_file():
            return cls("", "", "", "")
        index = own / "index"
        head = own / "HEAD"
        return cls(content_hash(head), content_hash(index) if index.is_file() else "", head.read_text(encoding="utf-8").strip(), git.head_commit())

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> GitKey:
        return cls(str(record["head_hash"]), str(record["index_hash"]), str(record["head"]), str(record["commit"]))

    @property
    def record(self) -> dict[str, str]:
        return {"head_hash": self.head_hash, "index_hash": self.index_hash, "head": self.head, "commit": self.commit}

    def __eq__(self, other: object) -> bool:
        return isinstance(other, GitKey) and other.record == self.record

    def __hash__(self) -> int:
        return hash(tuple(self.record.values()))


class CodeFingerprint:
    """The code a graph is made with, as one content hash: every file of the folders that hold it (the graph's own code,
    each held practice's package, and the package of each overlay it reads: each applied pattern, and each supplement
    its practices hold, such as TDD, which applies whatever patterns are chosen), and every module of the project's own
    packages those folders' code imports, followed through what each of those imports in turn, such as the shared
    source readers and the guidance code. Every file a build may run or read is in it, the prose its violations are
    written from among them; caches, installed packages, specs, the inputs and examples tests read, and the web apps the
    packages serve are not, so a repin that changes only a page, a style or a bundle keeps the saved graph. A process takes the
    fingerprint of its code once (``of_code``): the code it runs does not change while it runs."""

    def __init__(self, folders: list[Path], code_root: Path) -> None:
        self._folders = sorted({Path(folder).resolve() for folder in folders})
        self._code_root = Path(code_root).resolve()

    @classmethod
    def of_code(cls, practices: Iterable[PracticeGuidance], overlays: Iterable[PracticeGuidance]) -> CodeFingerprint:
        """The fingerprint of the graph's code, its practices' packages, the packages of the patterns and supplements
        whose overlays it reads, and the code they import: taken once in this process for each set of packages."""
        packages = [Path(sys.modules[type(guidance).__module__].__file__).parent for guidance in [*practices, *overlays]]
        folders = tuple(sorted({Path(folder).resolve() for folder in [Path(__file__).parent, *packages]}))
        with _TAKEN_LOCK:
            taken = _TAKEN.get(folders)
            if taken is None:
                taken = _TAKEN[folders] = cls(list(folders), _CODE_ROOT)
            return taken

    @property
    def folders(self) -> list[Path]:
        return list(self._folders)

    @cached_property
    def files(self) -> list[Path]:
        """Every file in the fingerprint: each built file of its folders, and each module their code imports."""
        built = [path for folder in self._folders for path in self._built_files(folder)]
        imported = ImportedModules(self._code_root).of_files(path for path in built if path.suffix == ".py")
        return sorted({*built, *(path for path in imported if not path.name.endswith(_UNBUILT_CODE_ENDINGS))})

    @cached_property
    def digest(self) -> str:
        """The hash of every file's path, from the code's root, and its content, in a fixed order."""
        digest = hashlib.blake2b(digest_size=_HASH_DIGEST_BYTES)
        for path in self.files:
            digest.update(f"{self._name_of(path)}\0{content_hash(path)}\n".encode("utf-8"))
        return digest.hexdigest()

    def _name_of(self, path: Path) -> str:
        """path from the code's root, so the same code checked out in another folder has the same fingerprint."""
        try:
            return path.relative_to(self._code_root).as_posix()
        except ValueError:
            return path.as_posix()

    def _built_files(self, folder: Path) -> list[Path]:
        found: list[Path] = []
        for dirpath, dirnames, filenames in os.walk(folder):
            dirnames[:] = [name for name in dirnames if name not in _UNBUILT_CODE_FOLDERS and not name.startswith(".")]
            found.extend(Path(dirpath) / name for name in filenames if not name.endswith(_UNBUILT_CODE_ENDINGS))
        return found


def _read_from(root: Path, folders: list[Path]) -> str:
    """Where a practice is read from, as a graph's key names it: its root, and the folders under it the read keeps to."""
    named = Path(root).resolve().as_posix()
    return f"{named} under {', '.join(Path(folder).resolve().as_posix() for folder in folders)}" if folders else named


class GraphKey:
    """What makes a saved graph the graph this code would make: the shape it was saved in, the
    fingerprint of the code that made it, each practice by key with the folder it was read from, and the overlays
    applied. A key whose shape, practices, roots or overlays differ gives the reasons the whole graph is made again; one
    made by other code does not, since a cdd server restarted on new code holds the saved graph, reads again only the
    files changed since and runs every rule again (``code_differs_from``): a reader change every saved node must meet
    raises the saved shape instead."""

    def __init__(self, shape: int, code: str, practices: dict[str, str], overlays: list[str]) -> None:
        self.shape = shape
        self.code = code
        self.practices = dict(practices)
        self.overlays = list(overlays)

    @classmethod
    def now(cls, shape: int, practice_roots: dict[str, Path], overlays: list[str], code: CodeFingerprint, folders_read: dict[str, list[Path]] | None = None) -> GraphKey:
        """The key of a graph made now in shape, of the practices read from practice_roots, with overlays, by code; a
        practice of folders_read is read only under its folders there, so a graph read under others is another graph."""
        under = folders_read or {}
        roots = {key: _read_from(root, under.get(key, [])) for key, root in practice_roots.items()}
        return cls(shape, code.digest, roots, overlays)

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> GraphKey:
        practices = {str(key): str(root) for key, root in dict(record["practices"]).items()}
        return cls(int(record["shape"]), str(record["code"]), practices, [str(overlay) for overlay in record["overlays"]])

    @property
    def record(self) -> dict[str, Any]:
        return {"shape": self.shape, "code": self.code, "practices": dict(sorted(self.practices.items())), "overlays": list(self.overlays)}

    def differences_from(self, saved: GraphKey) -> list[str]:
        """Each reason the graph saved under saved is not the graph this key names; none when the two agree."""
        reasons = []
        if saved.shape != self.shape:
            reasons.append(f"the saved graph is in shape {saved.shape}, not {self.shape}")
        if set(saved.practices) != set(self.practices):
            reasons.append(f"the saved graph holds {self._listed(sorted(saved.practices), 'practice')}, not {self._listed(sorted(self.practices), 'practice')}")
        reasons.extend(
            f"the saved graph read {key} from {saved.practices[key]}, not {root}"
            for key, root in sorted(self.practices.items())
            if key in saved.practices and saved.practices[key] != root
        )
        if saved.overlays != self.overlays:
            reasons.append(f"the saved graph applied {self._listed(saved.overlays, 'overlay')}, not {self._listed(self.overlays, 'overlay')}")
        return reasons

    def code_differs_from(self, saved: GraphKey) -> bool:
        """Whether the graph saved under saved was made by other code than this key's, so its rules run again."""
        return saved.code != self.code

    def _listed(self, names: list[str], kind: str) -> str:
        return ", ".join(names) if names else f"no {kind}"


class ManifestCheck:
    """What a check of a manifest found: why the whole graph is made again (``rebuilt``), when it is; the files changed,
    added and removed, unless the graph keys differ and no file was checked; the manifest as the files are now, which
    the graph saves once it has read them; and whether every rule runs again (``runs_rules_again``), as it does on a
    graph made by other code."""

    def __init__(self, rebuilt: GraphRebuilt | None, files: FileCheck | None, manifest: GraphManifest | None, runs_rules_again: bool = False) -> None:
        self.rebuilt = rebuilt
        self.files = files
        self.manifest = manifest
        self.runs_rules_again = runs_rules_again

    @property
    def needs_rebuild(self) -> bool:
        return self.rebuilt is not None


class GraphManifest:
    """What one project's saved graph was made from (the graph, file and git keys), and whether every candidate file has
    been hashed since it was opened: a manifest read from its record has not, so its first check hashes them all."""

    def __init__(self, project: Path, graph_key: GraphKey, file_key: FileKey, git_key: GitKey, hashed_since_open: bool) -> None:
        self.project = Path(project).resolve()
        self.graph_key = graph_key
        self.file_key = file_key
        self.git_key = git_key
        self._hashed_since_open = hashed_since_open

    @classmethod
    def made(cls, project: Path, graph_key: GraphKey, files: Iterable[Path]) -> GraphManifest:
        """The manifest of a graph of project made now under graph_key from files, each hashed. The git key is read
        first, so a git change made while the files are hashed makes the next check hash them all again."""
        git_key = GitKey.of_checkout(project)
        return cls(project, graph_key, FileKey.of_files(project, files), git_key, True)

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> GraphManifest:
        """The manifest a saved graph keeps, its files named from the project it names; ``GraphManifestUnreadable`` when
        the record is not one."""
        try:
            project = Path(str(record["project"]))
            return cls(
                project,
                GraphKey.from_record(record["graph"]),
                FileKey.from_record(project, record["files"]),
                GitKey.from_record(record["git"]),
                False,
            )
        except (KeyError, TypeError, ValueError, AttributeError) as reason:
            raise GraphManifestUnreadable(f"{type(reason).__name__}: {reason}") from reason

    @property
    def record(self) -> dict[str, Any]:
        return {"project": self.project.as_posix(), "graph": self.graph_key.record, "git": self.git_key.record, "files": self.file_key.record}

    def read_again(self, files: Iterable[Path]) -> GraphManifest:
        """This manifest after the graph read files again outside a check (``FileKey.read_again``)."""
        return GraphManifest(self.project, self.graph_key, self.file_key.read_again(files), self.git_key, self._hashed_since_open)

    def check(self, graph_key: GraphKey, files: Iterable[Path]) -> ManifestCheck:
        """Compare this manifest with a graph made now under graph_key from files, the candidate files listed now: the
        reasons to make the graph again when the graph keys differ, else the files changed, added and removed."""
        reasons = graph_key.differences_from(self.graph_key)
        if reasons:
            return ManifestCheck(GraphRebuilt.from_reasons(reasons), None, None)
        git_key = GitKey.of_checkout(self.project)
        every = not self._hashed_since_open or git_key != self.git_key
        found = self.file_key.checked(files, every)
        manifest = GraphManifest(self.project, graph_key, found.key, git_key, True)
        return ManifestCheck(self._rebuilt_for(found), found, manifest, graph_key.code_differs_from(self.graph_key))

    def _rebuilt_for(self, found: FileCheck) -> GraphRebuilt | None:
        """A whole rebuild when more than a quarter of the files the graph reads now changed, were added or were
        removed: a whole read is then as cheap as reading them again, and simpler."""
        changed = len(found.files_to_read)
        files = len(found.key.paths)
        if changed > files * REBUILD_SHARE_OF_CHANGED_FILES:
            return GraphRebuilt.from_changes(changed, files)
        return None
