"""Removing a session's folder against what only the real file system answers: SessionFolder.remove (session_folder.py)
on a folder that is a link, a link left dangling where the folder is set aside, and a nested git repository whose
object files git writes read-only."""

import os
import shutil
import subprocess
from pathlib import Path

from expects import be_false, be_true, equal, expect
from mamba import after, before, context, description, it

from space.session import Sessions
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _link(link: Path, target: Path) -> None:
    """Make link a link to the folder target: a directory junction on Windows, as mklink /J makes one without developer
    mode, and a symbolic link elsewhere."""
    if os.name == "nt":
        import _winapi
        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def _git(folder: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=True)


def _held_names(project: Path) -> list[str]:
    return [session.name for session in Sessions(project).all()]


with description("a session's folder removed on the real file system") as self:
    with before.each:
        self.tmp = SPEC_FOLDERS.temporary()
        self.top = Path(self.tmp.name).resolve()
        self.project = self.top / "project"
        self.project.mkdir()
        Sessions(self.project).switch("pet-visits", self.project, create=True)
        self.session = Sessions(self.project).named("pet-visits")
        self.folder = self.session.record_folder
        self.aside = self.folder.with_name(f"_removing-{self.folder.name}")

    with after.each:
        shutil.rmtree(self.tmp.name, onexc=lambda function, path, error: (os.chmod(path, 0o700), function(path)))

    with context("that is a link to a folder outside the sessions"):
        with before.each:
            self.target = self.top / "elsewhere"
            shutil.move(str(self.folder), str(self.target))
            (self.target / "precious.txt").write_text("must survive", encoding="utf-8")
            _link(self.folder, self.target)
            self.session.folder.remove()

        with it("should leave every file of the folder the link points to"):
            expect((self.target / "precious.txt").is_file()).to(be_true)

        with it("should remove the link"):
            expect(os.path.lexists(self.folder)).to(be_false)

        with it("should leave no link set aside"):
            expect(os.path.lexists(self.aside)).to(be_false)

        with it("should no longer be held by its sessions"):
            expect("pet-visits" in _held_names(self.project)).to(be_false)

    with context("that is set aside where an earlier removal left a link to a folder now gone"):
        with before.each:
            gone = self.top / "gone"
            gone.mkdir()
            _link(self.aside, gone)
            gone.rmdir()
            self.session.folder.remove()

        with it("should remove the session's folder"):
            expect(os.path.lexists(self.folder)).to(be_false)

        with it("should remove the dangling link"):
            expect(os.path.lexists(self.aside)).to(be_false)

        with it("should no longer be held by its sessions"):
            expect("pet-visits" in _held_names(self.project)).to(be_false)

    with context("that holds a git repository with a commit, whose object files git writes read-only"):
        with before.each:
            spike = self.folder / "spike"
            spike.mkdir()
            _git(spike, "init", "-q")
            (spike / "a.txt").write_text("x", encoding="utf-8")
            _git(spike, "add", "-A")
            _git(spike, "-c", "user.name=t", "-c", "user.email=t@example.test", "commit", "-q", "-m", "one")
            self.session.folder.remove()

        with it("should leave nothing set aside"):
            expect(os.path.lexists(self.aside)).to(be_false)

        with it("should remove the session's folder"):
            expect(os.path.lexists(self.folder)).to(be_false)

    with context("whose name an earlier removal left set aside with a git repository in it"):
        with before.each:
            spike = self.aside / "spike"
            spike.mkdir(parents=True)
            _git(spike, "init", "-q")
            (spike / "a.txt").write_text("x", encoding="utf-8")
            _git(spike, "add", "-A")
            _git(spike, "-c", "user.name=t", "-c", "user.email=t@example.test", "commit", "-q", "-m", "one")
            self.session.folder.remove()

        with it("should clear what the earlier removal left, taking no numbered name"):
            expect(sorted(path.name for path in self.folder.parent.iterdir() if path.name.startswith("_removing-"))).to(equal([]))
