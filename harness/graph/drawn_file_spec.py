"""A file a format draws a practice's nodes in, read for whether it holds a drawing or board at all: one that does not is
no hand edit for the graph to keep, and a write refuses it as a file that cannot be read (card 84a709f18acd)."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.drawn_file import DrawnFile
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_DRAWING = '<mxfile><diagram><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>'
_BOARD = '{"elements": {"story.user.1": {}}}'


def _cannot_be_read(folder: Path, name: str, text: str) -> bool:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return DrawnFile(path).cannot_be_read


with description("a file a format draws a practice's nodes in"):

    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="drawn-file-"))

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("a draw.io drawing"):

        with it("should read when it holds a drawing"):
            expect(_cannot_be_read(self.folder, "story-map.drawio", _DRAWING)).to(equal(False))

        with it("should not read when written over with text that is no drawing"):
            expect(_cannot_be_read(self.folder, "story-map.drawio", "not a drawing")).to(equal(True))

    # Card 31469da3fb10: a drawing named in capitals is a drawing all the same.
    with context("a draw.io drawing named in capitals"):

        with it("should not read when written over with text that is no drawing"):
            expect(_cannot_be_read(self.folder, "STORY-MAP.DRAWIO", "not a drawing")).to(equal(True))

    with context("a whiteboard"):

        with it("should read when it holds a board"):
            expect(_cannot_be_read(self.folder, "story-map.whiteboard", _BOARD)).to(equal(False))

        with it("should not read when written over with text that is no board"):
            expect(_cannot_be_read(self.folder, "story-map.whiteboard", "not a board")).to(equal(True))

    with context("of another kind, such as a story map in markdown"):

        with it("should never be told unreadable"):
            expect(_cannot_be_read(self.folder, "story-map.md", "not a drawing")).to(equal(False))

    with context("that is not there"):

        with it("should never be told unreadable"):
            expect(DrawnFile(self.folder / "gone.drawio").cannot_be_read).to(equal(False))
