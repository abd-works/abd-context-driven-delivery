from pathlib import Path

from expects import equal, expect
from mamba import after, before, describe, it

from harness.graph.file_texts import FileTexts
from harness.graph.named_lines import NamedLines, writes_a_shape
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STORY_TEST = '# Story: Add Book\nwith story("Add Book"):\n    with scenario("Add Book again"):\n# Story: Add Booking\n'
SHAPES = ('story("{name}")', "# Story: {name}")


with describe(NamedLines):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.file = Path(SPEC_FOLDERS.made()) / "add_book_story.test.py"
        self.file.write_text(STORY_TEST, encoding="utf-8")
        self.lines = NamedLines(FileTexts())

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with describe("renamed"):
        with it("writes the new name in each line that writes the old one in a shape"):
            self.lines.renamed([self.file], SHAPES, "Add Book", "Add Title")
            expect(self.file.read_text(encoding="utf-8").splitlines()[:2]).to(equal(["# Story: Add Title", 'with story("Add Title"):']))

        with it("leaves a line that writes the old name in no shape as it was"):
            self.lines.renamed([self.file], SHAPES, "Add Book", "Add Title")
            expect(self.file.read_text(encoding="utf-8").splitlines()[2]).to(equal('    with scenario("Add Book again"):'))

        with it("leaves a longer name that starts with the old one as it was"):
            self.lines.renamed([self.file], SHAPES, "Add Book", "Add Title")
            expect(self.file.read_text(encoding="utf-8").splitlines()[3]).to(equal("# Story: Add Booking"))

        with it("answers that it wrote a line"):
            expect(self.lines.renamed([self.file], SHAPES, "Add Book", "Add Title")).to(equal(True))

        with it("answers that it wrote nothing when no line names the node"):
            expect(self.lines.renamed([self.file], SHAPES, "Pay", "Settle")).to(equal(False))

    with describe("renamed_on"):
        with it("writes the new name where the old one is written whole on each line given"):
            self.lines.renamed_on({self.file: {3}}, "Add Book", "Add Title")
            expect(self.file.read_text(encoding="utf-8").splitlines()[2]).to(equal('    with scenario("Add Title again"):'))

        with it("leaves every line not given as it was"):
            self.lines.renamed_on({self.file: {3}}, "Add Book", "Add Title")
            expect(self.file.read_text(encoding="utf-8").splitlines()[0]).to(equal("# Story: Add Book"))

        with it("leaves a longer name on a line given as it was"):
            self.lines.renamed_on({self.file: {4}}, "Add Book", "Add Title")
            expect(self.file.read_text(encoding="utf-8").splitlines()[3]).to(equal("# Story: Add Booking"))


with describe("a file's text that may write a node's place in one of its kind's shapes"):
    with it("is one that does, whatever name the shape writes"):
        expect(writes_a_shape("from story_test import story\n\n  # Story: Put Book In\n", SHAPES)).to(equal(True))

    with it("is not one that names the node only in prose"):
        expect(writes_a_shape("Notes: the Add Book story is first.\n", SHAPES)).to(equal(False))

    with it("is not one for a kind that declares no shapes"):
        expect(writes_a_shape("# Story: Add Book\n", ())).to(equal(False))
