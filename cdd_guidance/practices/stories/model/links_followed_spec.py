"""A link from another practice's file to a story map's node, kept naming the node when a Stories tool renames or moves
it: a UX map's ux.json links a story, its scenario and the When→Then pair of two of its steps by path, and each edit rewrites the links to
the paths it changed in the same change, and a link's label where it names a renamed node by its old name."""

import json
import re
from pathlib import Path

from expects import equal, expect
from mamba import after, before, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest  # noqa: E402
from harness.graph.graph_reads import GraphReads  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402

TOOLSETS = (
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
    "space.session.sessions:Sessions",
)
MAP_FILE = ".context/story-map.md"
SCENARIOS_FILE = "story_tests/sell-books/browse-books/browse_books_story.test.md"
UX_FILE = "ux/ux.json"
STORY = "sell-books/browse-books/browse-book-list"
SCENARIO = f"{STORY}/list-every-book"
OTHER_STORY = "sell-books/browse-books/find-book"
STORY_MAP = """# (E) Sell Books

## (E) Browse Books

### (S) Customer --> Browse Book List

### (S) Customer --> Find Book
"""
SCENARIOS = """# Sub-epic: Browse Books

## Story: Browse Book List

### Scenario: List every book

*Given* the **shelf** holds two books
*And* the shelf is lit
*When* the **Customer** opens the book list
*Then* the list shows two books
"""


class LinkedProject:
    """A throwaway project with a story map, the scenarios file of its Browse Book List story, and a UX map whose screen
    links that story, its scenario and the Find Book story, and whose interaction pairs the scenario's When and Then,
    each by path."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "shop"
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": "shop"}), encoding="utf-8")
        self.write(MAP_FILE, STORY_MAP)
        self.write(SCENARIOS_FILE, SCENARIOS)
        self.write(UX_FILE, json.dumps({"name": "shop", "screens": [{
            "type": "Screen", "name": "Book list", "slug": "book-list", "regions": [],
            "shows": [f"[Browse Book List](#{STORY})", f"[Find Book](#{OTHER_STORY})"],
            "shows_scenarios": [f"[Browse Book List › List every book](#{SCENARIO})"],
            "interactions": [{"type": "Interaction", "name": "open the list", "pair": {
                "when": f"[Browse Book List › List every book › the **Customer** opens the book list](#{SCENARIO}/step-2)",
                "thens": [f"[Browse Book List › List every book › the list shows two books](#{SCENARIO}/step-3)"]}}],
        }, {
            "type": "Screen", "name": "Shelf", "slug": "shelf", "regions": [],
            "shows_scenarios": [f"[Shelf › Every book listed](#{SCENARIO})"],
        }]}, indent=2))
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": "shop", "create": True})

    def write(self, file: str, text: str) -> None:
        target = self.root / file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def call(self, tool: str, **arguments):
        """tool called with arguments while it is answered, as the cdd server answers every call (``McpHost``)."""
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool))
        with CALLS_BEING_ANSWERED.answering(call):
            return self.server.answer(tool, call)

    @property
    def links(self) -> list[str]:
        """The path each link of the UX map names, in the order it writes them."""
        return re.findall(r"\]\(#([^)]*)\)", (self.root / UX_FILE).read_text(encoding="utf-8"))

    @property
    def labels(self) -> list[str]:
        """The label each link of the UX map gives the node it names, in the order it writes them, as the file reads."""
        return re.findall(r"\[([^\[\]]*)\]\(#", json.dumps(json.loads((self.root / UX_FILE).read_text(encoding="utf-8")), ensure_ascii=False))

    @property
    def session_graph(self):
        return ToolCall({}, self.root).session.session_graph

    def opened_as_saved(self) -> None:
        """Have the session's graph saved and opened again from its saved file, as a restarted cdd server holds it:
        every node a plain node with the facts it was saved with."""
        self.call("story-map.show", file=MAP_FILE)
        self.session_graph.graph.reads.save_whole()
        self.session_graph.forget()
        self.call("story-map.show", file=MAP_FILE)

    def ux_facts(self, node_type: str) -> list:
        """The facts of each UX node of node_type the session's graph holds that name a link."""
        in_graph = self.session_graph.graph.practices.named("ux").reading.in_graph
        return [{fact: value for fact, value in node.facts.items() if "](#" in str(value)} for node in in_graph.nodes(node_type)]

    @property
    def pair(self) -> dict:
        """The path each link of the interaction's When→Then pair names, as the UX map writes it; empty when it carries out
        none."""
        written = json.loads((self.root / UX_FILE).read_text(encoding="utf-8"))["screens"][0]["interactions"][0].get("pair")
        if not written:
            return {}
        path = lambda link: re.search(r"\]\(#([^)]*)\)", link).group(1)
        return {"when": path(written["when"]), "thens": [path(then) for then in written["thens"]]}

    def step_text(self, path: str, shown) -> str:
        """The words of the step at path, as the knowledge graph of the map shown from a file holds it."""
        return shown.opened._practice.reading.in_graph.node_at_path(path).get_fact("text")

with description("a link from a UX map to a story map's node") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with description("that a Stories tool renames the story it names on the story map"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.project = LinkedProject()
            self.project.call("story-map.show", file=MAP_FILE)
            self.project.call("story.rename", file=MAP_FILE, read_path=STORY, name="List Books")
            self.renamed = "sell-books/browse-books/list-books"

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should name the story's new path"):
            expect(self.project.links[0]).to(equal(self.renamed))

        with it("should name the scenario under it at its new path, though the story map does not write the scenario"):
            expect(self.project.links[2]).to(equal(f"{self.renamed}/list-every-book"))

        with it("should name each step under it at its new path"):
            expect(self.project.links[3:5]).to(equal([f"{self.renamed}/list-every-book/step-2", f"{self.renamed}/list-every-book/step-3"]))

        with it("should leave a link to a story the rename did not move as it was"):
            expect(self.project.links[1]).to(equal(OTHER_STORY))

        # Card f335ce15e077: a rename rewrote each link's path and left its label on the old name.
        with it("should give each link that labels the story by its old name the story's new name"):
            expect(self.project.labels[:3]).to(equal(["List Books", "Find Book", "List Books › List every book"]))

        with it("should give each step's link the story's new name in its label"):
            expect(self.project.labels[3:5]).to(equal(["List Books › List every book › the **Customer** opens the book list",
                                                       "List Books › List every book › the list shows two books"]))

    # Card eaf2eba72906: about 60 scenario links of the canvas's ux.json named old paths; a scenario renamed through its
    # tool carries them.
    with description("that a Stories tool renames the scenario it names"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=SCENARIOS_FILE)
            self.project.call("scenario.rename", file=SCENARIOS_FILE, read_path=SCENARIO, name="List all books")

        with it("should name the scenario's new path"):
            expect(self.project.links[2]).to(equal(f"{STORY}/list-all-books"))

        with it("should name each step under it at its new path"):
            expect(self.project.links[3:5]).to(equal([f"{STORY}/list-all-books/step-2", f"{STORY}/list-all-books/step-3"]))

        with it("should give the link that labels the scenario by its old name the scenario's new name"):
            expect(self.project.labels[2]).to(equal("Browse Book List › List all books"))

        with it("should give each step's link the scenario's new name in its label"):
            expect(self.project.labels[3:5]).to(equal(["Browse Book List › List all books › the **Customer** opens the book list",
                                                       "Browse Book List › List all books › the list shows two books"]))

        with it("should leave a label that does not name the scenario by its old name as it was"):
            expect(self.project.labels[5]).to(equal("Shelf › Every book listed"))

    with description("whose scenario a Stories tool moves to another story"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("scenario.move_under", file=SCENARIOS_FILE, read_path=SCENARIO, parent={"file": MAP_FILE, "read_path": OTHER_STORY})

        with it("should name the scenario, and each step under it, at its new path"):
            moved = f"{OTHER_STORY}/list-every-book"
            expect(self.project.links[2:5]).to(equal([moved, f"{moved}/step-2", f"{moved}/step-3"]))

        with it("should name in its label the story that holds the scenario now"):
            expect(self.project.labels[2:4]).to(equal(["Find Book › List every book", "Find Book › List every book › the **Customer** opens the book list"]))

    with description("that a Stories tool rewords the step it names"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=SCENARIOS_FILE)
            self.project.call("step.rename", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-2", name="the **Customer** opens the shelf")

        with it("should give the link that labels the step by its old words the step's new words"):
            expect(self.project.labels[3]).to(equal("Browse Book List › List every book › the **Customer** opens the shelf"))

        with it("should leave the label of a step it did not reword as it was"):
            expect(self.project.labels[4]).to(equal("Browse Book List › List every book › the list shows two books"))

    with description("that a Stories tool moves a step before the step it names"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=SCENARIOS_FILE)
            # The When moved above the Given keeps its Then, so the pair still holds once the links follow the steps.
            self.project.call("step.move_before", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-2", other={"file": SCENARIOS_FILE, "read_path": f"{SCENARIO}/step-1"})
            self.shown = self.project.call("story-map.show", file=SCENARIOS_FILE)

        with it("should name each step at the place it moved to"):
            expect(self.project.links[3:5]).to(equal([f"{SCENARIO}/step-1", f"{SCENARIO}/step-3"]))

        with it("should name the step it named before the move, at its new place"):
            expect(self.project.step_text(self.project.links[3], self.shown)).to(equal("the **Customer** opens the book list"))

    # Card beee8389496c: each replayed move read the UX map and every file linked with it again in a worker, minutes on
    # a real project, though the graph's nodes already joined the moved nodes.
    with description("that a Stories tool renames the story it names, on a graph opened from its saved file"):
        with before.all:
            self.project = LinkedProject()
            self.project.opened_as_saved()
            # A graph opened from its saved file reads the story's own files the first time a tool names the story.
            self.project.session_graph.graph.reads.open_path("stories", STORY)
            self.refreshed = []
            refresh = GraphReads.refresh
            GraphReads.refresh = lambda reads, paths, checks=True: (self.refreshed.append(paths), refresh(reads, paths, checks))[1]
            try:
                self.project.call("story.rename", file=MAP_FILE, read_path=STORY, name="List Books")
            finally:
                GraphReads.refresh = refresh
            self.renamed = "sell-books/browse-books/list-books"

        with it("should read no file again"):
            expect(self.refreshed).to(equal([]))

        with it("should have the graph's screen name the story's new path"):
            expect(self.project.ux_facts("Screen")[0]["shows"][0]).to(equal(f"[List Books](#{self.renamed})"))

        with it("should have the graph's interaction name its steps at their new paths"):
            expect(self.project.ux_facts("Interaction")[0]["pair"]["when"]).to(equal(f"[List Books › List every book › the **Customer** opens the book list](#{self.renamed}/list-every-book/step-2)"))

    # Issue #256: a story rename saved the story map, then read each file linking a node it moved through the text the
    # graph kept of it, and a file changed outside since the graph read it, whose text the graph had never kept, refused
    # the read as a hand edit of the whole file: the rename was told to wait in the change log though the story map
    # already held it.
    with description("that a Stories tool renames the story it names, once the UX map was changed outside since the graph read it"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=MAP_FILE)
            graph = self.project.session_graph.graph
            graph.reads.refresh([str(self.project.root / UX_FILE)], checks=False)
            ux = self.project.root / UX_FILE
            ux.write_text(ux.read_text(encoding="utf-8").replace('"name": "Shelf"', '"name": "Shelves"'), encoding="utf-8")
            # The server holds none of the text the graph read the UX map from, as a server holds none of a file whose
            # nodes it took from the graph's saved file, which is how the scenarios file of the issue stood.
            graph.files_waiting._read.clear()
            try:
                self.project.call("story.rename", file=MAP_FILE, read_path=STORY, name="List Books")
                self.failure = ""
            except Exception as failed:  # noqa: BLE001 - the spec names whatever the rename raised
                self.failure = f"{type(failed).__name__}: {failed}"
            self.renamed = "sell-books/browse-books/list-books"

        with it("should rename the story without telling a hand edit"):
            expect(self.failure).to(equal(""))

        with it("should name the story's new path in the UX map"):
            expect(self.project.links[0]).to(equal(self.renamed))

        with it("should keep what was changed in the UX map outside the graph"):
            expect([screen["name"] for screen in json.loads((self.project.root / UX_FILE).read_text(encoding="utf-8"))["screens"]]).to(equal(["Book list", "Shelves"]))

    # Theme 5: a Then added under a When, or taken off it, changed which Thens the When has, and no Stories tool paired
    # the interaction again, so every later pair set and render met a pair that left out a Then.
    with description("that a Stories tool adds a Then to the scenario whose When it pairs"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=SCENARIOS_FILE)
            self.project.call("scenario.new_step", file=SCENARIOS_FILE, read_path=SCENARIO, step_type="then", text="the list is sorted by title")

        with it("should pair the When with the new Then too"):
            expect(self.project.pair).to(equal({"when": f"{SCENARIO}/step-2", "thens": [f"{SCENARIO}/step-3", f"{SCENARIO}/step-3/step-1"]}))

        with it("should keep the graph's interaction whole"):
            expect([node.get_fact("step_pair_broken") for node in self.project.session_graph.graph.practices.named("ux").reading.in_graph.nodes("Interaction")]).to(equal([""]))

    with description("that a Stories tool chains an And onto the Then it pairs"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=SCENARIOS_FILE)
            self.project.call("step.new_continuation", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-3", keyword="and", text="the list is sorted by title")

        with it("should pair the When with the And under its Then too"):
            expect(self.project.pair).to(equal({"when": f"{SCENARIO}/step-2", "thens": [f"{SCENARIO}/step-3", f"{SCENARIO}/step-3/step-1"]}))

    with description("that a Stories tool removes the only Then of the When it pairs"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=SCENARIOS_FILE)
            self.project.call("step.remove", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-3")

        with it("should leave the interaction carrying out no pair, since a When with no Then pairs nothing"):
            expect(self.project.pair).to(equal({}))

        with it("should leave the graph's interaction linked to no step"):
            interaction = self.project.session_graph.graph.practices.named("ux").reading.in_graph.nodes("Interaction")[0]
            expect([edge.kind for edge in interaction.practice.reading.in_graph.edge_index.leaving(interaction) if edge.kind in ("when", "thens")]).to(equal([]))

    with description("that a Stories tool removes the Given before the When and Then it pairs"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=SCENARIOS_FILE)
            self.project.call("step.remove", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-1")

        with it("should pair the When and the Then at the places they moved up to"):
            expect(self.project.pair).to(equal({"when": f"{SCENARIO}/step-1", "thens": [f"{SCENARIO}/step-2"]}))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
