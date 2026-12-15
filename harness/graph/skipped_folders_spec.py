"""The files a scan of a working copy lists, from one walk of its folders kept in the process: every practice and overlay
that lists its candidate files asks for its own suffixes, and while one call lists them (``WALKS.walked_once``) the
folders are walked once for all of them, where each walked the whole working copy again (card 2f59d5e59009). Between
calls the walk is made again, each folder's listing kept by its time, and the files are listed again only when a folder
changed."""

import shutil
from pathlib import Path

from expects import be, equal, expect
from mamba import after, before, context, description, it

import harness.graph.skipped_folders as skipped_folders
from harness.graph.skipped_folders import WALKS, scanned_files
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _made(root: Path, relative: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x = 1\n", encoding="utf-8")
    return path


def _named(root: Path, files) -> list[str]:
    return [path.relative_to(root).as_posix() for path in files]


class _CountedWalks:
    """The walks of the working copy's folders made while it is held, each by the folder it starts from."""

    def __init__(self) -> None:
        self.tops: list[str] = []
        self._walk = skipped_folders.walk

    def __enter__(self) -> "_CountedWalks":
        def counted(top):
            self.tops.append(str(top))
            return self._walk(top)

        skipped_folders.walk = counted
        return self

    def __exit__(self, *raised) -> None:
        skipped_folders.walk = self._walk


with description("the files a scan of a working copy lists") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="kept-walks-")).resolve()
        self.cart = _made(self.root, "shop/cart.py")
        _made(self.root, "shop/notes.md")
        _made(self.root, "shop/.context/shop-model.md")
        _made(self.root, "node_modules/lib/index.py")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should list the files with the suffixes asked for, outside every .context and skipped folder"):
        expect(_named(self.root, scanned_files(self.root, {".py"}))).to(equal(["shop/cart.py"]))

    with it("should list every file outside every .context and skipped folder when no suffix is asked for"):
        expect(_named(self.root, scanned_files(self.root))).to(equal(["shop/cart.py", "shop/notes.md"]))

    with context("entering each .context"):
        with it("should list the documents kept there too"):
            expect(_named(self.root, scanned_files(self.root, {".md"}, entering_context=True))).to(equal(["shop/.context/shop-model.md", "shop/notes.md"]))

    with context("with several suffixes asked for in turn while one call lists them"):
        with it("should walk the working copy's folders once"):
            with _CountedWalks() as counted, WALKS.walked_once():
                scanned_files(self.root, {".py"})
                scanned_files(self.root, {".md"}, entering_context=True)
                scanned_files(self.root)
            expect(counted.tops).to(equal([str(self.root)]))

    with context("with nothing changed since the last scan"):
        with it("should list the files kept"):
            first = WALKS.files(self.root, {".py"})
            expect(WALKS.files(self.root, {".py"})).to(be(first))

    with context("with a file made since"):
        with it("should list it"):
            WALKS.files(self.root, {".py"})
            _made(self.root, "shop/order.py")
            expect(_named(self.root, scanned_files(self.root, {".py"}))).to(equal(["shop/cart.py", "shop/order.py"]))

    with context("with a file deleted since"):
        with it("should leave it out"):
            WALKS.files(self.root, {".py"})
            self.cart.unlink()
            expect(scanned_files(self.root, {".py"})).to(equal([]))

    with context("with a folder made since"):
        with it("should list the files in it"):
            WALKS.files(self.root, {".py"})
            _made(self.root, "till/till.py")
            expect(_named(self.root, scanned_files(self.root, {".py"}))).to(equal(["shop/cart.py", "till/till.py"]))

    with context("with a folder that is not there"):
        with it("should list nothing"):
            expect(scanned_files(self.root / "gone", {".py"})).to(equal([]))

    # An example project is read as a graph of its own by the specs that use it, never as the project's own code: the
    # person, 2026-12-15, "these example projects do not belong in the KG".
    with context("with example projects in it"):
        with before.each:
            _made(self.root, "shop/.examples/sample.py")
            _made(self.root, "test-area/pml-web/src/line.py")

        with it("should leave an .examples folder and the test area out"):
            expect(_named(self.root, scanned_files(self.root, {".py"}))).to(equal(["shop/cart.py"]))
