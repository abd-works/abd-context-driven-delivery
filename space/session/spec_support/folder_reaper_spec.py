"""The reaper of a spec process removes, once the process's pipe closes, the folders it was told of that spec_support
makes, read-only files and all, and leaves a folder of any other name (card 495ea92c53cf)."""

import io
import os
import shutil
import stat
import tempfile
from pathlib import Path

from expects import be_false, be_true, expect
from mamba import after, before, description, it

from space.session.spec_support.folder_reaper import FolderReaper

with description("a reaper whose spec process has ended") as self:
    with before.each:
        self.project = Path(tempfile.mkdtemp(prefix="cdd-p-"))
        held = self.project / ".git" / "objects" / "held"
        held.parent.mkdir(parents=True)
        held.write_text("held", encoding="utf-8")
        os.chmod(held, stat.S_IREAD)
        self.other = Path(tempfile.mkdtemp(prefix="other-"))
        FolderReaper(io.StringIO(f"{self.project}\n{self.other}\n")).run()

    with after.each:
        shutil.rmtree(self.other, ignore_errors=True)

    with it("should remove a project's folder it was told of, its read-only files too"):
        expect(self.project.exists()).to(be_false)

    with it("should leave a folder whose name is not one spec_support makes"):
        expect(self.other.exists()).to(be_true)


with description("a reaper whose spec process left a folder holding files past Windows' path limit"):
    with before.each:
        self.project = Path(tempfile.mkdtemp(prefix="cdd-p-"))
        deep = os.path.join(_extended(self.project), *["a-folder-deep-in-the-story-tests-of-a-project"] * 6)
        os.makedirs(deep)
        with open(os.path.join(deep, "scenarios.md"), "w", encoding="utf-8") as file:
            file.write("held")
        FolderReaper(io.StringIO(f"{self.project}\n")).run()

    with it("should remove the folder and all it holds"):
        expect(self.project.exists()).to(be_false)


def _extended(folder: Path) -> str:
    """folder as a path Windows reads past its 260 character limit."""
    return f"\\\\?\\{folder.resolve()}" if os.name == "nt" else str(folder)
