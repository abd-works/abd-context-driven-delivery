"""The project the stories of the guidance page work in: the repository abd-cdd on its main session, and the session
graph-fixes of the sub-epic Lay Out Panes Under Guidance Panel, which works in a checkout of its own. Each checkout
draws a story map of its own, so what a graph holds says which session it is of.

Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md."""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.rules_code import RULES_OF_PRACTICES
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import ProjectToolsets
from space.repo.mock_repo import MockGit
from space.repo.repo import SERVED_CHECKOUTS
from space.session.files.working_copy_files import WORKING_COPY_FILES
from space.session.spec_support.throwaway_project import ThrowawayProject
from space.session.spec_support.guidance_presses import press_through
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue

REPO = "abd-cdd"
GRAPH_FIXES = "graph-fixes"
MAIN = "main"
KNOWLEDGE_GRAPH = "knowledge-graph"
STORY_MAP = ".context/story-map.md"
# The epic each session's story map draws, and the class its code holds.
EPICS = {MAIN: "Sell Books", GRAPH_FIXES: "Fix Graph"}
# The practices graph-fixes works on, of the five a session has.
PRACTICES_ON = {"stories": True, "clean_engineering": True, "ux": False, "ddd": False, "bdd": False}
# The session of the ticket checkout-flow, which stands in Discovery with Stories and DDD on, as a path from abd-cdd.
CHECKOUT_FLOW = ".sessions/checkout-flow/session.json"
CHECKOUT_FLOW_PRACTICES = {"stories": True, "ddd": True, "clean_engineering": False, "ux": False, "bdd": False}
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.session:Session",
    "harness.guidance.session_stages:SessionStage",
    "harness.guidance.practice:Practice",
    "harness.guidance.formats:Formats",
    "space.session.practices.rules_chosen:SessionRulesChosen",
    "space.session.practices.files_filter:FilesFilter",
    "harness.guidance.practice:Fidelity",
    "space.kanban.ticket:Ticket",
    "harness.panes.panes:PaneLayout",
    "harness.panes.panes:Pane",
    "harness.graph.graph:Graph",
    "harness.graph.pattern_overlays:PatternOverlays",
    "harness.graph.pattern_overlays:PatternOverlay",
)


def write_story_map(checkout: Path, session: str) -> None:
    """The story map of the session that works in checkout, with one epic no other session's map holds."""
    story_map = checkout / STORY_MAP
    story_map.parent.mkdir(parents=True, exist_ok=True)
    story_map.write_text(f"# (E) {EPICS[session]}\n\n## (E) Fill Cart\n\n### (S) Customer --> Add Book\n", encoding="utf-8")


def write_graph_fixes(repository: Path, worktree: Path) -> None:
    """The record of the session graph-fixes as the scenarios' example gives it: at the Specification stage, with
    Stories and Clean Engineering enabled, working in worktree."""
    folder = repository / ".sessions" / GRAPH_FIXES
    folder.mkdir(parents=True)
    practices = {key: {"enabled": is_on} for key, is_on in PRACTICES_ON.items()}
    record = {"name": GRAPH_FIXES, "title": GRAPH_FIXES, "branch": GRAPH_FIXES, "worktree": str(worktree), "practices": practices, "guidance": {"version": 41, "stages": ["specification"]}}
    (folder / "session.json").write_text(json.dumps(record), encoding="utf-8")
    (folder / "session.log").write_text("", encoding="utf-8")


def write_checkout_flow(repository: Path) -> None:
    """The record of the session checkout-flow, which works in repository itself, with only the stage Discovery chosen."""
    file = repository / CHECKOUT_FLOW
    file.parent.mkdir(parents=True)
    practices = {key: {"enabled": is_on} for key, is_on in CHECKOUT_FLOW_PRACTICES.items()}
    record = {"name": "checkout-flow", "title": "Checkout flow", "practices": practices, "guidance": {"version": 1, "stages": ["discovery"]}}
    file.write_text(json.dumps(record), encoding="utf-8")


class GuidancePageProject:
    """abd-cdd and graph-fixes' checkout beside it, with git held in memory, and the tools a page open on one of them
    calls, each call answered as the page is sent it."""

    def __init__(self) -> None:
        # The guidance's rule files and git's versions of them are listed once for the process, as the server lists them
        # before anyone waits on a graph, so the first page's first graph does not wait on git.
        RULES_OF_PRACTICES.read_ahead()
        self.project = ThrowawayProject(REPO)
        self.repository = self.project.root
        self.worktree = self.project.folder.resolve() / f"abd-c-{GRAPH_FIXES}"
        git = MockGit(self.repository)
        git.make_clone()
        git.add_worktree(GRAPH_FIXES, self.worktree)
        write_story_map(self.repository, MAIN)
        write_story_map(self.worktree, GRAPH_FIXES)
        write_graph_fixes(self.repository, self.worktree)
        # The toolsets that answer each checkout's calls, started at its first call and kept, as the server keeps them.
        self._served: dict[Path, ProjectToolsets] = {}

    def ask(self, checkout: Path, tool: str, arguments: dict | None = None):
        """What the page open on checkout is answered when it calls tool."""
        served = self._served.get(checkout)
        if served is None:
            served = self._served[checkout] = ProjectToolsets(project=checkout)
            served.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        # The cdd server answers a page's call as the call being answered (``McpHost.answer_for_chat``), so what differs
        # by session is that of the session the call names; its answer is read into JSON inside it, as the server does.
        call = ToolCall(arguments or {}, checkout, ToolRequest(tool=tool))
        # A page waits a moment for git's answer to be asked again; each ask here is a moment later.
        with patch("space.session.files.session_files.UNCOMMITTED_KEPT_SECONDS", 0), CALLS_BEING_ANSWERED.answering(call):
            return json.loads(json.dumps(served.answer(tool, call), default=data_of))

    def epics_shown(self, checkout: Path) -> list[str]:
        """The epics in the Stories tree the Knowledge Graph draws of checkout, under its Story Map area."""
        self.ask(checkout, "graph.load_practice_roots")
        trees = self.ask(checkout, "graph.explorer_trees", {"filter": {"practices": ["stories"]}})
        areas = [entry for tree in trees for entry in tree["children"] if entry["node"]["type"] == "Area"]
        return [entry["label"] for area in areas for entry in area["children"] if entry["node"]["type"] == "Epic"]

    def press(self, part: str, name: str) -> dict:
        """What a press on the stage, practice or format chip name leaves of checkout-flow's guidance selection, in the
        panel or on the chat bar: the same call from both, to the stage, practice or formats it changes, the session
        deciding whether a format is chosen alone."""
        return press_through(lambda tool, arguments: self.ask(self.repository, tool, arguments), "checkout-flow", part, name)

    def guidance(self) -> dict:
        """checkout-flow's guidance selection, as a page opened now reads it."""
        return self.ask(self.repository, "session.guidance_selection", {"session": "checkout-flow"})

    def guidance_after(self, drawn: dict) -> dict:
        """What the page's waiting read answers once checkout-flow's guidance selection is another than drawn."""
        return self.ask(self.repository, "session.guidance_selection_after", {"session": "checkout-flow", "version": drawn["version"], "changes_mark": drawn["changes_mark"]})

    def graph_filter(self) -> dict | None:
        """What checkout-flow's guidance selection narrows every view of the graph to, as the Knowledge Graph app reads it
        and sends it with its trees."""
        with patch.object(WORKING_COPY_FILES, "tracked_under", self._tracked_under):
            return self.ask(self.repository, "session.graph_filter", {"session": "checkout-flow"})

    def nodes_drawn(self) -> list[tuple[str, str]]:
        """The type and name of every node the Knowledge Graph app shows of checkout-flow with every row opened: the pane
        sends the graph the filter the session answers."""
        graph_filter = self.graph_filter()
        if graph_filter is None:
            return []
        wanted = {"practices": [practice["name"] for practice in self.guidance()["practices"] if practice["enabled"]], **graph_filter}
        if not wanted["practices"]:
            return []
        self.ask(self.repository, "graph.load_practice_roots")
        shown, closed = [], list(self.ask(self.repository, "graph.explorer_trees", {"filter": wanted}))
        while closed:
            entry = closed.pop(0)
            if entry["children_left_out"]:
                entry = self.ask(self.repository, "graph.explorer_branch", {"node_id": entry["node"]["node_id"], "filter": wanted})
            shown.append((entry["node"]["type"], entry["node"]["name"]))
            closed.extend(entry["children"])
        return shown

    def files_listed(self) -> list[str]:
        """The files the File Explorer lists of checkout-flow, by path: the list it asks for, and the files of it that
        it draws, are those the guidance selection says every pane shows."""
        files_shown = self.guidance()["files_shown"]
        with patch.object(WORKING_COPY_FILES, "tracked_under", self._tracked_under):
            if files_shown == "all":
                files = self.ask(self.repository, "session.all_files", {"session": "checkout-flow"})
            else:
                files = self.ask(self.repository, "ticket.files_under_workpath", {"ticket": "checkout-flow", "linked": []})
        return sorted(file["path"] for file in files if file["is_listed"] and (file["is_in_changes"] or files_shown != "changes"))

    def commit(self) -> None:
        """Every file of abd-cdd in a commit, so nothing has changed since it."""
        SERVED_CHECKOUTS.at(self.repository).working_tree.commit([str(self.repository)], "Everything so far", untracked=True)

    def write(self, path: str, text: str) -> None:
        """What a chat writes in abd-cdd."""
        file = self.repository / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8")

    def _tracked_under(self, folder: Path) -> list[str]:
        """The files git would list under folder, read from the disk, since git is held in memory here."""
        inside = (path.relative_to(folder) for path in Path(folder).rglob("*") if path.is_file())
        return sorted(path.as_posix() for path in inside if path.parts[0] not in (".git", ".sessions"))


def formats_chosen(guidance: dict) -> list[str]:
    """The formats whose chips are on, such as markdown."""
    return list(guidance["formats"]["enabled"])
