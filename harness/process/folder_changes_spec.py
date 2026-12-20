"""The files changed under a folder since they were last taken, as Windows tells them, taken by the caller at once."""

import os
import shutil
import sys
from pathlib import Path

from expects import be_none, contain, equal, expect
from mamba import after, before, context, description, it

from harness.process import folder_changes
from harness.process.folder_changes import FolderChanges
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_IS_WINDOWS = sys.platform == "win32"


def _watched() -> tuple[Path, FolderChanges]:
    folder = Path(SPEC_FOLDERS.made()).resolve()
    (folder / "src").mkdir()
    (folder / "src" / "kept.py").write_text("x = 1\n", encoding="utf-8")
    return folder, FolderChanges.of(folder)


with description(FolderChanges):

    if _IS_WINDOWS:

        with before.each:
            self.folder, self.changes = _watched()

        with after.each:
            self.changes.close()
            shutil.rmtree(self.folder, ignore_errors=True)

        with context("with nothing changed since it began"):

            with it("should answer no path"):
                expect(self.changes.taken()).to(equal([]))

        with context("with a file written"):

            with before.each:
                (self.folder / "src" / "kept.py").write_text("x = 2\n", encoding="utf-8")

            with it("should answer its path from the folder at once, with forward slashes"):
                expect(self.changes.taken()).to(contain("src/kept.py"))

            with it("should answer no path at the next take"):
                self.changes.taken()
                expect(self.changes.taken()).to(equal([]))

        with context("with a file renamed into a new folder"):

            with before.each:
                (self.folder / "moved").mkdir()
                os.replace(self.folder / "src" / "kept.py", self.folder / "moved" / "kept.py")

            with it("should answer both of its names and the new folder"):
                expect(self.changes.taken()).to(contain("src/kept.py", "moved/kept.py", "moved"))

        with context("with a file removed"):

            with before.each:
                (self.folder / "src" / "kept.py").unlink()

            with it("should answer its path"):
                expect(self.changes.taken()).to(contain("src/kept.py"))

        with context("with more changes than Windows keeps for it"):

            with before.each:
                # Kept in 256 bytes rather than 64 KB, so twenty files fill them.
                self.changes.close()
                kept, folder_changes._KEPT_BYTES = folder_changes._KEPT_BYTES, 256
                try:
                    self.changes = FolderChanges.of(self.folder)
                finally:
                    folder_changes._KEPT_BYTES = kept
                for number in range(20):
                    (self.folder / "src" / f"a_file_with_a_long_enough_name_{number}.py").write_text("x\n", encoding="utf-8")

            with it("should answer none, since what changed cannot be said"):
                expect(self.changes.taken()).to(be_none)

            with it("should answer the paths changed after that"):
                self.changes.taken()
                (self.folder / "src" / "kept.py").write_text("x = 3\n", encoding="utf-8")
                expect(self.changes.taken()).to(contain("src/kept.py"))

        with context("closed"):

            with it("should answer none"):
                self.changes.close()
                expect(self.changes.taken()).to(be_none)

    with context("where Windows cannot watch"):

        with it("should make none"):
            kernel = folder_changes._KERNEL
            folder_changes._KERNEL = None
            try:
                expect(FolderChanges.of(Path("."))).to(be_none)
            finally:
                folder_changes._KERNEL = kernel
