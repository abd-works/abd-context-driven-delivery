from __future__ import annotations

import json
from pathlib import Path

from expects import contain, equal, expect

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.graph.saved_graph import GRAPH_FILE_NAME  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.sessions import SERVED_SESSIONS  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, background, but_, given, scenario, story, then, when  # noqa: E402,F401

# Epic: Save And Share Changes
# Orders: 0.15.4.5

SESSION = "read-map"
STORY_MAP = ".context/story-map.md"
STORY_MAP_TEXT = """# (E) Sell Books
## (E) Fill Cart
### (S) Shopper --> Add Book
### (S) Shopper --> Remove Book
"""
TOOLSETS = (
    "space.session.sessions:Sessions",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
)
# What the saved graph file is made to hold, by the outline's example: a save cut off part way, and one older code
# wrote in a shape this code no longer reads.
SAVED_GRAPHS = {
    "cut short": lambda text: text[: len(text) // 2],
    "older shape": lambda text: json.dumps({**json.loads(text), "version": 3}),
}


class MapProject:
    """A throwaway checkout holding the story map of Sell Books, with a session of its own, which a cdd server running in
    this process serves: started, stopped as a server stops (its sessions and graph let go of), and started again."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / SESSION
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        self.map_file.parent.mkdir(parents=True)
        self.map_file.write_text(STORY_MAP_TEXT, encoding="utf-8")
        self.server: ProjectToolsets | None = None

    @property
    def map_file(self) -> Path:
        return self.root / STORY_MAP

    @property
    def graph_file(self) -> Path:
        """Where the checkout's one graph is saved: ``.sessions/main`` of the checkout."""
        return self.root / ".sessions" / "main" / GRAPH_FILE_NAME

    @property
    def log(self) -> Path:
        return self.root / ".sessions" / SESSION / "session.log"

    def started(self) -> ProjectToolsets:
        """A cdd server started on the checkout, its session opened."""
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})
        return self.server

    def stopped(self) -> None:
        """Stop the server as a cdd server stops: every session it held let go of, and its graph with them."""
        SERVED_SESSIONS.forget_under(self.root)
        self.server = None

    def saved_and_stopped(self) -> None:
        """Show the map once, so the graph holds it, save the graph, and stop the server."""
        self.shown_stories()
        self.server.invoke("graph.save_json", {})
        self.stopped()

    def shown_stories(self) -> list[str]:
        """The names of the stories story-map.show answers, epic by epic."""
        shown = json.loads(json.dumps(self.server.invoke("story-map.show", {"file": STORY_MAP}), default=data_of))
        names, pending = [], list(shown["epics"])
        while pending:
            epic = pending.pop(0)
            names += [held["name"] for held in epic.get("stories", [])]
            pending += epic.get("epics", []) + epic.get("sub_epics", [])
        return names

    def graph_lines(self) -> list[str]:
        """The ``graph`` lines of the session's log, which say why the graph was opened again."""
        return [line for line in self.log.read_text(encoding="utf-8").splitlines() if " graph " in line] if self.log.is_file() else []


# Story: Read Saved Story Map From Current Graph
# Actor: Session Graph
# Kind: system
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("Read Saved Story Map From Current Graph"):
    with scenario("The story map shown after an edit holds what the edit saved"):
        with given("the session's story map holds the stories Add Book and Remove Book under Fill Cart"):
            self.project = MapProject()
            self.project.started()
        with and_("the story map has been shown once, so the session's graph holds it"):
            self.project.shown_stories()
        with when("the Agent renames the story Add Book to Add One Book"):
            # OpenedStoryMap.save_renamed -> SessionGraph.changed_in_place: the graph takes the edit on its nodes
            self.project.server.invoke("story.rename", {"file": STORY_MAP, "read_path": "sell-books/fill-cart/add-book", "name": "Add One Book"})
        with then("the story map shown next holds the stories Add One Book and Remove Book"):
            expect(self.project.shown_stories()).to(equal(["Add One Book", "Remove Book"]))
        with and_("the story map file names the story Add One Book"):
            expect(self.project.map_file.read_text(encoding="utf-8")).to(contain("### (S) Shopper --> Add One Book"))
    with scenario("A story map changed by hand since it was last shown is shown as it is now"):
        with given("the session's story map was shown holding the stories Add Book and Remove Book"):
            self.project = MapProject()
            self.project.started()
            self.project.shown_stories()
        with and_("a person has since renamed Remove Book to Return Book in the story map file by hand"):
            self.project.map_file.write_text(STORY_MAP_TEXT.replace("Remove Book", "Return Book"), encoding="utf-8")
        with when("the story map is shown again"):
            # SessionGraph.current -> GraphReads.current: each file read that changed since is read again
            self.shown = self.project.shown_stories()
        with then("the story map shown holds the stories Add Book and Return Book"):
            expect(self.shown).to(equal(["Add Book", "Return Book"]))
    with scenario("A story map changed since the graph was saved is shown as it is now after a restart"):
        with given("the session's graph was saved holding the stories Add Book and Remove Book"):
            self.project = MapProject()
            self.project.started()
            self.project.saved_and_stopped()
        with and_("the story map file was changed to name Add One Book in place of Add Book while no cdd server ran"):
            self.project.map_file.write_text(STORY_MAP_TEXT.replace("Add Book", "Add One Book"), encoding="utf-8")
        with when("a cdd server started on the checkout shows the story map"):
            # CheckoutGraph._graph_made -> GraphReads.open_names: held as saved, the story map newer than the save read again
            self.project.started()
            self.shown = self.project.shown_stories()
        with then("the story map shown holds the stories Add One Book and Remove Book"):
            expect(self.shown).to(equal(["Add One Book", "Remove Book"]))
    with scenario("With no graph saved the story map is read from its file"):
        with given("the session's story map holds the stories Add Book and Remove Book"):
            self.project = MapProject()
        with and_("no graph is saved for the checkout"):
            expect(self.project.graph_file.exists()).to(equal(False))
        with when("a cdd server started on the checkout shows the story map"):
            self.project.started()
            self.shown = self.project.shown_stories()
        with then("the story map shown holds the stories Add Book and Remove Book"):
            expect(self.shown).to(equal(["Add Book", "Remove Book"]))
        with and_("the session's log says nothing of the graph being opened again, since no save was dropped"):
            expect(self.project.graph_lines()).to(equal([]))
    with scenario("A saved graph that cannot be used is read again from the files and the session's log says why"):
        # examples: cut short, older shape
        # outline-examples: {"cut short": {"example": "cut short", "rationale": "A save cut off part way, which no JSON reader parses", "saved graph": "cut short part way through", "reason": "cannot be read"}, "older shape": {"example": "older shape", "rationale": "A save older code wrote, which this code no longer reads", "saved graph": "in shape 3, written by older code", "reason": "is in shape 3"}}
        with given("the session's graph was saved holding the stories Add Book and Remove Book"):
            self.projects = {example: MapProject() for example in SAVED_GRAPHS}
            for project in self.projects.values():
                project.started()
                project.saved_and_stopped()
        with and_("the saved graph file is {saved graph}"):
            for example, saved_graph in SAVED_GRAPHS.items():
                graph_file = self.projects[example].graph_file
                graph_file.write_text(saved_graph(graph_file.read_text(encoding="utf-8")), encoding="utf-8")
        with when("a cdd server started on the checkout shows the story map"):
            # CheckoutGraph._graph_made -> GraphReads.open_names answers why the save was dropped -> SessionLog.graph_rebuilt
            self.shown = {}
            for example, project in self.projects.items():
                project.started()
                self.shown[example] = project.shown_stories()
        with then("the story map shown holds the stories Add Book and Remove Book"):
            expect(self.shown).to(equal({example: ["Add Book", "Remove Book"] for example in SAVED_GRAPHS}))
        with and_("the session's log says the graph was opened again because the saved graph {reason}"):
            reasons = {"cut short": "cannot be read", "older shape": "is in shape 3"}
            for example, project in self.projects.items():
                expect("\n".join(project.graph_lines())).to(contain("opened the graph again") & contain(reasons[example]))
