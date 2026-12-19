"""An edit a call asks for is answered once the change log keeps it and the node's own file holds it: every other format
switched on is written after the answer, in the order the edits were made, and before the next edit is made (card
c03d9fe96bb4). Writing them first held a class member's edit 2.6 s of its 3.1 s on this repository."""

from pathlib import Path
from types import SimpleNamespace

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_CARDS, _LEDGER_PY = "shop/.context/shop-model.md", "shop/ledger.py"
_SHOP = {
    "shop/.context/module-context.md": "# shop\n",
    _CARDS: "# shop\n\n## Ledger\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n",
    _LEDGER_PY: "class Ledger:\n    balance: int\n\n    def record(self, entry: str) -> str:\n        return entry\n",
}


def _answered(project: BoardsProject, tool: str, **arguments: object) -> object:
    """What a chat's call of tool answers, its writes after the answer left waiting."""
    call = ToolCall(arguments, project.root, ToolRequest(tool=tool, mcp_host=SimpleNamespace(checkout_toolsets=project.server), answers_a_chat=True))
    with CALLS_BEING_ANSWERED.answering(call):
        return project.server.answer(tool, call)


def _landed(project: BoardsProject) -> None:
    """Make every write waiting after the answers."""
    WRITES_AFTER_ANSWER.of(ToolCall({}, project.root).session.graph.changes).write_waiting()


with description("a class member's edit a chat asks for, kept in its model card and its code") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject({**FILES, **_SHOP}, toolsets=("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",))

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with context("that is answered"):
        with before.all:
            _answered(self.project, "ooad-class.edit_member", file=_CARDS, read_path="shop/ledger", member="shop/ledger/balance", declaration="balance: float")

        with it("should hold the edit in the model card the call named"):
            expect(self.project.text_of(_CARDS)).to(contain("+ balance: float"))

        with it("should leave the code as it was until the writes after the answer are made"):
            expect(self.project.text_of(_LEDGER_PY)).to(contain("balance: int"))

        with context("with the writes after the answer made"):
            with before.all:
                _landed(self.project)

            with it("should hold the edit in the code"):
                expect(self.project.text_of(_LEDGER_PY)).to(contain("balance: float"))

            with context("that another edit of the class follows in its code, answered before its own writes are made"):
                with before.all:
                    _answered(self.project, "ooad-class.edit_member", file=_LEDGER_PY, read_path="shop/ledger", member="shop/ledger/balance", declaration="balance: str")
                    _answered(self.project, "ooad-class.edit_member", file=_CARDS, read_path="shop/ledger", member="shop/ledger/balance", declaration="balance: bytes")
                    _landed(self.project)

                with it("should make the third edit on top of the second, in the code"):
                    expect(self.project.text_of(_LEDGER_PY)).to(contain("balance: bytes"))

                with it("should write the last edit in the model card"):
                    expect(self.project.text_of(_CARDS)).to(contain("+ balance: bytes"))
