"""Mamba spec for a render saved onto a file already there, in a document, a drawing, or a canvas: the file keeps the
line ending it was written with, LF or CRLF, so a diff shows only what the render changed. A new file takes the
machine's own."""

import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.render.rendered_canvas import RenderedCanvas
from cdd_guidance.actions.render.rendered_file import RenderedFile
from harness.design_canvas.versions import CanvasVersions
from harness.guidance.practice_formats import FormatAdapter, Rendered
from harness.markdown.format import Format
from space.session.spec_support.spec_folders import SPEC_FOLDERS

MARKDOWN = "# Bookshop\n\nA shop that sells books.\n"
DRAWING = '<mxfile>\n  <diagram name="Bookshop">\n  </diagram>\n</mxfile>\n'
CANVAS = '{\n  "screens": []\n}\n'


class _CanvasAdapter(FormatAdapter):
    """A canvas format that reads back every file of the version, as the render wrote it."""

    def reads_file(self, file: Path, text: str) -> bool:
        return True


def _crlf_only(data: bytes) -> bool:
    """Whether every line of data ends in CRLF."""
    return data.count(b"\n") == data.count(b"\r\n")


with description("a render saved onto a file already there") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="kept-line-ending-"))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that is a markdown document a person wrote"):
        with before.each:
            self.file = self.root / "bookshop.md"

        with it("should keep a file written with LF endings in LF, whatever the machine writes"):
            self.file.write_bytes(b"# Bookshop\n\nA shop.\n")
            RenderedFile(self.file, Format("markdown")).save(Rendered("markdown", MARKDOWN))
            expect(self.file.read_bytes()).not_to(contain(b"\r\n"))

        with it("should keep a file written with CRLF endings in CRLF"):
            self.file.write_bytes(b"# Bookshop\r\n\r\nA shop.\r\n")
            RenderedFile(self.file, Format("markdown")).save(Rendered("markdown", MARKDOWN))
            expect(_crlf_only(self.file.read_bytes())).to(equal(True))

    with context("that is a drawing"):
        with before.each:
            self.file = self.root / "bookshop.drawio"

        with it("should keep a file written with LF endings in LF"):
            self.file.write_bytes(b"<mxfile>\n</mxfile>\n")
            RenderedFile(self.file, Format("drawio")).save(Rendered("drawio", DRAWING))
            expect(self.file.read_bytes()).not_to(contain(b"\r\n"))

        with it("should keep a file written with CRLF endings in CRLF"):
            self.file.write_bytes(b"<mxfile>\r\n</mxfile>\r\n")
            RenderedFile(self.file, Format("drawio")).save(Rendered("drawio", DRAWING))
            expect(_crlf_only(self.file.read_bytes())).to(equal(True))

    with context("that is a file of the canvas version being prepared"):
        with before.each:
            self.canvas = RenderedCanvas(CanvasVersions.in_practice_root(self.root), _CanvasAdapter())
            self.file = Path(self.canvas.save(Rendered("claude_artifact", {"project/canvas.json": CANVAS})).paths[0])

        with it("should keep a file written with LF endings in LF"):
            self.file.write_bytes(b'{\n  "screens": [1]\n}\n')
            self.canvas.save(Rendered("claude_artifact", {"project/canvas.json": CANVAS}))
            expect(self.file.read_bytes()).not_to(contain(b"\r\n"))

        with it("should keep a file written with CRLF endings in CRLF"):
            self.file.write_bytes(b'{\r\n  "screens": [1]\r\n}\r\n')
            self.canvas.save(Rendered("claude_artifact", {"project/canvas.json": CANVAS}))
            expect(_crlf_only(self.file.read_bytes())).to(equal(True))
