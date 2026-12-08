"""A link from another practice's file to a story map's node, kept naming the node when a Stories tool renames or moves
it: a UX map's ux.json links a story, its scenario and two of its steps by path, and each edit rewrites the links to
the paths it changed in the same change."""

import json
import re
from pathlib import Path

from expects import equal, expect
from mamba import before, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

TOOLSETS = (
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "space.session.sessions:Sessions",
)
MAP_FILE = ".context/story-map.md"
SCENARIOS_FILE = "story_tests/sell-books/browse-books/browse_books_story.test.md"
UX_FILE = "ux/ux.json"
DRAWING_FILE = ".context/story-map.drawio"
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
    links that story, its scenario, its When and its Then, and the Find Book story, each by path."""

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
            "story_keys": [f"[Browse Book List](#{STORY})", f"[Find Book](#{OTHER_STORY})"],
            "scenario_keys": [f"[Browse Book List › List every book](#{SCENARIO})"],
            "step_keys": [f"[Browse Book List › List every book › step 2](#{SCENARIO}/step-2)", f"[Browse Book List › List every book › step 3](#{SCENARIO}/step-3)"],
        }]}, indent=2, ensure_ascii=False))
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": "shop", "create": True})

    def write(self, file: str, text: str) -> None:
        target = self.root / file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def call(self, tool: str, **arguments):
        return self.server.invoke(tool, arguments)

    @property
    def links(self) -> list[str]:
        """The path each link of the UX map names, in the order it writes them."""
        return re.findall(r"\]\(#([^)]*)\)", (self.root / UX_FILE).read_text(encoding="utf-8"))

    def drawn_place(self, cell_id: str) -> tuple:
        """Where the cell cell_id stands in the drawing beside the story map, as its x and y; none for no such cell."""
        found = re.search(rf'id="{re.escape(cell_id)}"[^>]*>\s*<mxGeometry x="([^"]+)" y="([^"]+)"', (self.root / DRAWING_FILE).read_text(encoding="utf-8"))
        return (found.group(1), found.group(2)) if found else ()

    def step_text(self, path: str, shown) -> str:
        """The words of the step at path, as the knowledge graph of the map shown from a file holds it."""
        return shown.opened._stories.reading.in_graph.node_at_path(path).get_fact("text")

with description("a link from a UX map to a story map's node") as self:
    with description("that a Stories tool renames the story it names on the story map"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=MAP_FILE)
            self.project.call("story.rename", file=MAP_FILE, read_path=STORY, name="List Books")
            self.renamed = "sell-books/browse-books/list-books"

        with it("should name the story's new path"):
            expect(self.project.links[0]).to(equal(self.renamed))

        with it("should name the scenario under it at its new path, though the story map does not write the scenario"):
            expect(self.project.links[2]).to(equal(f"{self.renamed}/list-every-book"))

        with it("should name each step under it at its new path"):
            expect(self.project.links[3:]).to(equal([f"{self.renamed}/list-every-book/step-2", f"{self.renamed}/list-every-book/step-3"]))

        with it("should leave a link to a story the rename did not move as it was"):
            expect(self.project.links[1]).to(equal(OTHER_STORY))

    with description("that a Stories tool moves a step before the step it names"):
        with before.all:
            self.project = LinkedProject()
            self.project.call("story-map.show", file=SCENARIOS_FILE)
            self.project.call("step.move_before", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-3", other={"file": SCENARIOS_FILE, "read_path": f"{SCENARIO}/step-2"})
            self.shown = self.project.call("story-map.show", file=SCENARIOS_FILE)

        with it("should name each step at the place it moved to"):
            expect(self.project.links[3:]).to(equal([f"{SCENARIO}/step-3", f"{SCENARIO}/step-2"]))

        with it("should name the step it named before the move, at its new place"):
            expect(self.project.step_text(self.project.links[3], self.shown)).to(equal("the **Customer** opens the book list"))

    with description("that a Stories tool renames a story whose card a person placed in the drawing beside the story map"):
        with before.all:
            from cdd_guidance.practices.stories.model.drawio.nodes import DrawIOStoryMap
            from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap

            self.project = LinkedProject()
            drawing = DrawIOStoryMap().render(MarkdownStoryMap().parse(STORY_MAP))
            placed = re.sub(rf'(id="{STORY}"[^>]*>\s*<mxGeometry) x="[^"]+" y="[^"]+"', r'\g<1> x="745" y="845"', drawing)
            self.project.write(DRAWING_FILE, placed)
            self.project.call("story-map.show", file=MAP_FILE)
            self.project.call("story.rename", file=MAP_FILE, read_path=STORY, name="List Books")

        with it("should keep the card where the person placed it, under the story's new path"):
            expect(self.project.drawn_place("sell-books/browse-books/list-books")).to(equal(("745", "845")))
