"""The Knowledge Graph app's page as its server reaches the cdd server: the Bookshop the Stories practice's own edit specs
share (edited_bookshop.py), or files given in its place, served by the cdd server's toolsets for the chat that opened
the page, its session open, the story map active in markdown and drawio, and the Discovery and Specification stages
shown. Each edit is the call a pane's entry makes through its node's generated client; each read is the tree the
Knowledge Graph app draws of a practice (session.graph_trees, session.graph_branch).

Shared by the story tests of Edit Nodes In Practice Windows:
story_tests/interact-with-knowledge-graph-using-ui-components/edit-nodes-in-practice-windows/edit_nodes_in_practice_windows_story.test.md."""

from __future__ import annotations

import json
import time
from pathlib import Path
from unittest.mock import patch

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, SCENARIOS, SESSION, TOOLSETS
from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject

SESSION_NAME = "shop"
CHAT = "knowledge-graph-chat"
# The toolsets the cdd server serves beside the Bookshop's: the session's, the ticket's, whose board says which stage
# a session's ticket stands in, the stage its guidance selection shows before anyone chooses one, and DDD's, whose
# domain model of the shop holds the aggregate Cart.
DDD = "cdd_guidance.practices.ddd.model"
REPO = next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests").parent
SERVED_BESIDE = ("space.session.session:Session", "harness.guidance.session_stages:Stage", "space.kanban.ticket:Ticket", f"{DDD}.building_blocks:DomainClass", f"{DDD}.nodes:Aggregate", f"{DDD}.nodes:BoundedContext")
# The stage chips pressed on the guidance panel: Specification, which a session nobody chose stages for turns on beside
# the stage its ticket stands in, Discovery for the new shop, so the panes show the story map's nodes and the scenarios'.
SHOWN_STAGES = ("specification",)


class _ChatSentTo:
    """The chat that opened the page, faked where the session reaches it (Chat.load): each message it is sent, kept."""

    def __init__(self) -> None:
        self.sent: list[dict] = []

    def send(self, kind: str, text: str) -> None:
        self.sent.append({"kind": kind, **json.loads(text)})


class KnowledgeGraphPage:
    """The Bookshop served by the cdd server's toolsets, as the Knowledge Graph app's server reaches it, with its session
    open, the story map active in markdown and drawio, the Discovery and Specification stages shown, and the story map
    read once, as a page shows it before an edit. files, by their paths from the project's root, are the project in
    place of the Bookshop's own, such as its story map with a scenarios file of a story test's own."""

    def __init__(self, files: dict[str, str] | None = None) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        for file, text in {SESSION: json.dumps({"name": SESSION_NAME}), **(FILES if files is None else files)}.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        server = ProjectToolsets(project=self.root)
        server.start([ToolsetReference.parsed(text) for text in (*TOOLSETS, *SERVED_BESIDE)])
        self._host = McpHost(server)
        self.chat = _ChatSentTo()
        self.refused = ""
        self.answer: dict = {}
        self.paths: dict[tuple[str, ...], str] = {}
        self._chat_reached = patch("space.session.session_graph.Chat.load", return_value=self.chat)
        self._chat_reached.start()
        self.answered("sessions.switch", name=SESSION_NAME, create=True)
        for format in ("markdown", "drawio"):
            self.answered("fidelity.choose_format", session=SESSION, practice="stories", fidelity="story_map", format=format, is_chosen=True)
        # The panes show the story map's and the scenarios' stages, chosen on the guidance panel's stage chips: a session
        # nobody chose stages for shows only the stage its ticket stands in, Discovery for the new shop, with no scenarios.
        for stage in SHOWN_STAGES:
            self.answered("session-stage.enable", session=SESSION_NAME, stage=stage, is_enabled=True)
        self.story_editor()
        self.tree()

    def keep_story_tests_in(self, *languages: str) -> None:
        """Choose each language for the session's story tests, as the guidance panel's format toggle does, so an edit
        writes every story test of the shop in it."""
        for language in languages:
            self.answered("fidelity.choose_format", session=SESSION, practice="stories", fidelity="acceptance_tests", format=language, is_chosen=True)

    def leave(self) -> None:
        self._chat_reached.stop()

    def answered(self, tool: str, **arguments: object):
        """What the cdd server answers tool for the chat as a view calls it, its writes after the answer made."""
        call = ToolCall(arguments, self.root, ToolRequest(ChatPointer(CHAT), tool, self._host, answers_a_chat=True, from_a_view=True))
        answer = self._host.answer_for_chat(call, None)
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return json.loads(json.dumps(answer, default=data_of))

    def edited(self, tool: str, read_path: str, file: str = MAP, **arguments: object):
        """An edit an entry of the tree makes through its node's generated client, and the tree read again after it, as
        the app reads it once the edit answers; the seconds both took. A refusal is kept (refused), as the page shows it.
        """
        started = time.perf_counter()
        try:
            self.answer = self.answered(tool, file=file, read_path=read_path, **arguments)
        except Exception as refused:  # noqa: BLE001 - the page shows any refusal (failures.failWith), so the steps read it
            self.refused = f"{type(refused).__name__}: {refused}"
        self.shown = self.tree()
        self.seconds = time.perf_counter() - started
        return self.answer

    def tree(self) -> list[tuple[str, ...]]:
        """Every entry of the Stories tree the Knowledge Graph app draws of the story map and the scenarios file, each
        opened, by the names from its root down to it, in the order drawn."""
        return self.tree_of("stories", MAP, SCENARIOS)

    def tree_of(self, practice: str, *paths: str) -> list[tuple[str, ...]]:
        """Every entry of practice's tree the Knowledge Graph app draws, each opened, by the names from its root down to
        it, in the order drawn; the path its tools name each by is kept (path_of). The session answers the trees whole,
        so paths, the files the example writes, name what the tree holds only by what the project holds."""
        trees = self.answered("session.graph_trees", session=SESSION_NAME)["trees"]
        shown, closed = [], [(entry, ()) for entry in trees if entry["node"]["practice"] == practice]
        while closed:
            entry, above = closed.pop(0)
            if entry["children_left_out"]:
                entry = self.answered("session.graph_branch", session=SESSION_NAME, node_id=entry["node"]["node_id"])
            named = (*above, entry["node"]["name"])
            shown.append(named)
            self.paths[named] = entry["node"]["path"]
            closed[0:0] = [(child, named) for child in entry["children"]]
        return shown

    def path_of(self, *named: str) -> str:
        """The path the tools name the entry drawn last under the names named by, from its root down, as the page keeps
        it for the node pressed (PressedNode.node.path)."""
        return next(path for names, path in self.paths.items() if names[-len(named):] == named)

    def under(self, name: str, shown: list[tuple[str, ...]] | None = None) -> list[str]:
        """The names of the entries the tree, read after the last edit or as shown, draws right under the entry called
        name."""
        return [each[-1] for each in (self.shown if shown is None else shown) if len(each) > 1 and each[-2] == name]

    def names(self) -> list[str]:
        """The name of every entry the tree, read after the last edit, draws."""
        return [shown[-1] for shown in self.shown]

    def story_editor(self) -> str:
        """What the Story Editor reads of the story map, as it reads it every two seconds."""
        return json.dumps(self.answered("story-map.show", file=MAP))

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def edited_by_hand(self, file: str, old: str, new: str) -> None:
        """file with old replaced by new, as another editor saves it."""
        (self.root / file).write_text(self.text(file).replace(old, new), encoding="utf-8")
