"""SessionPaths - how a session names the files a page lists from its project's top (``in_project``) and from its graph's
folder (``named_from``), looking each up on the disk once (card 789435d8660d: the Knowledge Graph app sends every file it
lists with each node it opens, and looking up 9,052 of them twice took most of a branch read's 5.5-9.9 s). The session is
faked: only its checkout's top is read."""

import os
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.process import whole_path as whole_path_module
from space.session.session_paths import SessionPaths
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_LISTED = ["shop/cart.py", ".context/story-map.md", "notes/not-written-yet.md"]


def _folder_linked(link: Path, target: Path) -> None:
    """link made a link to the folder target: a junction on Windows, which needs no privilege a symbolic link needs."""
    if sys.platform == "win32":
        import _winapi

        _winapi.CreateJunction(str(target), str(link))
    else:
        os.symlink(target, link, target_is_directory=True)


def _looked_up(call) -> list[Path]:
    """Each path asked of the disk while call runs, as ``whole_path`` and ``Path.resolve`` ask it."""
    asked_of_disk, resolve, asked = whole_path_module._asked_of_disk, Path.resolve, []

    def asked_once(path):
        asked.append(Path(path))
        return asked_of_disk(path)

    def resolved(path, strict=False):
        asked.append(path)
        return resolve(path, strict)

    with patch.object(whole_path_module, "_asked_of_disk", asked_once), patch.object(Path, "resolve", resolved):
        call()
    return asked


with description("the files a page lists") as self:
    with before.each:
        self.top = Path(SPEC_FOLDERS.made(prefix="session-paths-"))
        self.paths = SessionPaths(SimpleNamespace(checkout=SimpleNamespace(root=self.top), answer=None))

    with context("that are named from the project's top"):
        with it("should name each as the page listed it, with forward slashes"):
            expect(self.paths.in_project(_LISTED)).to(equal(_LISTED))

        with it("should name the project's top itself as ."):
            expect(self.paths.in_project(["", "."])).to(equal([".", "."]))

        with it("should leave out a file outside the project"):
            expect(self.paths.in_project(["../elsewhere/cart.py", str(self.top.parent / "other" / "x.py")])).to(equal([]))

        with it("should keep a file whose top is written with its drive in another case, as Windows names it either way"):
            whole = str(self.top.resolve() / "shop" / "cart.py")
            expect(self.paths.in_project([whole[:1].swapcase() + whole[1:]])).to(equal(["shop/cart.py"]))

        with it("should look none of them up on the disk again once named"):
            self.paths.in_project(_LISTED)
            expect([path.name for path in _looked_up(lambda: self.paths.in_project(_LISTED)) if path.name != self.top.name]).to(equal([]))

        with context("with the project's top reached through a folder link"):
            with before.each:
                self.link = Path(SPEC_FOLDERS.made(prefix="session-paths-link-")) / "top"
                _folder_linked(self.link, self.top)
                self.linked = SessionPaths(SimpleNamespace(checkout=SimpleNamespace(root=self.link), answer=None))

            with after.each:
                os.rmdir(self.link)

            with it("should name each from the top the link leads to, as the graph names its files"):
                expect(self.linked.in_project(_LISTED)).to(equal(_LISTED))

            with it("should read each from the top the link leads to, not through the link"):
                expect(self.linked.listed(_LISTED)).to(equal([self.top.resolve() / listed for listed in _LISTED]))

    with context("that are named from the graph's folder"):
        with context("with the graph opened on the project's top"):
            with it("should name each as the page listed it, with forward slashes"):
                expect(self.paths.named_from(str(self.top.resolve()), _LISTED)).to(equal(_LISTED))

        with context("with the graph opened on a folder below the top"):
            with before.each:
                self.folder = str((self.top / "shop").resolve())

            with it("should name a file of that folder from it"):
                expect(self.paths.named_from(self.folder, ["shop/cart.py"])).to(equal(["cart.py"]))

            with it("should name a file outside that folder from it with .."):
                expect(self.paths.named_from(self.folder, [".context/story-map.md"])).to(equal(["../.context/story-map.md"]))

        with it("should look none of them up on the disk again once named from the same folder"):
            folder = str(self.top.resolve())
            self.paths.named_from(folder, _LISTED)
            expect([path.name for path in _looked_up(lambda: self.paths.named_from(folder, _LISTED)) if path.name != self.top.name]).to(equal([]))
