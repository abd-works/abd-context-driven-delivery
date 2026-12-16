"""What a chat is answered of the node its edit changed: the path the graph holds it at, which the next tool names it by,
though a read of its file replaced the graph's node of it before the answer was sent, and though the model shown keeps
the path its rename took away (card 33c0429ed024)."""

import json
from pathlib import Path
from types import SimpleNamespace

from expects import equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, RENAMED_STORY, SCENARIOS_FILE, STORY, TWO_STORIES, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_CARDS, _LEDGER_PY = "shop/.context/shop-model.md", "shop/ledger.py"
_SHOP = {
    "shop/.context/module-context.md": "# shop\n",
    _CARDS: "# shop\n\n## Ledger\n\n------\n+ balance: int\n----\n+ record(entry: str): str\n",
    _LEDGER_PY: "class Ledger:\n    balance: int\n\n    def record(self, entry: str) -> str:\n        return entry\n",
}


def _sent(project: BoardsProject, tool: str, read_meanwhile: str = "", **arguments: object) -> dict:
    """What a chat is sent for its call of tool, the graph reading the file at read_meanwhile again, when one is named,
    once the edit is made and before its answer is sent, as another chat's call has it do."""
    call = ToolCall(arguments, project.root, ToolRequest(tool=tool, mcp_host=SimpleNamespace(checkout_toolsets=project.server), answers_a_chat=True))
    with CALLS_BEING_ANSWERED.answering(call):
        answered = project.server.answer(tool, call)
        if read_meanwhile:
            call.session.graph.reads.refresh([str(project.root / read_meanwhile)])
        # What the cdd server sends the chat in the answer's place (``McpHost.answer_for_chat``).
        sent = json.loads(json.dumps(answered.for_chat(call) if hasattr(answered, "for_chat") else answered, default=data_of))
    WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
    return sent


def _viewed(project: BoardsProject, edits: list[dict]) -> dict:
    """What a view, such as the Knowledge Graph's Node Editor, is sent for its call of graph.batch making edits: the
    batch whole, as the cdd server sends a view its answer."""
    call = ToolCall({"edits": edits}, project.root, ToolRequest(tool="graph.batch", mcp_host=SimpleNamespace(checkout_toolsets=project.server), from_a_view=True))
    with CALLS_BEING_ANSWERED.answering(call):
        viewed = json.loads(json.dumps(project.server.answer("graph.batch", call), default=data_of))
    WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
    return viewed


with description("a node an edit changed, answered to the chat") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = BoardsProject({**FILES, **_SHOP}, toolsets=("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",))

    with after.all:
        self.made_describe.remove()
        OPEN_PROJECTS.close_all()

    with context("a class whose file is read again before the answer is sent"):
        with before.all:
            self.sent = _sent(self.project, "ooad-class.edit_description", _LEDGER_PY, file=_LEDGER_PY, read_path="shop/ledger", description="Keeps every entry.")

        with it("should name the class by its path under its module"):
            expect(self.sent["read_path"]).to(equal("shop/ledger"))

    with context("a class of a batch, its file read again before the answer is sent"):
        with before.all:
            edit = {"tool": "ooad-class.edit_description", "arguments": {"file": _LEDGER_PY, "read_path": "shop/ledger", "description": "Keeps each entry."}}
            self.sent = _sent(self.project, "graph.batch", _LEDGER_PY, edits=[edit])

        with it("should name the class by its path under its module"):
            expect(self.sent["answer"]["read_path"]).to(equal("shop/ledger"))

    with context("a scenario that was renamed"):
        with before.all:
            self.sent = _sent(self.project, "scenario.rename", file=SCENARIOS_FILE, read_path=f"{STORY}/open-a-board", name="Open one board")

        with it("should name the scenario by the path its new name gives it"):
            expect(self.sent["read_path"]).to(equal(f"{STORY}/open-one-board"))


with description("a node a view's batch renamed, answered to the view, as the Knowledge Graph's Node Editor renames it") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with after.all:
        self.made_describe.remove()
        OPEN_PROJECTS.close_all()

    # Every story rename answered a view the whole story map, several MB on a real map (card 5fa4d5351c19), and a
    # second rename sent the story's old path, since nothing told the page its new one (GitHub #271).
    with context("a story renamed"):
        with before.all:
            project = BoardsProject(TWO_STORIES)
            self.viewed = _viewed(project, [{"tool": "story.rename", "arguments": {"file": MAP_FILE, "read_path": STORY, "name": "Open Every Board"}}])
            self.changed = self.viewed["edits"][0]["changed"]

        with it("should answer the story it renamed, not the whole story map"):
            expect(self.viewed["answer"]["read_path"]).to(equal(RENAMED_STORY))

        with it("should answer the story where the tree shows it now, by its new path and id"):
            expect([(each["entry"]["node"]["path"], each["entry"]["node"]["node_id"].rsplit(":", 1)[-1]) for each in self.changed]).to(equal([(RENAMED_STORY, "Open Every Board")]))

        with it("should answer the story's own entry, its scenarios left to be read when it is opened"):
            expect([each["entry"]["children"] for each in self.changed]).to(equal([[]]))

    with context("a class renamed"):
        with before.all:
            project = BoardsProject({**FILES, **_SHOP}, toolsets=("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",))
            self.viewed = _viewed(project, [{"tool": "ooad-class.rename", "arguments": {"file": _LEDGER_PY, "read_path": "shop/ledger", "name": "Book"}}])

        with it("should answer the class where the tree shows it now, by its new path and id"):
            expect([(each["entry"]["node"]["path"], each["entry"]["node"]["node_id"].rsplit(":", 1)[-1]) for each in self.viewed["edits"][0]["changed"]]).to(equal([("shop/book", "Book")]))
