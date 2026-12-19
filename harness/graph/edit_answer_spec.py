"""What a chat is answered of the node its edit changed: the path the graph holds it at, which the next tool names it by,
though a read of its file replaced the graph's node of it before the answer was sent, and though the model shown keeps
the path its rename took away (card 33c0429ed024)."""

import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.change_log import ChangeLog
from harness.graph.graph import PracticeNodes
from harness.graph.node_batch import _HeldBefore
from harness.process import whole_path as whole_path_module
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, RENAMED_STORY, SCENARIOS_FILE, STORY, TWO_STORIES, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

_CARDS, _LEDGER_PY = "shop/.context/shop-model.md", "shop/ledger.py"
# A story with a scenarios file of its own in its story's folder, which story.make_story_test makes its story test beside.
_CLOSE_FOLDER = "story_tests/show-boards/open-boards/close-any-board"
_CLOSE_SCENARIOS = f"{_CLOSE_FOLDER}/close_any_board_story.test.md"
_CLOSE_STORY = "show-boards/open-boards/close-any-board"
_CLOSE_FILES = {
    MAP_FILE: f"{FILES[MAP_FILE]}### (S) Person --> Close Any Board\n",
    _CLOSE_SCENARIOS: "# Sub-epic: Open Boards\n\n## Story: Close Any Board\n\n#### Scenario: Close a board\n\n*When* the Person closes the board  \n*Then* the list of boards shows\n",
}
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


def _placed(answered: list[dict]) -> list[tuple[str, str]]:
    """Each node an edit answered where the explorer tree shows it, by its path and the end of its id."""
    return [(each["entry"]["node"]["path"], each["entry"]["node"]["node_id"].rsplit(":", 1)[-1]) for each in answered]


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

    # The step the lines are chained onto is answered as its model shows it, with the lines under it; a line the batch
    # added there, which no read gave an id or a path, was sent with an empty id and read_path (changes 1545-1549).
    with context("two And lines chained onto a step in one batch"):
        with before.all:
            project = BoardsProject()
            chained = [{"tool": "step.new_continuation", "arguments": {"file": SCENARIOS_FILE, "read_path": f"{STORY}/open-a-board/step-1", "keyword": "And", "text": text}} for text in ("the board is new", "the board is empty")]
            # The files whose whole paths each edit's look for the nodes it made asked the disk for.
            asked: list[list[str]] = []
            finding: list[bool] = []
            made, asked_of_disk = _HeldBefore.made, whole_path_module._asked_of_disk

            def found(held: _HeldBefore) -> list:
                finding.append(True)
                asked.append([])
                try:
                    return made(held)
                finally:
                    finding.pop()

            def asking(path):
                if finding:
                    asked[-1].append(str(path))
                return asked_of_disk(path)

            with patch.object(_HeldBefore, "made", found), patch.object(whole_path_module, "_asked_of_disk", asking):
                self.sent = _sent(project, "graph.batch", edits=chained)
            self.made = [each["node"] for edit in self.sent["edits"] for each in edit["made"]]
            self.asked_most = max((files.count(each) for files in asked for each in files), default=0)

        with it("should name each line under the step by the id the graph holds it by"):
            expect([each["node_id"] for each in self.sent["answer"]["ands"]]).to(equal([made["node_id"] for made in self.made]))

        with it("should name each line under the step by the path the graph holds it at"):
            expect([each["read_path"] for each in self.sent["answer"]["ands"]]).to(equal([f"{STORY}/open-a-board/step-1/step-1", f"{STORY}/open-a-board/step-1/step-2"]))

        # Card c03d9fe96bb4: the nodes an epic rename made were found by asking the disk for the whole path of each
        # node's file, 5144 asks and 1.5 s for 131 files (sample lock-c03d sample-epic-rename, _HeldBefore.made).
        with it("should ask the disk for the whole path of each file the nodes an edit made are in once for the edit"):
            expect(self.asked_most).to(equal(1))

    # The story map, the top of the model a story map shown is made of, stands on no node of the graph: its epics hang
    # under the practice's root at the paths a read gives them, and its tools name it by its file alone.
    with context("an epic added to the story map shown"):
        with before.all:
            self.sent = _sent(BoardsProject(), "story-map.new_epic", file=MAP_FILE, name="Keep Boards")

        # Card 17d7688e8ff0 (237c2c3e5): the map says the Stories practice, so a page matches each edit's practice to it.
        with it("should answer the story map as the Stories practice's, by no id"):
            expect((self.sent["practice"], self.sent["node_id"])).to(equal(("stories", "")))

        with it("should answer the story map at its own path, the top no path under it names"):
            expect(self.sent["read_path"]).to(equal("story-map"))

    # Card b0935af8c9d9 (seen by Files): a scenario added through the story map's file is written in its story's
    # scenarios file, and its answer looked for it in the story map's file alone, so it told the chat no node was there.
    with context("a scenario added to a story through the story map's file"):
        with before.all:
            self.sent = _sent(BoardsProject(), "story.new_scenario", file=MAP_FILE, read_path=STORY, name="Close the board")

        with it("should answer the story with the scenario under it, by the id and the path the graph holds it at in its scenarios file"):
            added = [(each["path"], each["node_id"].startswith(f"stories:Scenario:{SCENARIOS_FILE}:")) for each in self.sent.get("scenarios", []) if each["name"] == "Close the board"]
            expect((self.sent.get("told"), self.sent.get("path"), added)).to(equal((None, STORY, [(f"{STORY}/close-the-board", True)])))

    # Card b0935af8c9d9: the Stories epic a scenarios file's model is made under stands on no node of the graph, since a
    # scenarios file writes none of the epics above its stories, and a story there stands on the story map's node: a view
    # sent the model whole is sent the epic as the model's own scaffolding, the one node besides the map with no id.
    with context("a story of a scenarios file renamed, its model sent to a view whole"):
        with before.all:
            project = BoardsProject()
            call = ToolCall({"file": SCENARIOS_FILE, "read_path": STORY, "name": "Open Every Board"}, project.root, ToolRequest(tool="story.rename", mcp_host=SimpleNamespace(checkout_toolsets=project.server)))
            with CALLS_BEING_ANSWERED.answering(call):
                whole = json.loads(json.dumps(project.server.answer("story.rename", call), default=data_of))
            WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
            self.epics = [(each["name"], each["practice"], each["node_id"]) for each in whole.get("epics", [])]

        with it("should send the Stories epic as the Stories practice's, by no id"):
            expect(self.epics).to(equal([("Stories", "stories", "")]))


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

    # A move that changes a node's level holds it again as another type, an epic as a sub-epic, under that type's id;
    # the answer looked for a node of the old type at the new path, found none and answered no node changed, so the
    # Knowledge Graph kept the epic at its old path and its next edit named a node no tool finds (card c03d9fe96bb4).
    with context("an epic moved under another epic, a sub-epic now"):
        with before.all:
            project = BoardsProject({MAP_FILE: f"{FILES[MAP_FILE]}# (E) Keep Boards\n## (E) Save Boards\n### (S) Person --> Save Any Board\n"})
            moved = {"file": MAP_FILE, "read_path": "keep-boards", "parent": "show-boards"}
            self.changed = _viewed(project, [{"tool": "epic.move_under", "arguments": moved}])["edits"][0]["changed"]

        with it("should answer the sub-epic where the tree shows it now, by its new path and the id the graph holds it by"):
            expect([(each["entry"]["node"]["path"], each["entry"]["node"]["node_id"].split(":")[1]) for each in self.changed]).to(equal([("show-boards/keep-boards", "SubEpic")]))

    with context("a story's story test made"):
        with before.all:
            project = BoardsProject(_CLOSE_FILES)
            made = {"file": _CLOSE_SCENARIOS, "read_path": _CLOSE_STORY, "language": "python"}
            self.edit = _viewed(project, [{"tool": "story.make_story_test", "arguments": made}])["edits"][0]

        with it("should answer the story test file it made"):
            expect([node_id for _, node_id in _placed(self.edit["made"])]).to(equal([f"{_CLOSE_FOLDER}/close_any_board_story.test.py"]))

        with it("should answer no node changed, the story keeping its path and id"):
            expect(self.edit["changed"]).to(equal([]))

    # Moving a story's scenarios into another scenarios file lets go of the ids they were held by there and holds them
    # in the other file under new ones; an id let go of made the edit answer no node made (from the review of
    # 5fa4d5351c19).
    with context("a story's scenarios moved into another scenarios file"):
        with before.all:
            project = BoardsProject({**_CLOSE_FILES, SCENARIOS_FILE: FILES[SCENARIOS_FILE]})
            moved = {"file": _CLOSE_SCENARIOS, "read_path": _CLOSE_STORY, "into": SCENARIOS_FILE}
            self.edit = _viewed(project, [{"tool": "story.move_scenarios_to", "arguments": moved}])["edits"][0]

        with it("should answer the scenario it holds in the file it went into, under the story"):
            expect([(each["under"], each["entry"]["node"]["node_id"].rsplit(":", 1)[-1]) for each in self.edit["made"]]).to(equal([("stories:Story:.context/story-map.md:Close Any Board", "Close a board")]))

    # A later edit of the batch read the moved scenario's step again, and the step's node let go of, with none above it,
    # was answered at 'step-1' under the scenario (from the review of 223081c30dc0).
    with context("a story's scenarios moved into another scenarios file, a step of theirs renamed in the same batch"):
        with before.all:
            project = BoardsProject({**_CLOSE_FILES, SCENARIOS_FILE: FILES[SCENARIOS_FILE]})
            moved = {"file": _CLOSE_SCENARIOS, "read_path": _CLOSE_STORY, "into": SCENARIOS_FILE}
            renamed = {"file": SCENARIOS_FILE, "read_path": f"{_CLOSE_STORY}/close-a-board/step-1", "name": "the Person shuts the board"}
            self.edit = _viewed(project, [{"tool": "story.move_scenarios_to", "arguments": moved}, {"tool": "step.rename", "arguments": renamed}])["edits"][0]

        with it("should answer each step under the scenario it made at its path under the scenario"):
            expect([step["node"]["path"] for each in self.edit["made"] for step in each["entry"]["children"]]).to(equal([f"{_CLOSE_STORY}/close-a-board/step-1", f"{_CLOSE_STORY}/close-a-board/step-2"]))

    with context("a story renamed that moves its story test with it"):
        with before.all:
            project = BoardsProject(_CLOSE_FILES)
            _viewed(project, [{"tool": "story.make_story_test", "arguments": {"file": _CLOSE_SCENARIOS, "read_path": _CLOSE_STORY, "language": "python"}}])
            renamed = {"file": MAP_FILE, "read_path": _CLOSE_STORY, "name": "Close Every Board"}
            self.edit = _viewed(project, [{"tool": "story.rename", "arguments": renamed}])["edits"][0]

        with it("should answer the story it renamed, by its new path and id"):
            expect(_placed(self.edit["changed"])).to(equal([("show-boards/open-boards/close-every-board", "Close Every Board")]))

    # An increment renamed kept the node the graph held and its id of the old name, so the edit answered no node
    # changed and the Node Editor's second rename named the old path (card 2b405f75ff60, GitHub #272).
    with context("an increment renamed twice"):
        with before.all:
            sliced = {**FILES, ".context/thin-slice.md": "# Thin slicing\n\n## Increments\n\n### Increment 1: Walking Skeleton\n\n**Stories in this increment:**\n\n- *Open Any Board*\n"}
            project = BoardsProject(sliced, toolsets=("cdd_guidance.practices.stories.model.story_map:Increment",))
            self.first = _viewed(project, [{"tool": "increment.rename", "arguments": {"file": MAP_FILE, "read_path": "increments/walking-skeleton", "name": "First Release"}}])
            self.second = _viewed(project, [{"tool": "increment.rename", "arguments": {"file": MAP_FILE, "read_path": "increments/first-release", "name": "Second Release"}}])

        with it("should answer the increment where the tree shows it now, by its new path and id"):
            expect(_placed(self.first["edits"][0]["changed"])).to(equal([("increments/first-release", "First Release")]))

        with it("should answer the increment by its new id"):
            expect(self.first["answer"]["node_id"].rsplit(":", 1)[-1]).to(equal("First Release"))

        with it("should take the second rename by the path the first answered"):
            expect([self.second["failed"], _placed(self.second["edits"][0]["changed"])]).to(equal([False, [("increments/second-release", "Second Release")]]))

    with context("a sub-epic renamed"):
        with before.all:
            project = BoardsProject(TWO_STORIES)
            self.edit = _viewed(project, [{"tool": "epic.rename", "arguments": {"file": MAP_FILE, "read_path": "show-boards/open-boards", "name": "Open All Boards"}}])["edits"][0]

        with it("should answer the sub-epic where the tree shows it now, by its new path and id"):
            expect(_placed(self.edit["changed"])).to(equal([("show-boards/open-all-boards", "Open All Boards")]))

    # The node a view draws a changed entry for in place of its own, its entries below left to be read when it is
    # opened, is never the parent of a node an edit made, which the made entry is drawn under.
    with context("a story made under its sub-epic"):
        with before.all:
            project = BoardsProject(_CLOSE_FILES)
            self.edit = _viewed(project, [{"tool": "epic.new_story", "arguments": {"file": MAP_FILE, "read_path": "show-boards/open-boards", "name": "Shut Any Board"}}])["edits"][0]

        with it("should answer the story it made"):
            expect([node_id for _, node_id in _placed(self.edit["made"])]).to(equal(["Shut Any Board"]))

        with it("should answer no node changed"):
            expect(self.edit["changed"]).to(equal([]))


# Review of card b0935af8c9d9: a node the graph holds at no path is answered by the change its edit kept, and fell back
# to the change log's last position, which names another chat's change once one is kept before the answer is sent.
with description("an And line chained onto a step, which the graph holds at no path, answered to the chat") as self:
    with context("another chat's change kept after it before its answer is sent"):
        with before.all:
            project = BoardsProject()
            unheld, reads = f"{STORY}/open-a-board/step-1/step-1", PracticeNodes.nodes_at_path
            with patch.object(PracticeNodes, "nodes_at_path", lambda nodes, path: [] if path == unheld else reads(nodes, path)), patch.object(ChangeLog, "last_position", property(lambda log: 99)):
                self.sent = _sent(project, "step.new_continuation", file=SCENARIOS_FILE, read_path=f"{STORY}/open-a-board/step-1", keyword="And", text="the board is new")
            self.kept = project.changes[-1].position

        with it("should tell the change its own edit kept"):
            expect(self.sent["told"]["not_held"][0].split(" is kept.")[0]).to(equal(f"Change {self.kept}"))
