"""An edit a call asks for is answered once the change log keeps it and every format but the drawings holds it: its own
file, and each other format switched on, such as the class's code beside its model card. A test or an editor opens a code
file directly and never sees the change log, and an answer names files the caller reads at once, such as the story test
story.make_story_test made or a card a member's edit leaves a mention on (card c03d9fe96bb4). Written after the answer,
make_story_test answered no file made, and a member's edit named the cards it had not written yet as left alone."""

from pathlib import Path
from types import SimpleNamespace

from expects import contain, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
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
    """What a chat's call of tool answers, its drawings left to draw after the answer."""
    call = ToolCall(arguments, project.root, ToolRequest(tool=tool, mcp_host=SimpleNamespace(checkout_toolsets=project.server), answers_a_chat=True))
    with CALLS_BEING_ANSWERED.answering(call):
        return project.server.answer(tool, call)


with description("a class member's edit a chat asks for, kept in its model card and its code") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()
        self.project = BoardsProject({**FILES, **_SHOP}, toolsets=("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",))

    with after.all:
        OPEN_PROJECTS.close_all()
        self.made.remove()

    with context("named by its model card, that is answered"):
        with before.all:
            _answered(self.project, "ooad-class.edit_member", file=_CARDS, read_path="shop/ledger", member="shop/ledger/balance", declaration="balance: float")

        with it("should hold the edit in the code"):
            expect(self.project.text_of(_LEDGER_PY)).to(contain("balance: float"))

        with context("then named by its code, that is answered"):
            with before.all:
                _answered(self.project, "ooad-class.edit_member", file=_LEDGER_PY, read_path="shop/ledger", member="shop/ledger/balance", declaration="balance: bytes")

            with it("should hold the edit in the model card"):
                expect(self.project.text_of(_CARDS)).to(contain("+ balance: bytes"))
