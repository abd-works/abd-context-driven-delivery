import tempfile
from pathlib import Path

from expects import be_above_or_equal, equal, expect
from mamba import before, context, description, it

from harness.graph.file_lines import WINDOWS_PATH_LIMIT, BuildReads, FileLines, extended_length_form, plain_form
from harness.graph.graph import Source
from harness.graph.location import Location


with description("the lines a graph build reads of a file") as self:
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        self.file = self.root / "story.ts"
        self.file.write_text("story('one', () => {\n  scenario('a');\n});\n", encoding="utf-8")

    with it("should be the file's lines"):
        expect(FileLines(self.file).lines).to(equal(["story('one', () => {", "  scenario('a');", "});"]))

    with context("that the file changes under"):
        with before.each:
            self.during = []
            with BuildReads():
                self.during.append(FileLines(self.file).lines)
                self.file.write_text("story('two');\n", encoding="utf-8")
                self.during.append(FileLines(self.file).lines)

        with it("should be read from disk once while the build runs"):
            expect(self.during[1]).to(equal(self.during[0]))

        with it("should be read again by the next build"):
            with BuildReads():
                expect(FileLines(self.file).lines).to(equal(["story('two');"]))

        with it("should be read again outside a build"):
            expect(FileLines(self.file).lines).to(equal(["story('two');"]))

    with context("that a node's source widens to its call's close in"):
        with before.each:
            with BuildReads():
                self.first = Source.from_root(str(self.root), Location("story.ts", 1, 1))
                self.first.widen_to_call_close()
            self.file.write_text("story('one', () => {\n  scenario('a');\n  scenario('b');\n});\n", encoding="utf-8")
            with BuildReads():
                self.second = Source.from_root(str(self.root), Location("story.ts", 1, 1))
                self.second.widen_to_call_close()

        with it("should close where the file closed the call in the build that read it"):
            expect(self.first.end_line).to(equal(3))

        with it("should close where the file closes it now in a later build"):
            expect(self.second.end_line).to(equal(4))


# A folder of a Windows drive and a folder of a network share, each long enough that, with a file in it, its path
# passes the length Windows opens plainly.
_DEEP = "\\".join(["a-folder-name-that-takes-up-room"] * 9)
_ON_DRIVE = f"C:\\work\\{_DEEP}\\story_test.md"
_ON_SHARE = f"\\\\server\\share\\{_DEEP}\\story_test.md"
_EXTENDED = "\\\\?\\"


with description("a path too long for Windows to open plainly") as self:
    with it("should be at least as long as Windows opens plainly"):
        expect(len(_ON_DRIVE)).to(be_above_or_equal(WINDOWS_PATH_LIMIT))

    with context("that is a file on a drive"):
        with it("should be opened by its extended-length form"):
            expect(extended_length_form(_ON_DRIVE)).to(equal(_EXTENDED + _ON_DRIVE))

        with it("should be written with backslashes alone in that form"):
            expect(extended_length_form(_ON_DRIVE.replace("\\", "/"))).to(equal(_EXTENDED + _ON_DRIVE))

        with it("should be named again by its plain form"):
            expect(plain_form(extended_length_form(_ON_DRIVE))).to(equal(_ON_DRIVE))

    with context("that is a file on a network share"):
        with it("should be opened by the extended-length form of a share"):
            expect(extended_length_form(_ON_SHARE)).to(equal(_EXTENDED + "UNC\\" + _ON_SHARE[2:]))

        with it("should be named again by its plain form"):
            expect(plain_form(extended_length_form(_ON_SHARE))).to(equal(_ON_SHARE))

    with context("that is already in its extended-length form"):
        with it("should be left as it is"):
            expect(extended_length_form(_EXTENDED + _ON_DRIVE)).to(equal(_EXTENDED + _ON_DRIVE))

    with context("that is relative"):
        with it("should be left as it is, since only an absolute path has an extended-length form"):
            expect(extended_length_form(f"{_DEEP}\\story_test.md")).to(equal(f"{_DEEP}\\story_test.md"))


with description("a path short enough for Windows to open plainly") as self:
    with it("should be opened as it is"):
        expect(extended_length_form("C:\\work\\story_test.md")).to(equal("C:\\work\\story_test.md"))

    with it("should be opened by its extended-length form when a walk asks for every path in that form"):
        expect(extended_length_form("C:\\work", limit=0)).to(equal(_EXTENDED + "C:\\work"))

    with it("should be named as it is"):
        expect(plain_form("C:\\work\\story_test.md")).to(equal("C:\\work\\story_test.md"))
