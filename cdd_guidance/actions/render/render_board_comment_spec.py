"""The file a comment on a published whiteboard is answered in: the whiteboard the board was published from, found
among the files the session's knowledge graph placed, and the fidelity the graph placed it at, whose rules the answer
hands over. A model document's whiteboard is placed at the model fidelity beside the document it draws, though the
whiteboard path the model fidelity declares names a module's folder."""

from expects import contain, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from cdd_guidance.actions.render.render import Render
from harness.agent_tools.tool_call import ToolCall
from harness.whiteboard.whiteboard import Whiteboard
from space.session.spec_support.throwaway_project import ThrowawayProject

_BOARD = "https://claude.ai/artifact/0f6b1c2e-4d5a-4b7c-9e8f-1a2b3c4d5e6f"
_MODEL_DOCUMENT = "# Shelf model\n\n## Module: src\n\n**Shelf**\n- count: Number\n- stock(book)\n"


with description("a comment on the whiteboard of a model document, in a session whose graph read the document") as self:
    with before.all:
        self.project = ThrowawayProject()
        context_folder = self.project.root / ".context"
        context_folder.mkdir()
        (context_folder / "shelf-model.md").write_text(_MODEL_DOCUMENT, encoding="utf-8")
        board_file = context_folder / "shelf-model.whiteboard"
        board_file.write_text(Whiteboard.published_to('{"elements": {}}', _BOARD, board_file), encoding="utf-8")
        action = Render().for_call(ToolCall({}, self.project.root))
        root = str(self.project.root)
        action.session.graph.load_working_copy(root, {"clean_engineering": root}, force=True)
        self.answer = action.instruction("answer_board_comment").expand({"board": _BOARD}).instructions

    with after.all:
        self.project.close()

    with it("should name the whiteboard the board was published from"):
        expect(self.answer).to(contain("published from .context/shelf-model.whiteboard"))

    with it("should name the fidelity the graph placed the whiteboard at"):
        expect(self.answer).to(contain("which clean-engineering-model draws"))
