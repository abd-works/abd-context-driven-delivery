"""GraphManifest. What a saved graph was made from, kept inside its ``graph.json`` beside the practices so the two can
never disagree (CDR 0005 §2): the graph key, the file key, and the git key.

- The **graph key** names the saved shape, each practice with the folder it was read from, and the pattern overlays
  applied. Any difference means the whole graph is made again, and says why. The code that read the files is not in it:
  a cdd server restarted onto other code, as a repin restarts it, holds the saved graph's nodes as they are, and reads
  again only the files whose content changed on disk. The results of its rules do not stand: a whole check runs every
  rule again when other code made them (*RulesCode*).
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
import time
from pathlib import Path
from typing import Any, Iterable

from harness.git.git_facts import GitFolder
from harness.graph.file_lines import long_path, opened_on_disk
from harness.graph.graph_rebuilt import REBUILD_SHARE_OF_CHANGED_FILES, GraphRebuilt
from harness.process.file_calls import FileStated, bytes_read, hashed_into, stated
from harness.process.texts_waiting import text_waiting
from harness.process.whole_path import whole_path

# A content hash is blake2b with a 16-byte (128-bit) digest, written as hex.
_HASH_DIGEST_BYTES = 16
# A file whose modification time falls within this of the last check is hashed again whatever its size and time say:
# it may have changed again within the same clock tick the check read it in.
RACY_WINDOW_NS = 2_000_000_000
# The size a file that waits to be written is kept with, which no file has.
_WAITS = -1


class GraphManifestUnreadable(ValueError):
    """A manifest record that is not in the shape this code writes: the saved graph it sits in cannot say what it was
    made from, so the graph is made again whole."""

    def __init__(self, reason: str) -> None:
        super().__init__(f"The saved graph's manifest cannot be read: {reason}")


def content_hash(path: Path) -> str:
    """The blake2b-128 hash of the bytes of the file at path, as hex, or of those it waits to be written with, which the
    graph reads (``text_waiting``): one that waits has changed, and has not once it is written."""
    waiting = text_waiting(path)
    if waiting is not None:
        return hash_of(waiting.encode("utf-8", "surrogateescape"))
    data = bytes_read(long_path(path))
    if data is not None:
        return hash_of(data)
    with opened_on_disk(path) as file:
        return hashlib.file_digest(file, lambda: hashlib.blake2b(digest_size=_HASH_DIGEST_BYTES)).hexdigest()


def hash_of(data: bytes) -> str:
    """The content hash of a file that holds data."""
    digest = hashlib.blake2b(digest_size=_HASH_DIGEST_BYTES)
    hashed_into(digest, data)
    return digest.hexdigest()


class FileState:
    """One candidate file as a file key keeps it: its size, its modification time in nanoseconds, and
    the hash of its content."""

    def __init__(self, size: int, mtime_ns: int, content_hash: str) -> None:
        self.size = size
        self.mtime_ns = mtime_ns
        self.content_hash = content_hash

    @classmethod
    def from_file(cls, path: Path, stat: os.stat_result | FileStated) -> FileState:
        """The file at path, whose stat is given, with its content hashed now."""
        # The stat of a file that waits says nothing of the text it waits for, so it is hashed at each check.
        return cls(_WAITS if text_waiting(path) is not None else stat.st_size, stat.st_mtime_ns, content_hash(path))

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> FileState:
        return cls(int(record["size"]), int(record["mtime_ns"]), str(record["hash"]))

    @property
    def record(self) -> dict[str, Any]:
        return {"size": self.size, "mtime_ns": self.mtime_ns, "hash": self.content_hash}

    def is_stated_unchanged(self, stat: os.stat_result | FileStated, last_checked_ns: int) -> bool:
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
        self._project = whole_path(project)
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

    @property
    def names(self) -> frozenset[str]:
        """Each file the key keeps, by its path from the project: the same for a key after a read of files it keeps
        again, as an edit's read of its own file gives."""
        return frozenset(self._states)

    def holds_same_as(self, other: FileKey) -> bool:
        """Whether the key keeps the files other does, each with the same content."""
        return self._states.keys() == other._states.keys() and all(state.content_hash == other._states[name].content_hash for name, state in self._states.items())

    def state_of(self, path: str) -> FileState | None:
        """What the key keeps of the file at path, from the project; none for a file it does not keep."""
        return self._states.get(path)

    def keeps(self, path: Path) -> bool:
        """Whether the key keeps the file at path, whatever it holds now."""
        return self.name_of(path) in self._states

    def keeps_as_is(self, path: Path) -> bool:
        """Whether the key keeps the file at path with the content it holds now."""
        kept = self._states.get(self.name_of(path))
        return kept is not None and long_path(path).is_file() and content_hash(path) == kept.content_hash

    def changed_since_read(self, path: Path) -> bool:
        """Whether the key keeps the file at path and the file no longer holds what it kept, as after a hand edit; a file
        the key does not keep was never read, so it has not changed since."""
        return self._states.get(self.name_of(path)) is not None and not self.keeps_as_is(path)

    def added_since_read(self, path: Path) -> bool:
        """Whether the file at path is on disk and the key does not keep it, as a file created by hand after the graph
        read its folder; one stat, and no hash."""
        return self._states.get(self.name_of(path)) is None and long_path(path).is_file()

    def checked(self, files: Iterable[Path], every: bool) -> FileCheck:
        """files, the candidate files as they are listed now, compared with this key: with every, each one is hashed;
        otherwise only those whose size or time changed, or whose time falls within ``RACY_WINDOW_NS`` of the last
        check. A file whose time changed and content did not is not changed; the key answered keeps its new time."""
        checked_ns = time.time_ns()
        states: dict[str, FileState] = {}
        changed: list[str] = []
        added: list[str] = []
        for path in files:
            name = self.name_of(Path(path))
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

    def checked_among(self, files: Iterable[Path]) -> FileCheck:
        """files, those told written since the last check, compared with this key, each hashed: changed, added or
        removed among them alone, and the key with each kept as it is now. Every other file is kept as it was, since
        nothing told it written (*FolderChanges*)."""
        states = dict(self._states)
        changed: list[str] = []
        added: list[str] = []
        removed: list[str] = []
        for path in files:
            name = self.name_of(Path(path))
            kept = self._states.get(name)
            state = self._state_now(Path(path), None, every=True)
            if state is None:
                if kept is not None:
                    removed.append(name)
                    states.pop(name)
            elif kept is None:
                added.append(name)
                states[name] = state
            else:
                if state.content_hash != kept.content_hash:
                    changed.append(name)
                states[name] = state
        return FileCheck(changed, added, removed, FileKey(self._project, states, self._checked_ns))

    def holds_under(self, folder: str) -> bool:
        """Whether the key keeps a file under folder, a path from the project, as a folder renamed or removed did."""
        under = folder.rstrip("/") + "/"
        return any(name.startswith(under) for name in self._states)

    def changed_among(self, files: Iterable[Path]) -> list[str]:
        """Each of files, by its path from the project, whose content is not what this key keeps, or that the key does
        not keep, hashing only those whose size or time changed: what a graph reading only files must read again. A file
        the key keeps outside files is not looked at, so it stays as kept until a check of every file."""
        found: list[str] = []
        for path in self._files_among(files):
            name = self.name_of(Path(path))
            kept = self._states.get(name)
            state = self._state_now(Path(path), kept, every=False)
            if state is not None and (kept is None or state.content_hash != kept.content_hash):
                found.append(name)
        return sorted(set(found))

    def gone_outside(self, listed: Iterable[Path]) -> list[str]:
        """Each file the key keeps, by its path from the project, that is no longer there, of those not among listed,
        the candidate files as they are listed now, which are there: what a graph reading only some practices' files
        reads again so the nodes it read from them go. Only files outside listed are looked for, one stat each."""
        there = {self.name_of(Path(path)) for path in listed}
        return sorted(name for name in self._states if name not in there and not (self._project / name).exists())

    def read_again(self, files: Iterable[Path]) -> FileKey:
        """This key after the graph read files again outside a check, as a refresh of the files an action wrote reads
        them: each file it keeps that is still there hashed now, before the read, and each that is gone left out. A file
        it never kept stays out, so the next check finds it added and reads it again: reading a file twice is safe,
        while keeping an old hash for a file the graph read since would let a change back to that content go unseen."""
        return self._hashed_now([path for path in files if self.name_of(Path(path)) in self._states])

    def read_with_added(self, files: Iterable[Path]) -> FileKey:
        """This key after a graph reading one practice's files read files again outside a check, each hashed now, before
        the read, those it never kept too: a file added since the last check, once read, is then kept as read, so the
        next read of that practice does not find it added and read it again. Only files the graph read are given, so
        the key never keeps a file no practice read."""
        return self._hashed_now(files)

    def kept_as_by(self, before: FileKey, files: Iterable[Path]) -> FileKey:
        """This key with each of files kept as before keeps it, and left out where before keeps none: a read of them
        the graph has not taken yet, or never will, kept as read before it was (*ReadsAhead*). A file before kept and
        a read then found gone is kept again, so the next check finds it removed and its nodes go."""
        states = dict(self._states)
        for path in [*self._files_among(files), *before._files_among(files)]:
            name = self.name_of(path)
            kept = before.state_of(name)
            if kept is None:
                states.pop(name, None)
            else:
                states[name] = kept
        return FileKey(self._project, states, self._checked_ns)

    def without(self, names: Iterable[str]) -> FileKey:
        """This key keeping none of names, each a path from the project: files whose nodes the graph forgot, so it reads
        them again when a node of theirs is opened (``has_read``)."""
        states = dict(self._states)
        for name in names:
            states.pop(name, None)
        return FileKey(self._project, states, self._checked_ns)

    def _hashed_now(self, files: Iterable[Path]) -> FileKey:
        """This key with each of files hashed now, and each that is gone left out."""
        states = dict(self._states)
        for path in self._files_among(files):
            name = self.name_of(Path(path))
            state = self._state_now(Path(path), None, every=True)
            if state is not None:
                states[name] = state
            else:
                states.pop(name, None)
        return FileKey(self._project, states, self._checked_ns)

    def _files_among(self, files: Iterable[Path]) -> list[Path]:
        """files, each folder among them standing for every file this key keeps under it, as a refresh given a folder
        reads again the files under it: a folder holds no content of its own to hash."""
        found: list[Path] = []
        for path in map(Path, files):
            if not long_path(path).is_dir():
                found.append(path)
                continue
            under = self.name_of(path).rstrip("/") + "/"
            found.extend(self._project / name for name in self._states if name.startswith(under))
        return found

    def _state_now(self, path: Path, kept: FileState | None, every: bool) -> FileState | None:
        """The file at path as it is now, hashed unless kept and its stat say it is unchanged; none when it is gone."""
        try:
            stat = stated(long_path(path)) or long_path(path).stat()
            if kept is not None and not every and kept.is_stated_unchanged(stat, self._checked_ns) and text_waiting(path) is None:
                return kept
            return FileState.from_file(path, stat)
        except FileNotFoundError:
            return None

    def name_of(self, path: Path) -> str:
        """path as the key names it: from the project, with forward slashes; a path outside the project whole."""
        absolute = path.absolute()
        try:
            return absolute.relative_to(self._project).as_posix()
        except ValueError:
            return whole_path(absolute).as_posix()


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
        start = whole_path(folder)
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


def _read_from(root: Path, folders: list[Path]) -> str:
    """Where a practice is read from, as a graph's key names it: its root, and the folders under it the read keeps to."""
    named = whole_path(root).as_posix()
    return f"{named} under {', '.join(whole_path(folder).as_posix() for folder in folders)}" if folders else named


def overlay_names(overlays: list[str]) -> list[str]:
    """The pattern each of overlays is, by name, in order: each overlay is kept as the folder of the pattern a graph
    applied, and the same pattern lies in another folder for every install of CDD (runtime-<commit>), so two graphs
    applied the same overlays when their names agree. What an overlay's rules are made by is kept apart, with each
    practice's rules (``RulesNotRun``), so a changed rule is still run again."""
    return [Path(overlay).name for overlay in overlays]


class GraphKey:
    """What makes a saved graph the graph a full read would make now: the shape it was saved in, each practice by key
    with the folder it was read from, and the overlays applied. A key whose shape, practices, roots or overlays differ
    gives the reasons the whole graph is made again. The code that read the files is not part of it: what it
    read stands after a repin onto other code, and a reader change every saved node must meet raises the saved shape
    instead. What the rules found does not stand: it is kept with the code that found it (*RulesCode*)."""

    def __init__(self, shape: int, practices: dict[str, str], overlays: list[str]) -> None:
        self.shape = shape
        self.practices = dict(practices)
        self.overlays = list(overlays)

    @classmethod
    def now(cls, shape: int, practice_roots: dict[str, Path], overlays: list[str], folders_read: dict[str, list[Path]] | None = None) -> GraphKey:
        """The key of a graph made now in shape, of the practices read from practice_roots, with overlays; a
        practice of folders_read is read only under its folders there, so a graph read under others is another graph."""
        under = folders_read or {}
        roots = {key: _read_from(root, under.get(key, [])) for key, root in practice_roots.items()}
        return cls(shape, roots, overlays)

    @classmethod
    def from_record(cls, record: dict[str, Any]) -> GraphKey:
        practices = {str(key): str(root) for key, root in dict(record["practices"]).items()}
        return cls(int(record["shape"]), practices, [str(overlay) for overlay in record["overlays"]])

    @property
    def record(self) -> dict[str, Any]:
        return {"shape": self.shape, "practices": dict(sorted(self.practices.items())), "overlays": list(self.overlays)}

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
        if overlay_names(saved.overlays) != overlay_names(self.overlays):
            reasons.append(f"the saved graph applied {self._listed(overlay_names(saved.overlays), 'overlay')}, not {self._listed(overlay_names(self.overlays), 'overlay')}")
        return reasons

    def _listed(self, names: list[str], kind: str) -> str:
        return ", ".join(names) if names else f"no {kind}"


class ManifestCheck:
    """What a check of a manifest found: why the whole graph is made again (``rebuilt``), when it is; the files changed,
    added and removed, unless the graph keys differ and no file was checked; and the manifest as the files are now,
    which the graph saves once it has read them."""

    def __init__(self, rebuilt: GraphRebuilt | None, files: FileCheck | None, manifest: GraphManifest | None) -> None:
        self.rebuilt = rebuilt
        self.files = files
        self.manifest = manifest

    @property
    def needs_rebuild(self) -> bool:
        return self.rebuilt is not None


class GraphManifest:
    """What one project's saved graph was made from (the graph, file and git keys), and whether every candidate file has
    been hashed since it was opened: a manifest read from its record has not, so its first check hashes them all."""

    def __init__(self, project: Path, graph_key: GraphKey, file_key: FileKey, git_key: GitKey, hashed_since_open: bool) -> None:
        self.project = whole_path(project)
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

    def read_with_added(self, files: Iterable[Path]) -> GraphManifest:
        """This manifest after a graph reading one practice's files read files again, those added since too
        (``FileKey.read_with_added``)."""
        return GraphManifest(self.project, self.graph_key, self.file_key.read_with_added(files), self.git_key, self._hashed_since_open)

    def kept_as_by(self, before: GraphManifest, files: Iterable[Path]) -> GraphManifest:
        """This manifest with each of files kept as before keeps it (``FileKey.kept_as_by``)."""
        return GraphManifest(self.project, self.graph_key, self.file_key.kept_as_by(before.file_key, files), self.git_key, self._hashed_since_open)

    def without(self, names: Iterable[str]) -> GraphManifest:
        """This manifest keeping none of names (``FileKey.without``)."""
        return GraphManifest(self.project, self.graph_key, self.file_key.without(names), self.git_key, self._hashed_since_open)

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
        return ManifestCheck(self._rebuilt_for(found), found, manifest)

    def checked_among(self, files: Iterable[Path]) -> ManifestCheck:
        """Compare this manifest with files alone, those told written since the last check (``FileKey.checked_among``):
        the files among them changed, added and removed, and the manifest keeping them as they are now."""
        found = self.file_key.checked_among(files)
        return ManifestCheck(None, found, GraphManifest(self.project, self.graph_key, found.key, self.git_key, self._hashed_since_open))

    def _rebuilt_for(self, found: FileCheck) -> GraphRebuilt | None:
        """A whole rebuild when more than a quarter of the files the graph reads now changed, were added or were
        removed: a whole read is then as cheap as reading them again, and simpler."""
        changed = len(found.files_to_read)
        files = len(found.key.paths)
        if changed > files * REBUILD_SHARE_OF_CHANGED_FILES:
            return GraphRebuilt.from_changes(changed, files)
        return None

