"""The files a scan of a graph's working copy found, kept from one refresh to the next: a refresh that names only files
the scan holds as they are takes the kept files, and one that names a file made or deleted, or a folder, scans again
(card 2f5349326f11)."""

import shutil
from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

from expects import be, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph import kept_scans
from harness.graph.kept_scans import KeptScans
from harness.graph.load_scope import LoadScope
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SUFFIXES = {".py"}


def _made(root: Path, relative: str) -> Path:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("x = 1\n", encoding="utf-8")
    return path


class _Scanned:
    """A working copy of two code files and a note, scanned once for its code files through the kept scans of a graph of
    no practice: a graph of every practice needs the practices registered, which a spec run alone has not done."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made(prefix="kept-scans-")).resolve()
        self.cart = _made(self.root, "shop/cart.py")
        _made(self.root, "shop/till.py")
        self.note = _made(self.root, "shop/notes.md")
        self.kept = KeptScans.of(Graph([]))
        self.first = self.files(LoadScope(self.root))

    def files(self, scope: LoadScope) -> tuple[Path, ...]:
        return self.kept.files(scope, self.root, _SUFFIXES)

    def refreshing(self, *paths: Path) -> LoadScope:
        return LoadScope(self.root, list(paths))

    def documents(self, scope: LoadScope) -> tuple[Path, ...]:
        """The markdown files of scope, those in each folder's ``.context`` too, as a practice reading its documents
        asks for them."""
        return self.kept.files(scope, self.root, {".md"}, entering_context=True)

    def walks_for(self, scope: LoadScope, taken: Callable[[LoadScope], object] | None = None) -> int:
        """How many times the working copy's folders are walked while the files of scope are taken, as taken takes them,
        the code files when it is not given."""
        with patch.object(kept_scans, "scanned_files", wraps=kept_scans.scanned_files) as walking:
            (taken or self.files)(scope)
        return walking.call_count

    def leave(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


with description("the files a scan of a graph's working copy found") as self:
    with before.each:
        self.scanned = _Scanned()

    with after.each:
        self.scanned.leave()

    with it("should list the files with the suffixes asked for, as a scan does"):
        expect([path.relative_to(self.scanned.root).as_posix() for path in self.scanned.first]).to(equal(["shop/cart.py", "shop/till.py"]))

    with context("with a refresh naming a file the scan holds, still there"):
        with it("should take the files kept"):
            expect(self.scanned.files(self.scanned.refreshing(self.scanned.cart))).to(be(self.scanned.first))

    with context("with a refresh naming a file of another suffix, made since"):
        with it("should take the files kept"):
            _made(self.scanned.root, "shop/more.md")
            expect(self.scanned.files(self.scanned.refreshing(self.scanned.root / "shop/more.md"))).to(be(self.scanned.first))

    with context("with a refresh naming a file made since"):
        with it("should list it"):
            made = _made(self.scanned.root, "shop/order.py")
            expect(self.scanned.files(self.scanned.refreshing(made))).to(equal((self.scanned.cart, made, self.scanned.root / "shop/till.py")))

        # Card 9605c9412c55: each walk of a working copy of a thousand folders is a thousand file system calls, each
        # waiting for the interpreter lock behind every busy call, so the first edit of a file just made took over 1 s.
        with it("should list it without walking the working copy's folders again"):
            made = _made(self.scanned.root, "shop/order.py")
            expect(self.scanned.walks_for(self.scanned.refreshing(made))).to(equal(0))

    with context("with a refresh naming a file deleted since"):
        with it("should leave it out"):
            self.scanned.cart.unlink()
            expect(self.scanned.files(self.scanned.refreshing(self.scanned.cart))).to(equal((self.scanned.root / "shop/till.py",)))

        with it("should leave it out without walking the working copy's folders again"):
            self.scanned.cart.unlink()
            expect(self.scanned.walks_for(self.scanned.refreshing(self.scanned.cart))).to(equal(0))

    with context("with a refresh naming a file made since in a folder a scan skips"):
        with it("should take the files kept"):
            made = _made(self.scanned.root, "shop/fixtures/order.py")
            expect(self.scanned.files(self.scanned.refreshing(made))).to(be(self.scanned.first))

    with context("with a refresh naming a folder"):
        with it("should scan again"):
            expect(self.scanned.files(self.scanned.refreshing(self.scanned.root / "shop"))).not_to(be(self.scanned.first))

    with context("with a read of the whole working copy"):
        with it("should scan again"):
            expect(self.scanned.files(LoadScope(self.scanned.root))).not_to(be(self.scanned.first))

    with context("with the documents in each folder's .context asked for too"):
        with before.each:
            self.model = _made(self.scanned.root, "shop/.context/domain-model.md")
            self.documents = self.scanned.documents(LoadScope(self.scanned.root))

        with it("should list the documents a .context holds"):
            expect([path.relative_to(self.scanned.root).as_posix() for path in self.documents]).to(equal(["shop/.context/domain-model.md", "shop/notes.md"]))

        with context("with a refresh naming a document made since in a .context"):
            with before.each:
                self.marker = _made(self.scanned.root, "shop/.context/bounded-context.md")

            with it("should list it"):
                expect(self.scanned.documents(self.scanned.refreshing(self.marker))).to(equal((self.marker, self.model, self.scanned.note)))

            with it("should list it without walking the working copy's folders again"):
                expect(self.scanned.walks_for(self.scanned.refreshing(self.marker), self.scanned.documents)).to(equal(0))
