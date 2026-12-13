"""FileManager.find on a real git checkout: the twin of ``file_manager_spec.py``'s examples that find files through a
fake listing of the working copy. Here git lists the working copy, so a search on a session whose workpath is the whole
repository reads git's one listing and never walks the folders .gitignore leaves out (#131). Heavy: each example starts
git on a throwaway repository of its own."""

import shutil
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from space.session.files.file_manager import FileManager
from space.session.files.working_copy_files import WorkingCopyFiles
from space.session.spec_support.spec_folders import SPEC_FOLDERS

ORDER = "class Order:\n    pass\n"
# Seed: a generated folder .gitignore leaves out, holding many files of the kind a fidelity's pattern names.
GENERATED_FOLDERS = 40
GENERATED_FILES_EACH = 50


def _git(folder: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=True).stdout.strip()


with description("a file manager on a git checkout") as self:

    with before.each:
        self.repo = Path(SPEC_FOLDERS.made(prefix="file-manager-")).resolve()
        _git(self.repo, "init", "-b", "main")
        _git(self.repo, "config", "user.email", "board@example.com")
        _git(self.repo, "config", "user.name", "Board")
        (self.repo / "src").mkdir()
        (self.repo / "src" / "order.py").write_text(ORDER, encoding="utf-8")
        (self.repo / "src" / "gone.py").write_text(ORDER, encoding="utf-8")
        (self.repo / ".gitignore").write_text("generated/\n", encoding="utf-8")
        _git(self.repo, "add", "-A")
        _git(self.repo, "commit", "-m", "start")
        (self.repo / "src" / "gone.py").unlink()
        (self.repo / "src" / "new.py").write_text(ORDER, encoding="utf-8")
        for folder in range(GENERATED_FOLDERS):
            generated = self.repo / "generated" / f"part{folder}"
            generated.mkdir(parents=True)
            for index in range(GENERATED_FILES_EACH):
                (generated / f"made{index}.py").write_text(ORDER, encoding="utf-8")
        self.listing = WorkingCopyFiles()
        self.files = FileManager(self.repo, (self.repo,), listing=self.listing)

    with after.each:
        shutil.rmtree(self.repo, ignore_errors=True)

    with context("whose workpath is the whole repository"):

        with it("should find the files git tracks or would track, and none of the folder .gitignore leaves out"):
            expect(self.files.find("**/*.py")).to(equal([self.repo / "src" / "new.py", self.repo / "src" / "order.py"]))

        with it("should leave out a tracked file deleted from the disk"):
            expect(self.files.find("src/*.py")).to(equal([self.repo / "src" / "new.py", self.repo / "src" / "order.py"]))

        with it("should find a file it just wrote, without waiting for the listing to grow old"):
            self.files.find("**/*.py")
            self.files.write("src/written.py", ORDER)
            expect(self.files.find("src/*.py")).to(contain(self.repo / "src" / "written.py"))

        with it("should find a file another writer made once it is told files changed"):
            self.files.find("**/*.py")
            (self.repo / "src" / "elsewhere.py").write_text(ORDER, encoding="utf-8")
            self.files.search_again()
            expect(self.files.find("src/*.py")).to(contain(self.repo / "src" / "elsewhere.py"))
