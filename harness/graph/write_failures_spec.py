"""What the chat is told when a drawing changed by hand refused an edit's draw: what happened and how to draw the edit
(card e2a3eca59432)."""

import shutil
from pathlib import Path

from expects import contain, expect
from mamba import after, before, context, description, it

from harness.graph.change_log import NodeChange
from harness.graph.drawn_mark import DrawnMark
from harness.graph.file_texts import FileChangedOutside
from harness.graph.write_failures import HandEdit
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_DRAWN = '<mxfile><diagram id="d"><mxGraphModel><root><mxCell id="0"/></root></mxGraphModel></diagram></mxfile>\n'
_RENAMED = NodeChange("Cart", "m/order", "cart.md", "rename", {"name": "Purchase"})


def _told(drawing: Path) -> str:
    """What the chat is told of drawing refusing the rename's draw."""
    now = drawing.read_text(encoding="utf-8").splitlines(keepends=True) if drawing.is_file() else []
    return HandEdit.of(_RENAMED, FileChangedOutside(drawing, [], now), "drawio").said


with description("a drawing changed by hand that refused an edit's draw"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        self.drawing = self.root / "cart.drawio"

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that carries the mark of a tool's draw"):
        with before.each:
            self.drawing.write_text(DrawnMark(_DRAWN).marked.replace('id="d"', 'id="mine"'), encoding="utf-8")

        with it("should say it was changed by hand since the graph drew it"):
            expect(_told(self.drawing)).to(contain("was changed by hand since the graph drew it"))

        with it("should say to draw it again with a render that replaces it"):
            expect(_told(self.drawing)).to(contain("render.render with replace=true"))

    with context("that carries no mark of a tool's draw"):
        with before.each:
            self.drawing.write_text(_DRAWN, encoding="utf-8")

        with it("should say it may be a tool's draw from before tools marked their draws"):
            expect(_told(self.drawing)).to(contain("drawn before tools marked their draws"))

        with it("should say a render that replaces it clears that"):
            expect(_told(self.drawing)).to(contain("render.render with replace=true"))

    with context("that is no longer there"):
        with it("should still say what happened"):
            expect(_told(self.drawing)).to(contain("was changed by hand"))
