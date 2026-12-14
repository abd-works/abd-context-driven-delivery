"""Which of the files a validation report names are gone, looked for by their folders: a folder is looked into again
only once its modification time changed, as a deletion in it changes it, so a board read that finds nothing changed
asks the disk once for each folder, never once for each file (#206, #222)."""

import os
import shutil
import sys
import time
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from space.kanban.folder_stamps import FolderStamps  # noqa: E402
from space.session.settled_stamps import RACY_NANOSECONDS  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

ROOT = Path("C:/project")
# A folder's modification time, in nanoseconds, long before the examples' clock reads.
SETTLED = 1_000_000_000_000
# What the examples' clock reads: well past the racy window after SETTLED.
NOW = SETTLED + 10 * RACY_NANOSECONDS
NAMED = ["src/a.py", "src/b.py", "src/c.py", "docs/map.md"]


class CountingDisk:
    """A disk of folders and the files in each, counting each question asked of it."""

    def __init__(self, files: list[str], stamp: int = SETTLED) -> None:
        self.files = {ROOT / each for each in files}
        self.stamps = {(ROOT / each).parent: stamp for each in files}
        self.stamps_asked = 0
        self.files_asked = 0

    def stamp(self, folder: Path) -> int | None:
        self.stamps_asked += 1
        return self.stamps.get(folder)

    def has(self, path: Path) -> bool:
        self.files_asked += 1
        return path in self.files

    def delete(self, file: str, stamp: int) -> None:
        self.files.discard(ROOT / file)
        self.stamps[(ROOT / file).parent] = stamp

    def remove_folder(self, folder: str) -> None:
        self.files = {each for each in self.files if each.parent != ROOT / folder}
        del self.stamps[ROOT / folder]

    def asked_nothing_yet(self) -> None:
        self.stamps_asked = self.files_asked = 0


with description("the folder stamps of the files a report names"):
    with context("asked which named files are gone, with every one there"):
        with before.each:
            self.disk = CountingDisk(NAMED)
            self.stamps = FolderStamps(self.disk, clock=lambda: NOW)
            self.gone = self.stamps.gone(ROOT, NAMED)

        with it("should answer none gone"):
            expect(self.gone).to(equal([]))

        with it("should look for each file the first time"):
            expect(self.disk.files_asked).to(equal(4))

        with context("asked again with no folder changed"):
            with before.each:
                self.disk.asked_nothing_yet()
                self.gone = self.stamps.gone(ROOT, NAMED)

            with it("should still answer none gone"):
                expect(self.gone).to(equal([]))

            with it("should ask the disk once for each folder"):
                expect(self.disk.stamps_asked).to(equal(2))

            with it("should look for no file"):
                expect(self.disk.files_asked).to(equal(0))

        with context("asked again after a file was deleted"):
            with before.each:
                self.disk.delete("src/b.py", SETTLED + 1)
                self.disk.asked_nothing_yet()
                self.gone = self.stamps.gone(ROOT, NAMED)

            with it("should answer the deleted file gone"):
                expect(self.gone).to(equal(["src/b.py"]))

            with it("should look again only for the files of the folder that changed"):
                expect(self.disk.files_asked).to(equal(3))

        with context("asked again after a whole folder was removed"):
            with before.each:
                self.disk.remove_folder("src")
                self.gone = self.stamps.gone(ROOT, NAMED)

            with it("should answer each of its files gone"):
                expect(self.gone).to(equal(["src/a.py", "src/b.py", "src/c.py"]))

        with context("asked about a file it never looked for, in a folder it knows"):
            with before.each:
                self.disk.files.add(ROOT / "src" / "d.py")
                self.disk.asked_nothing_yet()
                self.gone = self.stamps.gone(ROOT, [*NAMED, "src/d.py", "src/e.py"])

            with it("should answer the one not there gone"):
                expect(self.gone).to(equal(["src/e.py"]))

            with it("should look only for the two it never looked for"):
                expect(self.disk.files_asked).to(equal(2))

    # A deletion in the same tick of the file system's clock as the folder's last change leaves its stamp as it was, so
    # what was seen of a folder changed that recently is not kept: its files are looked for again on the next ask, as
    # git does with an index entry stamped in the second it was written.
    with context("asked about a folder changed within the racy window"):
        with before.each:
            self.disk = CountingDisk(NAMED, stamp=NOW - RACY_NANOSECONDS // 2)
            self.stamps = FolderStamps(self.disk, clock=lambda: NOW)
            self.stamps.gone(ROOT, NAMED)
            self.disk.files.discard(ROOT / "src" / "a.py")
            self.disk.asked_nothing_yet()
            self.gone = self.stamps.gone(ROOT, NAMED)

        with it("should see a file deleted without the folder's stamp moving"):
            expect(self.gone).to(equal(["src/a.py"]))

        with it("should look for each file again"):
            expect(self.disk.files_asked).to(equal(4))

    with context("on the real disk"):
        with before.each:
            self.folder = Path(SPEC_FOLDERS.made(prefix="folder-stamps-"))
            (self.folder / "src").mkdir()
            for name in ("a.py", "b.py"):
                (self.folder / "src" / name).write_text("x\n", encoding="utf-8")
            self.stamps = FolderStamps()
            self.stamps.gone(self.folder, ["src/a.py", "src/b.py"])
            (self.folder / "src" / "a.py").unlink()

        with after.each:
            shutil.rmtree(self.folder, ignore_errors=True)

        with it("should see a file deleted at once"):
            expect(self.stamps.gone(self.folder, ["src/a.py", "src/b.py"])).to(equal(["src/a.py"]))

    # A folder untouched for longer than the racy window is trusted: its stamp moves with the next change in it, so the
    # next ask looks into it again only because that stamp moved.
    with context("on the real disk, in a folder settled for longer than the racy window"):
        with before.each:
            self.folder = Path(SPEC_FOLDERS.made(prefix="folder-stamps-"))
            self.src = self.folder / "src"
            self.src.mkdir()
            for name in ("a.py", "b.py"):
                (self.src / name).write_text("x\n", encoding="utf-8")
            self._settle()
            self.stamps = FolderStamps()
            self.stamps.gone(self.folder, ["src/a.py", "src/b.py", "src/c.py"])

        with after.each:
            shutil.rmtree(self.folder, ignore_errors=True)

        def _settle(self):
            long_ago = time.time_ns() - 10 * RACY_NANOSECONDS
            os.utime(self.src, ns=(long_ago, long_ago))

        with it("should see a file deleted from the trusted folder"):
            (self.src / "a.py").unlink()
            expect(self.stamps.gone(self.folder, ["src/a.py", "src/b.py", "src/c.py"])).to(equal(["src/a.py", "src/c.py"]))

        with it("should see a file added to the trusted folder"):
            (self.src / "c.py").write_text("x\n", encoding="utf-8")
            expect(self.stamps.gone(self.folder, ["src/a.py", "src/b.py", "src/c.py"])).to(equal([]))

    with context("asked about more folders than it keeps"):
        with before.each:
            self.disk = CountingDisk(NAMED)
            self.stamps = FolderStamps(self.disk, clock=lambda: NOW)
            self.stamps._KEPT_FOLDERS = 1
            self.stamps.gone(ROOT, ["src/a.py"])
            self.stamps.gone(ROOT, ["docs/map.md"])
            self.disk.asked_nothing_yet()
            self.stamps.gone(ROOT, ["src/a.py"])

        with it("should let go of what it saw before, so look for the file again"):
            expect(self.disk.files_asked).to(equal(1))
