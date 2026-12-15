"""A graph's manifest while a refresh reads files (*ReadsAhead*). A refresh keeps the files it reads in the manifest as
read before it reads them, so a file changed while it is read is found by the next check, and a save meanwhile keeps
each of them as the manifest kept it before."""

import shutil
from pathlib import Path

from expects import be_none, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph_manifest import GraphKey, GraphManifest, content_hash
from harness.graph.reads_ahead import ReadsAhead
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _written(folder: Path, name: str, text: str) -> Path:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def _hash_of(manifest: GraphManifest, path: Path) -> str | None:
    state = manifest.file_key.state_of(path.name)
    return state.content_hash if state is not None else None


with description("a graph's manifest while a refresh reads its files"):

    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="reads-ahead-"))
        self.cart = _written(self.folder, "cart.py", "class Cart:\n    pass\n")
        self.till = _written(self.folder, "till.py", "class Till:\n    pass\n")
        self.before = GraphManifest.made(self.folder, GraphKey(1, {}, []), [self.cart, self.till])
        self.read_before = content_hash(self.cart)
        _written(self.folder, "cart.py", "class Cart:\n    total = 2\n")
        self.receipt = _written(self.folder, "receipt.py", "class Receipt:\n    pass\n")
        self.ahead = ReadsAhead()
        # The manifest a refresh keeps before its worker reads cart.py and the receipt added since.
        self.read = self.before.read_with_added([self.cart, self.receipt])

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that has not answered yet"):

        with before.each:
            self.reading = self.ahead.started([self.cart, self.receipt], self.before)

        with it("should keep a file it reads as the manifest kept it before"):
            expect(_hash_of(self.ahead.held(self.read), self.cart)).to(equal(self.read_before))

        with it("should leave out a file it reads that the manifest did not keep before"):
            expect(_hash_of(self.ahead.held(self.read), self.receipt)).to(be_none)

        with it("should keep every other file as the manifest keeps it"):
            expect(_hash_of(self.ahead.held(self.read), self.till)).to(equal(content_hash(self.till)))

        with context("while a later refresh of the same file waits"):

            with before.each:
                self.later = self.ahead.started([self.cart], self.read)
                self.read_again = self.read.read_with_added([self.cart])

            with it("should keep the file as the manifest kept it before the first"):
                expect(_hash_of(self.ahead.held(self.read_again), self.cart)).to(equal(self.read_before))

    with context("that answered"):

        with it("should keep the files it read as read"):
            reading = self.ahead.started([self.cart, self.receipt], self.before)
            self.ahead.ended(reading)
            expect(_hash_of(self.ahead.held(self.read), self.cart)).to(equal(content_hash(self.cart)))

    with context("of a graph that kept no manifest before"):

        with it("should hold none"):
            self.ahead.started([self.cart], None)
            expect(self.ahead.held(self.read)).to(be_none)
