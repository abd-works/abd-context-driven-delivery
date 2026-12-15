"""Numbered versions of a design canvas: ``version-1``, ``version-2``, … beside each other under one folder, the
``design-canvas`` folder in the UX practice's root.

People edit a published canvas directly, so a regeneration never writes over one: it starts the next version, a
copy of the latest that the generator then renders into, and that version is published as a new canvas.
``versions.json`` remembers each version's published link, in the order they were published (*PublishedLinks*). A
version is recorded as published only after a walk of its screens (*WalkedScreens*, the UX practice's story canvas
walk) finds every value its scenarios' steps name on the screen that shows the step, and a change on the screen after each
action, or the person accepts by name each value left out and each action that leaves its screen as it was; the
accepted ones are kept beside the link, so the gap stays in view. A
version kept as a release is renamed to the release's name (``CanvasVersion.release``); numbering then starts again at
``version-1``, copied from that release.

A project that wants one canvas regenerated in place, until it wants versions again, sets ``"keep_one": true`` in
``versions.json``: the render then writes into the latest version even once it is published, and publishing records the
same link again. The walk before publishing still runs.
"""

from __future__ import annotations

import hashlib
import re
import shutil
import time
from pathlib import Path
from typing import List, Optional, Protocol, Sequence

from harness.installation.json_file import JsonFile
from harness.installation.published_links import ArtifactAddress, PublishedLinks

# The folder a canvas is kept in, under the UX practice's root, where the UX practice writes its other outputs.
DESIGN_CANVAS_FOLDER = "design-canvas"
_VERSION = re.compile(r"^version-(\d+)$")
# What a published version keeps beside its link: the values its screens leave out that the person accepted.
_ACCEPTED_MISSES = "accepted_misses"
# What is kept beside a version's link: each file of its project folder as it was published, by its content's hash.
_PUBLISHED_FILES = "published_files"
# The walk recorded beside a version's folder: what it found missing, and the hash of each file of the project it walked.
_WALK_RECORD = "walk.json"
_MISSES = "misses"
_WALKED_FILES = "walked_files"
# What a render recorded beside a version's folder of the files it drew from: when it rendered, and each file's
# content, by its hash, with the time the file was last changed, as the render drew it.
_SOURCES_RECORD = "sources.json"
_RENDERED_AT = "rendered_at"
_SOURCES = "sources"
# The setting in versions.json that keeps one canvas every render updates in place, instead of a new version each time.
KEEP_ONE = "keep_one"
# The name of the canvas of the whole repository, the UX practice's mockup; a canvas scoped to an increment, a feature,
# an epic or a module puts the scope's name in front, as other formats name their scoped files (``{scope}-ux-mockup``).
CANVAS_NAME = "ux-mockup"
# The folder of a version that holds the canvas's files exactly as it is published, and the canvas's own map in it.
PROJECT_FOLDER = "project"
CANVAS_FILE = "canvas.json"


def _source_stamp(file: Path) -> dict:
    """file's content, by its hash, and the time it was last changed, in UTC; empty for a file that is not there."""
    if not file.is_file():
        return {}
    return {"sha256": hashlib.sha256(file.read_bytes()).hexdigest(), "modified": _utc(file.stat().st_mtime)}


def _utc(seconds: float) -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(seconds))


def ported_project(map_file: Path, top: Path) -> Optional[Path]:
    """The project folder of the canvas version a UX map's screens are ported to: the folder of map_file when it is the
    canvas's own ``canvas.json``, else the project of the latest version of the design canvas kept in map_file's folder
    or a folder above it, up to top, the folder the graph reads from; none when there is none."""
    if map_file.name == CANVAS_FILE:
        return map_file.parent
    folder = map_file.parent
    while True:
        latest = CanvasVersions.in_practice_root(folder).latest
        if latest is not None:
            return latest.folder / PROJECT_FOLDER
        if folder == top or folder.parent == folder or top not in folder.parents:
            return None
        folder = folder.parent


def canvas_name(scope: str = "") -> str:
    """The canvas's name: ``ux-mockup`` for the whole repository, ``{scope}-ux-mockup`` for one scoped to scope."""
    return f"{scope}-{CANVAS_NAME}" if scope else CANVAS_NAME


class PublishedVersion(Exception):
    """A generator tried to write into a version that is already published, where people may have edited it."""


class WalkedScreens(Protocol):
    """A walk of a version's screens, each rendered at its scenarios' steps: what it found missing. Each miss names a
    value a step names and its screen leaves out, as ``Story › Scenario › value``."""

    @property
    def misses(self) -> Sequence[str]: ...


class UnshownStepValues(Exception):
    """A version was about to be recorded as published while its screens leave out values their scenarios' steps name,
    and the person has not accepted those gaps by name."""

    def __init__(self, version: str, misses: Sequence[str]) -> None:
        listed = "\n".join(f"  - {miss}" for miss in misses)
        super().__init__(
            f"{version} is not recorded as published: its screens leave out {len(misses)} value(s) their steps name, or stay "
            f"as they were after an action. Make each screen show them and each action change its screen, or pass the ones "
            f"the prototype cannot show as accepted_misses:\n{listed}")
        self.version = version
        self.misses = list(misses)


class StaleWalk(Exception):
    """A version was about to be recorded as published while the walk recorded for it was of other files: its
    project folder changed after the walk, so the walk cannot vouch for what would be published."""

    def __init__(self, version: str) -> None:
        super().__init__(
            f"{version} is not recorded as published: its files changed after the walk of its screens was recorded, so "
            f"that walk is of other files. Render the version again, which walks it, then publish.")
        self.version = version


class StaleSources(Exception):
    """A version was about to be recorded as published while a file it was rendered from had changed since: it shows
    what those files said before, so a person reviewing it reviews work that is no longer there."""

    def __init__(self, version: str, rendered_at: str, stale: Sequence[str]) -> None:
        super().__init__(
            f"{version} is not recorded as published: it was rendered at {rendered_at} from files that changed after, so it "
            f"shows what they said before: {', '.join(stale)}. Render the canvas again, then publish.")
        self.version = version
        self.stale = list(stale)


class CanvasVersion:
    """One version of a canvas: its folder, which holds ``project/`` exactly as the canvas publishes it, its number
    (none for a version kept as a release), the link it was published at, and the canvas's name, which its title
    starts with."""

    def __init__(self, folder: Path, published: PublishedLinks, name: str, kept_one: bool = False) -> None:
        self.folder = folder
        self._published = published
        self._name = name
        self._kept_one = kept_one

    @property
    def number(self) -> Optional[int]:
        """The version's number; none for a version kept as a release under its release's name."""
        found = _VERSION.match(self.folder.name)
        return int(found.group(1)) if found else None

    @property
    def link(self) -> Optional[str]:
        """The link the version was published at; none while it is unpublished."""
        return self._published.of(self.folder.name)

    @property
    def title(self) -> str:
        """The title the version is published under: the canvas's name, then the version's folder, as a versioned file
        is named (``ux-mockup.version-7``), so a person can tell canvases apart and match each to its folder. A project
        that keeps one canvas, updated in place, has no versions to tell apart, so its canvas is titled with the name
        alone (``ux-mockup``)."""
        return self._name if self._kept_one else f"{self._name}.{self.folder.name}"

    @property
    def accepted_misses(self) -> List[str]:
        """The values its screens leave out that the person accepted when it was published."""
        return list(self._published.beside(self.folder.name).get(_ACCEPTED_MISSES, []))

    def record_walk(self, walk: WalkedScreens) -> None:
        """Keep beside the version (``walk.json``) what walk, a walk of its screens, found missing, with the hash of each
        file it walked, so publishing reads the version's own walk and not only the one it is handed."""
        JsonFile(self.folder / _WALK_RECORD).write({_MISSES: list(walk.misses), _WALKED_FILES: self.file_hashes()})

    def record_sources(self, files: Sequence[Path]) -> None:
        """Keep beside the version (``sources.json``) when it was rendered and each file it was drawn from, such as the
        UX map and each scenarios file, by its content's hash and the time it was last changed, so the version can say
        when one of them changed after (``stale_sources``)."""
        sources = {Path(file).resolve().as_posix(): _source_stamp(Path(file)) for file in files}
        JsonFile(self.folder / _SOURCES_RECORD).write({_RENDERED_AT: _utc(time.time()), _SOURCES: sources})

    @property
    def rendered_at(self) -> Optional[str]:
        """When the version was last rendered, in UTC; none when no render recorded its sources."""
        record = JsonFile(self.folder / _SOURCES_RECORD)
        return str(record.read().get(_RENDERED_AT)) if record.exists() else None

    def stale_sources(self) -> List[str]:
        """Each file the version was rendered from whose content changed since, or that is gone, by its whole path;
        none when every one is as the render drew it, or no render recorded them."""
        record = JsonFile(self.folder / _SOURCES_RECORD)
        if not record.exists():
            return []
        recorded = record.read().get(_SOURCES, {})
        return [path for path, stamp in recorded.items() if _source_stamp(Path(path)).get("sha256") != stamp.get("sha256")]

    def publish_at(self, url: str, walk: WalkedScreens, accepted_misses: Sequence[str] = ()) -> None:
        """Keep url as the link the version was published at, once walk, and the walk recorded for the version
        (``record_walk``), find every value the steps name on its screens. A value left out is refused
        (*UnshownStepValues*) unless accepted_misses names it, because a screen that ignores its scenario shows the
        reader a story the scenario does not tell; the accepted ones are kept beside the link. A recorded walk of
        files that have changed since is refused too (*StaleWalk*): it cannot vouch for the files published; and so is
        a version a file it was rendered from changed after (*StaleSources*), since it shows work no longer there."""
        stale = self.stale_sources()
        if stale:
            raise StaleSources(self.folder.name, self.rendered_at or "", stale)
        misses = list(dict.fromkeys([*self._recorded_misses(), *walk.misses]))
        accepted = set(accepted_misses)
        unaccepted = [miss for miss in misses if miss not in accepted]
        if unaccepted:
            raise UnshownStepValues(self.folder.name, unaccepted)
        kept = [miss for miss in misses if miss in accepted]
        self._published.record(self.folder.name, url, {**({_ACCEPTED_MISSES: kept} if kept else {}), _PUBLISHED_FILES: self.file_hashes()})

    def _recorded_misses(self) -> List[str]:
        """What the walk recorded for the version found missing; none when no walk was recorded. Stops with
        *StaleWalk* when the version's files changed after that walk."""
        record = JsonFile(self.folder / _WALK_RECORD)
        if not record.exists():
            return []
        walked = record.read()
        if walked.get(_WALKED_FILES) != self.file_hashes():
            raise StaleWalk(self.folder.name)
        return [str(miss) for miss in walked.get(_MISSES, [])]

    def file_hashes(self) -> dict[str, str]:
        """Each file of the version's project folder, by its path there, with its content's hash."""
        project = self.folder / PROJECT_FOLDER
        files = sorted(path for path in project.rglob("*") if path.is_file()) if project.is_dir() else []
        return {path.relative_to(project).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest() for path in files}

    def changed_files(self) -> List[str]:
        """The files of the project folder that differ from the version's last publish, by their path there: each new
        or changed one, then each one removed since; every file while the version was never published with them
        recorded."""
        published = self._published.beside(self.folder.name).get(_PUBLISHED_FILES)
        now = self.file_hashes()
        if not isinstance(published, dict):
            return list(now)
        return [path for path, digest in now.items() if published.get(path) != digest] + sorted(path for path in published if path not in now)

    def release(self, name: str) -> CanvasVersion:
        """Keep this published version as the release name: its folder and its link take the release's name."""
        target = self.folder.parent / name
        self.folder.rename(target)
        self._published.rename(self.folder.name, name)
        return CanvasVersion(target, self._published, self._name, self._kept_one)


class CanvasVersions:
    """The versions of the canvas kept under root (for example ``<ux root>/design-canvas``), named for scope: the whole
    repository when scope is empty (``ux-mockup``), else the increment, feature, epic or module it names
    (``{scope}-ux-mockup``)."""

    def __init__(self, root: str | Path, scope: str = "") -> None:
        self.root = Path(root)
        self.name = canvas_name(scope)
        self._record = JsonFile(self.root / "versions.json")
        self.published = PublishedLinks(self._record)

    @property
    def keeps_one(self) -> bool:
        """Whether the project keeps one canvas that every render updates in place, set by ``"keep_one": true`` in
        ``versions.json``; off unless set, so a published version is never written over by accident."""
        return self._record.read().get(KEEP_ONE) is True

    @classmethod
    def in_practice_root(cls, practice_root: str | Path, scope: str = "") -> CanvasVersions:
        """The canvas the UX practice keeps in its root, the folder the repository's ``.context/config.json`` names for it,
        beside its other outputs, named for scope."""
        return cls(Path(practice_root) / DESIGN_CANVAS_FOLDER, scope)

    @property
    def _numbers(self) -> List[int]:
        if not self.root.is_dir():
            return []
        found = (_VERSION.match(path.name) for path in self.root.iterdir() if path.is_dir())
        return sorted(int(match.group(1)) for match in found if match)

    def _numbered(self, number: int) -> CanvasVersion:
        return self.version_named(f"version-{number}")

    def version_named(self, folder: str) -> CanvasVersion:
        """The version kept in the folder called folder under the root, such as ``version-7`` or a release's name."""
        return CanvasVersion(self.root / folder, self.published, self.name, self.keeps_one)

    @property
    def latest(self) -> Optional[CanvasVersion]:
        """The newest numbered version; none when there is none yet."""
        numbers = self._numbers
        return self._numbered(numbers[-1]) if numbers else None

    def published_at(self, link: str) -> Optional[CanvasVersion]:
        """The version published at link, a numbered version or a release; none when no version was published there.
        link may be any form of the address the version was published at (*ArtifactAddress*)."""
        address = ArtifactAddress(link)
        name = next((name for name, published in self.published.all().items() if address.names_same_artifact(published)), None)
        return CanvasVersion(self.root / name, self.published, self.name, self.keeps_one) if name is not None else None

    def start_next(self) -> CanvasVersion:
        """Begin the next version as a copy of the latest (screens, images, fixtures), else of the newest release,
        leaving that one untouched."""
        latest = self.latest
        target = self._numbered((latest.number if latest is not None else 0) + 1)
        base = latest.folder if latest is not None else self._latest_release()
        if base is not None:
            shutil.copytree(base, target.folder)
        else:
            target.folder.mkdir(parents=True)
        return target

    def _latest_release(self) -> Optional[Path]:
        """The folder of the newest release (a published version renamed to its release's name), or None."""
        released = [self.root / name for name in self.published.all() if not _VERSION.match(name) and (self.root / name).is_dir()]
        return released[-1] if released else None

    def working(self) -> CanvasVersion:
        """The version a generator writes into: the latest while it is unpublished (no one has edited it yet), else a
        new one started from it. A canvas that keeps one version (*keeps_one*) answers the latest even once it is
        published, so the render updates that canvas in place and it is published again at the same link."""
        latest = self.latest
        if latest is not None and (latest.link is None or self.keeps_one):
            return latest
        return self.start_next()

    def unpublished(self) -> CanvasVersion:
        """The latest version, for a generator that only adds to the version being prepared; a published version is
        people's canvas, so this refuses it, unless the canvas keeps one version (*keeps_one*) that every render
        updates in place."""
        latest = self.latest
        if latest is None or (latest.link is not None and not self.keeps_one):
            raise PublishedVersion(f"{latest.folder.name if latest else 'no version'} is published; start the next version before generating into it")
        return latest
