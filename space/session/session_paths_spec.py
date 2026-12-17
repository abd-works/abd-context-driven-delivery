"""SessionPaths - how a session names the files a page lists from its project's top (``in_project``), looking each up on
the disk once (card 789435d8660d: the Knowledge Graph app sends every file it lists with each node it opens, and looking
up 9,052 of them twice took most of a branch read's 5.5-9.9 s). The session is faked: only its checkout's top is read."""

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import equal, expect
from mamba import before, description, it

from harness.process import whole_path as whole_path_module
from space.session.session_paths import SessionPaths
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_LISTED = ["shop/cart.py", ".context/story-map.md", "notes/not-written-yet.md"]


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


with description("the files a page lists, named from the project's top") as self:
    with before.each:
        self.top = Path(SPEC_FOLDERS.made(prefix="session-paths-"))
        self.paths = SessionPaths(SimpleNamespace(checkout=SimpleNamespace(root=self.top), answer=None))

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
