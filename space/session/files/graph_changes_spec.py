"""Specs for the files a page shows whole, looked at while it waits for its session's graph's edits (FilesShownWhole)."""

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import before, context, description, it

from space.session.files.file_manager import FileText
from space.session.files.graph_changes import FilesShownWhole

NOTES = "work/notes.md"


class FilesOnDisk:
    """A session's files as FilesShownWhole reads them: each file's text by its version, and its modification time and
    size, counting each read of a file whole."""

    def __init__(self) -> None:
        self.versions = {NOTES: "v1"}
        self.stamps: dict[str, tuple[int, int]] = {NOTES: (1_000, 20)}
        self.reads: list[str] = []
        # The files the session's graph holds as they are on disk, its own tools having written them or its read taken
        # them in; and whether an edit of the graph is under way.
        self.held: set[str] = set()
        self.is_editing = False

    def held_as_is(self, path: str) -> bool:
        return path in self.held

    def editing(self) -> bool:
        return self.is_editing

    def read(self, path: str) -> FileText:
        self.reads.append(path)
        if path not in self.versions:
            return FileText(path, "", "", exists=False)
        return FileText(path, "text", self.versions[path])

    def modified(self, path: str) -> tuple[int, int] | None:
        return self.stamps.get(path)

    def written(self, version: str, stamp: tuple[int, int]) -> None:
        self.versions[NOTES] = version
        self.stamps[NOTES] = stamp


# Card b4ff53a63098, second judge, finding 3: the server read and hashed each file shown whole once a second for as long
# as the page waited, 25 seconds a call, a whole file each time though nothing had written it.
with description(FilesShownWhole):
    with before.each:
        self.disk = FilesOnDisk()
        self.shown = FilesShownWhole({NOTES: "v1"}, self.disk.read, self.disk.modified, self.disk.held_as_is, self.disk.editing)

    with context("looked at while nothing writes its files"):
        with it("should read each file whole only at the first look"):
            for _ in range(5):
                self.shown.changed()
            expect(self.disk.reads).to(equal([NOTES]))

        with it("should name no file"):
            expect([self.shown.changed(), self.shown.changed()]).to(equal([[], []]))

    with context("with a file whose modification time moved"):
        with it("should read it again and name it once it holds another version"):
            self.shown.changed()
            self.disk.written("v2", (2_000, 20))
            expect(self.shown.changed()).to(equal([NOTES]))

        with it("should name nothing when it holds the version the page read, as a save that changed nothing"):
            self.shown.changed()
            self.disk.written("v1", (2_000, 20))
            expect([self.shown.changed(), self.disk.reads]).to(equal([[], [NOTES, NOTES]]))

    with context("with a file whose size moved, its modification time the same"):
        with it("should read it again and name it"):
            self.shown.changed()
            self.disk.written("v2", (1_000, 21))
            expect(self.shown.changed()).to(equal([NOTES]))

    with context("with a file gone since the page read it"):
        with it("should name it"):
            self.shown.changed()
            del self.disk.versions[NOTES]
            del self.disk.stamps[NOTES]
            expect(self.shown.changed()).to(equal([NOTES]))

    # Card d0f0765cf550: the Story UI draws a node edit without reading its story map's file again, so the version it
    # read goes stale with the first edit; a file the graph's own tools wrote is told by the change log, and only a hand
    # edit the graph has not read is told here, else every edit had the Story UI read its whole map (4.5 to 5.4 s).
    with context("with a file the graph's tools wrote since the page read it"):
        with before.each:
            self.shown.changed()
            self.disk.written("v2", (2_000, 25))
            self.disk.held.add(NOTES)

        with it("should name no file"):
            expect(self.shown.changed()).to(equal([]))

        with it("should read it whole only once while its time and size stay"):
            for _ in range(5):
                self.shown.changed()
            expect(self.disk.reads).to(equal([NOTES, NOTES]))

        with it("should name it once a hand changed it after the write"):
            self.shown.changed()
            self.disk.held.clear()
            self.disk.written("v3", (3_000, 25))
            expect(self.shown.changed()).to(equal([NOTES]))

    with context("while an edit of the graph is under way"):
        with before.each:
            self.shown.changed()
            self.disk.written("v2", (2_000, 25))
            self.disk.is_editing = True

        with it("should name no file, as the edit's write may stand on disk before the graph holds it"):
            expect(self.shown.changed()).to(equal([]))

        with it("should name a file a hand changed once the edit ended"):
            self.shown.changed()
            self.disk.is_editing = False
            expect(self.shown.changed()).to(equal([NOTES]))
