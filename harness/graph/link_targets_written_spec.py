"""LinkTargetsWritten: what each file writes after each ``#``, read once for as long as the file keeps its size and the
time it last changed, and asked whether a file writes a link to a node by its path or the anchor its name starts."""
import os
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it

from harness.graph.links_reaching import LinkTargetsWritten
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SCENARIOS = "## [Add Book To Cart](../story-map.md#sell-books/fill-cart/add-book-to-cart)\n\nSee [the cart](cart.md#Cart-Shown) # a note\n"


with description("the link targets the files of a project write") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.file = Path(SPEC_FOLDERS.made(prefix="link-targets-")) / "scenarios.md"
        self.file.write_text(_SCENARIOS, encoding="utf-8")
        self.targets = LinkTargetsWritten()

    with after.each:
        self.made.remove()

    with description("with a file that links a story by its path"):
        with it("should find the link by the story's path and the ) that ends it"):
            expect(self.targets.writes(self.file, ["sell-books/fill-cart/add-book-to-cart)"])).to(equal(True))

        with it("should not find a link to a path the story's path only starts"):
            expect(self.targets.writes(self.file, ["sell-books/fill-cart)"])).to(equal(False))

    with description("with a file that links a heading by an anchor, in capitals"):
        with it("should find the link by the start of the anchor, in lower case"):
            expect(self.targets.writes(self.file, ["cart-shown"])).to(equal(True))

    with description("with a file changed since it was last asked"):
        with it("should find the link the change wrote"):
            self.targets.writes(self.file, ["cart-shown"])
            self.file.write_text(_SCENARIOS + "[Pay](pay.md#pay-for-books)\n", encoding="utf-8")
            os.utime(self.file, ns=(self.file.stat().st_atime_ns, self.file.stat().st_mtime_ns + 1_000_000))
            expect(self.targets.writes(self.file, ["pay-for-books"])).to(equal(True))

    with description("with a file that is not there"):
        with it("should find no link"):
            expect(self.targets.writes(self.file.parent / "gone.md", ["cart-shown"])).to(equal(False))
