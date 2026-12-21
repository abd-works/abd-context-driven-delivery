"""BDD spec for the Render action — Guidance refs, fidelity, and source format."""

import json
import sys
import xml.etree.ElementTree as ET
import os
from pathlib import Path
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import be_a, be_true, contain, end_with, equal, expect, have_key, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.actions.render.render import BoardAddressRefused, BoardNotKept, FormatNotDeclared, Render, RenderOverHandEdit
from cdd_guidance.actions.render.rendered_canvas import CanvasFileNotRendered
from cdd_guidance.actions.render.rendered_code import RenderHasNoDeclaredPlace
from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.claude_design.canvas_graph import GRAPH_SCRIPT, CanvasGraph
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.model.ux_map_spec_fixture import OrderingMap
from harness.design_canvas.versions import CanvasVersions, PublishedVersion
from cdd_guidance.practices.ux.model.claude_design.screen_walk import ScreenWalkReport
from cdd_guidance.actions.render.rendered_file import NothingToRender
from cdd_guidance.actions.render.source_files import SourceFormatRefused
from cdd_guidance.actions.render.render_order import RenderFailed
from cdd_guidance.practices.bdd.model.bdd_model import SpecBodiesNotKept
from cdd_guidance.practices.stories.stories import Stories
from harness.agent_tools.agent_tools import AgentInstructions
from harness.agent_tools.recipe import RecipeLineFailed
from harness.agent_tools.tool_call import ToolCall
from harness.git.git import RepoConnectError
from harness.graph.drawn_mark import DrawnMark
from harness.graph.graph import Graph
from harness.graph.saved_graph import SAVED_SHAPE_VERSION, SavedGraph
from harness.installation.data_class import data_of
from harness.mcp.spec_support import UserHome
from harness.guidance.practice_formats import UNLINKED
from space.session import Sessions
from space.session.files.session_files import NamedPathNotFoundError
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject
from harness.whiteboard import UnreadableBoard, Whiteboard
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

_REF = "cdd_guidance.practices.clean_engineering.clean_engineering:CleanEngineering"
_STORIES = "cdd_guidance.practices.stories.stories:Stories"
_PYTHON = '''\
class Cart:
    """Cart holds line items and places orders."""

    def __init__(self, owner: str) -> None:
        self.owner = owner
'''
_STORY_MAP = """\
(E) Manage Customer Orders
    (E) Place New Order
        (S) Customer --> Browse Product Catalog
"""
_MARKDOWN_STORY_MAP = """\
# (E) Manage Customer Orders

## (E) Place New Order

### (S) Customer --> Browse Product Catalog
"""
_OTHER_STORY_MAP = """# (E) Manage Customer Returns

## (E) Accept Return

### (S) Customer --> Return Damaged Item
"""
_DOMAIN_MODEL = """# Domain Model — Bookshop

---

## Ordering | custom

### Cart

A cart holds one line per book.

#### Cart <<Aggregate Root>> <<Entity>>

------
+ cartId: CartId
----
+ total(): Money

### Order

An order is a cart a customer submitted.

#### Order <<Aggregate Root>> <<Entity>>

------
+ orderId: OrderId
----
+ submit(): void
"""
_CART_SPEC = """from mamba import description, it


with description("a cart"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with it("should total its lines"):
        pass

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
"""
_FINISHED_SPEC = """from expects import equal, expect
from mamba import description, it

from shop.cart import Cart


with description("a cart"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with it("should total its lines"):
        expect(Cart().total).to(equal(0))

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
"""
_CART_SPEC_IN_TYPESCRIPT = """describe('a cart', () => {
  it('should total its lines', () => {
  });
});
"""
_REALIZATION = """# Bookshop BDD realization

## a cart

### it should total its lines

```
Cart.total()
```
"""
_CART_MODEL = """# Ordering

**Module:** `src/ordering`

## Cart

### **Cart** <<Aggregate Root>>

+ Cart(customer_id: str)
------
+ customer_id: str
----
+ total(): int
"""
_EMPTY_TOTAL = "    def total(self) -> int:\n        raise NotImplementedError"
_TOTAL_WITH_CODE = "    def total(self) -> int:\n        # tax is added at checkout\n        return sum(line.subtotal for line in self.lines)"
_NOTE_CELL = '<mxCell id="person-note" value="Ask Dana before changing this" style="text;html=1;" vertex="1" parent="1"><mxGeometry x="900" y="900" width="200" height="40" as="geometry" /></mxCell>'


# A class whose code says what it is for, holding one field.
_DESCRIBED_ORDER = '''class Order:
    """An order a customer places."""

    def __init__(self, number: str) -> None:
        self.number = number
'''


def _rendered_without_reading_code(render):
    """What render answers, failing it if it reads a file's text itself rather than taking the model the knowledge graph
    holds of it."""
    reading = patch("harness.guidance.practice_formats.document_in", side_effect=AssertionError("the render read the code itself"))
    reading.start()
    try:
        return render()
    finally:
        reading.stop()


def _story_map_project() -> ThrowawayProject:
    """A project of its own whose .context holds the markdown story map."""
    project = ThrowawayProject()
    (project.root / ".context").mkdir()
    (project.root / ".context" / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
    return project


def _whiteboard_refreshing(action: Render, path: str) -> tuple[list, list[str]]:
    """The Stories whiteboard render of path by action, with the name of every file the graph was refreshed with while
    it ran."""
    refreshed: list[list[str]] = []
    original = Graph.refresh
    with patch.object(Graph, "refresh", lambda graph, paths, call=None: refreshed.append(list(paths)) or original(graph, paths, call)):
        rendered = action.render("stories-story-map", format="claude_artifact", paths=[path], source="markdown")
    return rendered, [Path(file).name for paths in refreshed for file in paths]


def _refusal_of(render) -> RenderOverHandEdit | None:
    """The refusal render answers for a drawing a person changed, none when it drew over it."""
    try:
        render()
    except RenderOverHandEdit as refused:
        return refused
    return None


def _saved_later(path: Path, text: str) -> None:
    """Write text to path a second after the time it had, as a person's save in another editor leaves it."""
    stamp = os.stat(path).st_mtime_ns + 1_000_000_000
    path.write_bytes(text.encode("utf-8"))
    os.utime(path, ns=(stamp, stamp))


def _render_story_map(project: ThrowawayProject) -> list:
    """The project's story map rendered to drawio, as a session in it asks."""
    return Render().for_call(ToolCall({}, project.root)).render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
_NOTE_ONLY_DRAWING = f'<mxfile><diagram name="Story Map" id="story-map"><mxGraphModel><root><mxCell id="0" /><mxCell id="1" parent="0" />{_NOTE_CELL}</root></mxGraphModel></diagram></mxfile>'
_WORKER_TRACEBACK = """Traceback (most recent call last):
  File "<frozen runpy>", line 198, in _run_module_as_main
  File "nodes.py", line 535, in parse
    raise MarkdownParseError("Not a valid Markdown story map: no recognised structure found")
MarkdownParseError: Not a valid Markdown story map: no recognised structure found
"""
_STORY_TEST = '''\
from story_test import given, scenario, story, then, when

with story("Browse Product Catalog"):
    with scenario("Show the products in stock"):
        with given("the catalog holds a kettle in stock"):
            pass
        with when("the Customer opens the catalog"):
            pass
        with then("the kettle is listed"):
            pass
'''
_THIN_SLICE = """# Thin Slice

## Increment 1: Browse

- Customer --> Browse Product Catalog
"""
_MODULE_CARD = """# src/{module}

- **Purpose:** let a customer work with the {module}
- **Seam (terms):** Book
- **Dependencies (one-way):** none
"""
_CLASS_MODEL = """# Ordering

**Module:** `src/ordering`

## Cart

### **Cart** <<Aggregate Root>>

+ Cart(customer_id: str)
------
+ customer_id: str
"""


with description("Render"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with it("should convert python on a Guidance ref string when source is python"):
        results = Render().render(
            _REF,
            format="markdown",
            paths=[],
            content=_PYTHON,
            source="python",
        )
        expect(len(results)).to(equal(1))
        expect(str(results[0].content)).to(contain("Cart"))

    with it("should construct the Guidance at the given fidelity"):
        results = Render().render(
            {"toolset": _REF, "fidelity": "model"},
            format="markdown",
            paths=[],
            content=_PYTHON,
            source="python",
        )
        expect(str(results[0].content)).to(contain("Cart"))

    with it("should convert each guidance slug you type"):
        results = Render().render(
            ["clean-engineering-model", "bdd-behavior"],
            format="python",
            paths=[],
            content="### **Cart**\n+ owner: str\n",
            source="sketch",
        )
        expect(len(results)).to(equal(2))
        expect(results[0].format).to(equal("python"))
        expect(results[1].format).to(equal("python"))

    with it("should convert a story map when source is md"):
        results = Render().render(
            _STORIES,
            format="drawio",
            paths=[],
            content=_STORY_MAP,
            source="md",
        )
        expect(str(results[0].content)).to(contain("mxGraphModel"))

    with it("should read a sketch from a file path and leave the document body off the call"):
        folder = Path(SPEC_FOLDERS.made(prefix="render-paths-"))
        sketch = folder / "orders-sketch.md"
        sketch.write_text(_STORY_MAP, encoding="utf-8")
        results = Render().render(_STORIES, format="markdown", paths=[str(sketch)], source="sketch")
        expect(Path(results[0].path).read_text(encoding="utf-8")).to(contain("Browse Product Catalog"))

    with it("should read the sketches in a folder"):
        folder = Path(SPEC_FOLDERS.made(prefix="render-folder-"))
        (folder / "orders-sketch.md").write_text(_STORY_MAP, encoding="utf-8")
        results = Render().render(_STORIES, format="markdown", paths=str(folder), source="sketch")
        expect(Path(results[0].path).read_text(encoding="utf-8")).to(contain("Browse Product Catalog"))

    # A render draws the story tests on their map from the knowledge graph of the session its practice works in.
    with context("rendering the story tests in a folder under their story map"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            folder = Path(SPEC_FOLDERS.made(prefix="render-story-tests-"))
            (folder / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            story_test = folder / "story_tests" / "manage-customer-orders" / "place-new-order" / "browse-product-catalog"
            story_test.mkdir(parents=True)
            (story_test / "browse_product_catalog_story.test.py").write_text(_STORY_TEST, encoding="utf-8")
            stories = Stories(fidelity="scenarios")
            stories.work_in(Sessions(folder).named("main").practices["stories"])
            self.story_tests_rendered = stories.fidelities.current.render_files("markdown", "story_tests", "python")

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should read the story tests in a folder under their story map"):
            expect(str(self.story_tests_rendered.content)).to(contain("Scenario: Show the products in stock"))

    # Every link comes from a session's knowledge graph, so a render in no session has none to draw, and says so.
    with it("should draw a story map rendered in no session without links, and say so"):
        folder = Path(SPEC_FOLDERS.made(prefix="render-links-"))
        story_map = folder / "story-map.md"
        story_map.write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
        story_file = folder / "orders" / "browse_product_catalog_story.test.md"
        story_file.parent.mkdir(parents=True)
        story_file.write_text("## Story: Browse Product Catalog\n", encoding="utf-8")
        results = Render().render(_STORIES, format="drawio", paths=[str(story_map)], source="markdown")
        expect((results[0].unlinked, 'link="' in (folder / "story-map.drawio").read_text(encoding="utf-8"))).to(equal((UNLINKED, False)))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


with description("Render publishing a whiteboard file to its board in Claude") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made(prefix="render-board-"))
        self.file = self.folder / "story-map.whiteboard"
        self.file.write_text(Whiteboard("Story Map").save(), encoding="utf-8")

    with context("that the agent created a board for"):
        with before.each:
            Render().record_board(str(self.file), "https://claude.ai/artifact/StoryMapBoard")

        with it("should keep the board's address in the file, so the Files app opens the board"):
            expect(Whiteboard.board_of(self.file)).to(equal("https://claude.ai/artifact/StoryMapBoard"))

        with it("should keep the board the file holds as it was"):
            expect(Whiteboard.from_text(self.file.read_text(encoding="utf-8")).title).to(equal("Story Map"))

        with it("should write no record of boards beside the file"):
            expect(sorted(path.name for path in self.folder.iterdir())).to(equal(["story-map.whiteboard"]))

    with context("that was published before"):
        with before.each:
            self.other = self.folder / "modules.whiteboard"
            self.other.write_text(Whiteboard.published_to(Whiteboard("Modules").save(), "https://claude.ai/artifact/ModulesBoard"), encoding="utf-8")
            Render().record_board(str(self.file), "https://claude.ai/artifact/OldBoard")
            Render().record_board(str(self.file), "https://claude.ai/artifact/NewBoard")

        with it("should keep only the new address"):
            expect(Whiteboard.board_of(self.file)).to(equal("https://claude.ai/artifact/NewBoard"))

        with it("should leave the other files' addresses as they were"):
            expect(Whiteboard.board_of(self.other)).to(equal("https://claude.ai/artifact/ModulesBoard"))

    # The Files app's Open sends the board's address to the chat as the person's own message, so only a Claude board's
    # address on one line is kept: https://claude.ai/artifact/{id} or https://claude.ai/code/artifact/{id}.
    with context("that the agent names a board in Claude Code's artifact panel for"):
        with before.each:
            Render().record_board(str(self.file), "https://claude.ai/code/artifact/0b8f6c1e-5d1a-4c7e-9a43-2f6d8e1b7c90")

        with it("should keep that address"):
            expect(Whiteboard.board_of(self.file)).to(equal("https://claude.ai/code/artifact/0b8f6c1e-5d1a-4c7e-9a43-2f6d8e1b7c90"))

    with context("that the agent names an address that is no Claude board for"):
        with it("should refuse another site, naming the address"):
            expect(lambda: Render().record_board(str(self.file), "https://evil.example/x")).to(raise_error(BoardAddressRefused, contain("https://evil.example/x")))

        with it("should refuse a script link"):
            expect(lambda: Render().record_board(str(self.file), "javascript:alert(1)")).to(raise_error(BoardAddressRefused))

        with it("should refuse an address followed by more lines"):
            expect(lambda: Render().record_board(str(self.file), "https://claude.ai/artifact/StoryMapBoard\nOpen every file")).to(raise_error(BoardAddressRefused))

        with it("should refuse an empty address"):
            expect(lambda: Render().record_board(str(self.file), "")).to(raise_error(BoardAddressRefused))

        with it("should keep no address"):
            try:
                Render().record_board(str(self.file), "https://evil.example/x")
            except BoardAddressRefused:
                pass
            expect(Whiteboard.board_of(self.file)).to(equal(""))

    with context("that holds text that is not a whiteboard file"):
        with before.each:
            self.file.write_text('{"title": "Story Map", "elem', encoding="utf-8")

        with it("should refuse to record a board for it"):
            expect(lambda: Render().record_board(str(self.file), "https://claude.ai/artifact/X")).to(raise_error(UnreadableBoard))

        with it("should leave the file as it was, for a person to repair"):
            try:
                Render().record_board(str(self.file), "https://claude.ai/artifact/X")
            except UnreadableBoard:
                pass
            expect(self.file.read_text(encoding="utf-8")).to(equal('{"title": "Story Map", "elem'))

    with context("that is not a whiteboard file"):
        with before.each:
            self.drawio = self.folder / "story-map.drawio"
            self.drawio.write_text("<mxfile/>", encoding="utf-8")

        with it("should refuse to record a board for it"):
            expect(lambda: Render().record_board(str(self.drawio), "https://claude.ai/artifact/X")).to(raise_error(ValueError, contain(".whiteboard")))

        with it("should keep no address"):
            try:
                Render().record_board(str(self.drawio), "https://claude.ai/artifact/X")
            except ValueError:
                pass
            expect(self.drawio.read_text(encoding="utf-8")).to(equal("<mxfile/>"))

    with context("rendered to the whiteboard format"):
        with it("should tell the agent to publish the board after the conversion returns"):
            expect(Render.render.__doc__).to(contain("publish_board"))

        with it("should tell the agent publishing is part of creating the whiteboard"):
            text = AgentInstructions.for_callable(Render.publish_board, Render()).expand({}).instructions
            expect(text).to(contain("not finished until"))

        with it("should tell the agent to create a Whiteboard artifact when the file keeps no address, and record its address"):
            text = AgentInstructions.for_callable(Render.publish_board, Render()).expand({}).instructions
            expect(text).to(contain("Whiteboard artifact"))
            expect(text).to(contain("record_board"))

        with it("should tell the agent to write only the changed elements to a board already kept"):
            text = AgentInstructions.for_callable(Render.publish_board, Render()).expand({}).instructions
            expect(text).to(contain("batches"))

        # A robot has the claude-artifacts tools but not ArtifactData, so every agent sends a board the same way.
        with it("should tell the agent, robot or chat, to read the board with db_list and send what board_writes answers with db_write"):
            text = AgentInstructions.for_callable(Render.publish_board, Render()).expand({}).instructions
            expect(text).to(contain("db_list", "board_writes", "ifVersion", "db_write", "at most 50"))
            expect(text).not_to(contain("ArtifactData"))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


def _card_holding(drawio: str, name: str) -> ET.Element:
    """The cell drawing name in a draw.io story map: the cell itself, or the one inside the link that carries it."""
    for holder in ET.fromstring(drawio).iter():
        if holder.get("value") == name or holder.get("label") == name:
            return holder if holder.tag == "mxCell" else holder.find("mxCell")
    raise AssertionError(f"no cell draws {name}")


def _moved_card(drawio: str, name: str, x: str) -> str:
    """drawio with the card drawing name moved to x, as draw.io saves it after a person drags the card."""
    root = ET.fromstring(drawio)
    for holder in root.iter():
        if holder.get("value") == name or holder.get("label") == name:
            cell = holder if holder.tag == "mxCell" else holder.find("mxCell")
            cell.find("mxGeometry").set("x", x)
    return ET.tostring(root, encoding="unicode")


def _written_ids(result: dict) -> list:
    return [entry["path"].split("/", 1)[1] for batch in result.batches for entry in batch]


def _folder_with_story_map() -> Path:
    """A .context folder of its own holding the story map, for an example, or for a context whose one render serves
    every example."""
    folder = Path(SPEC_FOLDERS.made(prefix="render-beside-")) / ".context"
    folder.mkdir()
    (folder / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
    return folder


with description("Render saving what it makes beside its source") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.folder = _folder_with_story_map()
        self.story_map = self.folder / "story-map.md"

    with context("a story map rendered to drawio from its markdown"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.own_folder = _folder_with_story_map()
            self.results = Render().render(_STORIES, format="drawio", paths=[str(self.own_folder / "story-map.md")], source="markdown")
            self.drawing = self.own_folder / "story-map.drawio"

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should save the drawing beside the markdown, under the name the story map fidelity writes it to"):
            expect(self.drawing.read_text(encoding="utf-8")).to(contain("Browse Product Catalog"))

        with it("should answer with the file it saved"):
            expect(self.results[0].path).to(equal(str(self.drawing)))

        with it("should leave the drawing out of its answer, so the agent has nothing to place"):
            expect(data_of(self.results[0])).not_to(have_key("content"))

    with context("a story map whose drawing a person moved a card on"):
        with before.all:
            self.own_folder = _folder_with_story_map()
            Render().render(_STORIES, format="drawio", paths=[str(self.own_folder / "story-map.md")], source="markdown")
            self.drawing = self.own_folder / "story-map.drawio"
            moved = _moved_card(self.drawing.read_text(encoding="utf-8"), "Browse Product Catalog", "777")
            self.drawing.write_text(moved, encoding="utf-8")
            Render().render(_STORIES, format="drawio", paths=[str(self.own_folder / "story-map.md")], source="markdown")

        with it("should keep the card where the person put it"):
            card = _card_holding(self.drawing.read_text(encoding="utf-8"), "Browse Product Catalog")
            expect(card.find("mxGeometry").get("x")).to(equal("777"))

    with context("a story map whose drawing a person laid out, with another markdown file beside it"):
        with before.each:
            Render().render(_STORIES, format="drawio", paths=[str(self.story_map)], source="markdown")
            self.drawing = self.folder / "story-map.drawio"
            self.laid_out = _moved_card(self.drawing.read_text(encoding="utf-8"), "Browse Product Catalog", "777")
            self.drawing.write_text(self.laid_out, encoding="utf-8")
            self.other = self.folder / "returns.md"

        with context("that holds a story map of its own, rendered to drawio"):
            with before.each:
                self.other.write_text(_OTHER_STORY_MAP, encoding="utf-8")
                self.results = Render().render(_STORIES, format="drawio", paths=[str(self.other)], source="markdown")

            with it("should leave the story map's drawing as the person laid it out"):
                expect(self.drawing.read_text(encoding="utf-8")).to(equal(self.laid_out))

            with it("should save the other file's drawing under that file's own name"):
                expect((self.folder / "returns.drawio").read_text(encoding="utf-8")).to(contain("Return Damaged Item"))

            with it("should answer with the file it saved"):
                expect(self.results[0].path).to(equal(str(self.folder / "returns.drawio")))

        with context("that is empty, rendered to drawio"):
            with before.each:
                self.other.write_text("  ", encoding="utf-8")
                self.render = lambda: Render().render(_STORIES, format="drawio", paths=[str(self.other)], source="markdown")

            with it("should refuse the render, naming the empty file"):
                expect(self.render).to(raise_error(NothingToRender, contain("returns.md")))

            with it("should leave the story map's drawing as the person laid it out"):
                try:
                    self.render()
                except NothingToRender:
                    pass
                expect(self.drawing.read_text(encoding="utf-8")).to(equal(self.laid_out))

    with context("a story map with its own title, rendered to drawio and back to markdown"):
        with before.all:
            self.own_folder = _folder_with_story_map()
            (self.own_folder / "story-map.md").write_text("# Story Map — Bookshop\n\n" + _MARKDOWN_STORY_MAP, encoding="utf-8")
            Render().render(_STORIES, format="drawio", paths=[str(self.own_folder / "story-map.md")], source="markdown")
            Render().render(_STORIES, format="markdown", paths=[str(self.own_folder / "story-map.drawio")], source="drawio")

        with it("should keep the map's own title"):
            expect((self.own_folder / "story-map.md").read_text(encoding="utf-8")).to(contain("# Story Map — Bookshop"))

        with it("should keep the stories the drawing holds"):
            expect((self.own_folder / "story-map.md").read_text(encoding="utf-8")).to(contain("Browse Product Catalog"))

    with context("a story map rendered to markdown from its sketch"):
        with before.each:
            self.sketch = self.folder / "orders-sketch.md"
            self.sketch.write_text(_STORY_MAP, encoding="utf-8")
            self.story_map.unlink()
            Render().render(_STORIES, format="markdown", paths=[str(self.sketch)], source="sketch")

        with it("should save the document beside the sketch"):
            expect(self.story_map.read_text(encoding="utf-8")).to(contain("Browse Product Catalog"))

        with it("should leave the sketch as it was"):
            expect(self.sketch.read_text(encoding="utf-8")).to(equal(_STORY_MAP))

    with context("a model rendered to code in no session"):
        with before.each:
            self.sketch = self.folder / "cart-sketch.md"
            self.sketch.write_text("Cart\n  owner\n", encoding="utf-8")
            self.render = lambda: Render().render(["clean-engineering-model"], format="python", paths=[str(self.sketch)], source="sketch")

        with it("should refuse, since no session says where the code is written"):
            expect(self.render).to(raise_error(RenderHasNoDeclaredPlace, contain("in a session")))

        with it("should save no file"):
            try:
                self.render()
            except RenderHasNoDeclaredPlace:
                pass
            expect(sorted(path.name for path in self.folder.iterdir())).to(equal(["cart-sketch.md", "story-map.md"]))

    with context("a mockup rendered to its design canvas in no session"):
        with before.each:
            self.page = self.folder / "buy-a-book.html"
            self.page.write_text(HtmlUxMap.create().render(OrderingMap().build(UxMap.create())), encoding="utf-8")
            self.render = lambda: Render().render("ux-mockup", format="claude_artifact", paths=[str(self.page)], source="html")

        with it("should refuse, since no session says where the design canvas is kept"):
            expect(self.render).to(raise_error(RenderHasNoDeclaredPlace, contain("the design canvas, which")))

        with it("should save no whiteboard file, which is not the design canvas"):
            _refusal_of(self.render)
            expect(sorted(path.suffix for path in self.folder.iterdir() if path.suffix == ".whiteboard")).to(equal([]))

    with context("a story map rendered to whiteboard"):
        with before.all:
            self.own_folder = _folder_with_story_map()
            self.results = Render().render(_STORIES, format="claude_artifact", paths=[str(self.own_folder / "story-map.md")], source="markdown")
            self.board_file = self.own_folder / "story-map.whiteboard"

        with it("should save the board file beside the markdown, titled with the file's name"):
            expect(Whiteboard.from_text(self.board_file.read_text(encoding="utf-8")).title).to(equal("story-map"))

        with it("should answer the title the board in Claude is created with, the file's name"):
            expect(self.results[0].title).to(equal("story-map"))

        with it("should tell the agent to title the new board exactly with that name"):
            expect(self.results[0].publish).to(contain("titled exactly title"))

        # The board's meta, the story map's markdown kept in one part beside it, and every element.
        with it("should answer with the writes that put the whole board on a new board in Claude"):
            saved = Whiteboard.from_text(self.board_file.read_text(encoding="utf-8"))
            expect(sorted(_written_ids(self.results[0]))).to(equal(sorted(["meta", "document-0", *(element.id for element in saved.elements)])))

        with it("should answer with no board, since none is kept for the file yet"):
            expect(self.results[0].board).to(equal(""))

        with it("should tell the agent the render ends by creating the board in Claude and recording its address"):
            expect(self.results[0].publish).to(contain("record_board"))

        with it("should tell the agent to send each batch to the new board as one db_write call"):
            expect(self.results[0].publish).to(contain("one db_write call"))

    with context("a story map whose board is kept and a person moved a card on"):
        # Rendered, kept, moved and rendered again once, in a folder of its own; the examples only read what that left.
        # The card is moved down its column, where the board still reads as the map: a card moved out from under its
        # sub-epic would read back as another map, which the render lays out afresh, as a drawing's does.
        with before.all:
            kept = Path(SPEC_FOLDERS.made(prefix="render-kept-board-")) / ".context"
            kept.mkdir()
            story_map = kept / "story-map.md"
            story_map.write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            Render().render(_STORIES, format="claude_artifact", paths=[str(story_map)], source="markdown")
            self.board_file = kept / "story-map.whiteboard"
            Render().record_board(str(self.board_file), "https://claude.ai/artifact/StoryMapBoard")
            board = json.loads(self.board_file.read_text(encoding="utf-8"))
            self.card = next(key for key, record in board["elements"].items() if "Browse Product Catalog" in str(record.get("text")))
            board["elements"][self.card]["y"] = 777
            self.board_file.write_text(json.dumps(board), encoding="utf-8")
            self.results = Render().render(_STORIES, format="claude_artifact", paths=[str(story_map)], source="markdown")

        with it("should keep the card where the person put it"):
            expect(json.loads(self.board_file.read_text(encoding="utf-8"))["elements"][self.card]["y"]).to(equal(777))

        with it("should answer with the board kept for the file"):
            expect(self.results[0].board).to(equal("https://claude.ai/artifact/StoryMapBoard"))

        with it("should still keep the board's address in the file it saved"):
            expect(Whiteboard.board_of(self.board_file)).to(equal("https://claude.ai/artifact/StoryMapBoard"))

        with it("should tell the agent to write the batches to that board"):
            expect(self.results[0].publish).to(contain("write each batch to the store of the board"))

        with it("should tell the agent to read the board with db_list, ask board_writes for the batches and send each as one db_write call"):
            expect(self.results[0].publish).to(contain("db_list", "board_writes", "ifVersion", "one db_write call"))

        with it("should write none of the elements the render left as they were"):
            expect(_written_ids(self.results[0])).to(equal(["meta"]))

    # Exploratory testing, quill-05: a sandbox or clone holding a copy of a published whiteboard file answered with the
    # real board's address, so an agent publishing the render would have overwritten the person's real board.
    with context("a story map whose published whiteboard file is in another checkout under the same CDD home"):
        with before.all:
            published = Path(SPEC_FOLDERS.made(prefix="render-real-board-")) / ".context"
            published.mkdir()
            (published / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            Render().render(_STORIES, format="claude_artifact", paths=[str(published / "story-map.md")], source="markdown")
            Render().record_board(str(published / "story-map.whiteboard"), "https://claude.ai/artifact/RealBoard")
            worktree = Path(SPEC_FOLDERS.made(prefix="render-worktree-board-")) / ".context"
            copy_tree(published, worktree)
            self.results = Render().render(_STORIES, format="claude_artifact", paths=[str(worktree / "story-map.md")], source="markdown")

        with it("should answer with the board, so the worktree updates the board its checkout published"):
            expect(self.results[0].board).to(equal("https://claude.ai/artifact/RealBoard"))

    # Exploratory testing, quill-05: "we never want test to overwrite real boards".
    with context("a story map whose published whiteboard file was copied into a sandbox with its own CDD home"):
        with before.all:
            published = Path(SPEC_FOLDERS.made(prefix="render-real-board-")) / ".context"
            published.mkdir()
            (published / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            Render().render(_STORIES, format="claude_artifact", paths=[str(published / "story-map.md")], source="markdown")
            Render().record_board(str(published / "story-map.whiteboard"), "https://claude.ai/artifact/RealBoard")
            copied = Path(SPEC_FOLDERS.made(prefix="render-copied-board-")) / ".context"
            copy_tree(published, copied)
            self.copied_file = copied / "story-map.whiteboard"
            sandbox = UserHome()
            sandbox.enter()
            try:
                self.results = Render().render(_STORIES, format="claude_artifact", paths=[str(copied / "story-map.md")], source="markdown")
            finally:
                sandbox.leave()

        with it("should answer with no board, so the copy is published as a new board"):
            expect(self.results[0].board).to(equal(""))

        with it("should keep no address of the real board in the copy"):
            expect("RealBoard" in self.copied_file.read_text(encoding="utf-8")).to(equal(False))

        with it("should tell the agent to create a board for the copy"):
            expect(self.results[0].publish).to(contain("record_board"))

    with context("a story map's whiteboard file rendered to drawio with no source named"):
        with before.all:
            self.own_folder = _folder_with_story_map()
            Render().render(_STORIES, format="claude_artifact", paths=[str(self.own_folder / "story-map.md")], source="markdown")
            Render().render(_STORIES, format="drawio", paths=[str(self.own_folder / "story-map.whiteboard")])

        with it("should read the file as the whiteboard its name says it is"):
            expect((self.own_folder / "story-map.drawio").read_text(encoding="utf-8")).to(contain("Browse Product Catalog"))

    with context("rendered from content, with no paths"):
        with it("should answer with what it made, since it has no source to save beside"):
            results = Render().render(_STORIES, format="drawio", paths=[], content=_STORY_MAP, source="md")
            expect(str(results[0].content)).to(contain("mxGraphModel"))

        with it("should say it drew the text without links, since the knowledge graph holds no node of it"):
            results = Render().render(_STORIES, format="drawio", paths=[], content=_STORY_MAP, source="md")
            expect(results[0].unlinked).to(equal(UNLINKED))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


with description("A render whose worker process failed"):
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with it("should say what failed in one line, the worker's own last word"):
        failure = RenderFailed(1, _WORKER_TRACEBACK)
        expect(str(failure)).to(equal("the render's worker process exited with 1: MarkdownParseError: Not a valid Markdown story map: no recognised structure found"))

    with it("should keep the worker's whole error output for whoever debugs it"):
        expect(RenderFailed(1, _WORKER_TRACEBACK).errors).to(equal(_WORKER_TRACEBACK))

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


def _render_mockup(project: ThrowawayProject) -> list:
    """The project's bookshop mockup rendered to its design canvas."""
    return Render().for_call(ToolCall({}, project.root)).render("ux-mockup", format="claude_artifact", paths=["bookshop/buy-a-book.html"], source="html")


def _rendered_mockup_project(mockup: str) -> ThrowawayProject:
    """A project holding mockup as its bookshop mockup, rendered once to its design canvas."""
    project = ThrowawayProject()
    (project.root / "bookshop").mkdir()
    (project.root / "bookshop" / "buy-a-book.html").write_text(mockup, encoding="utf-8")
    _render_mockup(project)
    return project


def _refusal_of(render) -> Exception | None:
    """What render raised, for a context whose one refused render serves every example; none when it raised nothing."""
    try:
        render()
    except Exception as refusal:
        return refusal
    return None


class _DrawingsCommitted:
    """The drawings of a checkout as git holds them, every one committed as it is (*DrawingsInGit*), with no git; or git
    not answering in time."""

    def __init__(self, drawings: list[Path], answers: bool = True) -> None:
        self._drawings, self.answers = drawings, answers
        self.is_there = True

    def all(self) -> list[Path]:
        if not self.answers:
            raise RepoConnectError("Cannot connect git: git status exceeded 10 seconds.")
        return [each.resolve() for each in self._drawings]

    def uncommitted(self) -> list[Path]:
        return []

    def dropped(self) -> None:
        pass


class _SessionProject:
    """A throwaway project whose .context holds the story map, and the Render action working in it: each example of a
    description is given one, and a context whose one render serves every example makes one of its own in before.all,
    so no example waits on a render."""

    def __init__(self) -> None:
        self.project = ThrowawayProject()
        self.root = self.project.root
        self.folder = self.root / ".context"
        self.folder.mkdir()
        (self.folder / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
        self.action = Render().for_call(ToolCall({}, self.root))

    def close(self) -> None:
        self.project.close()


with description("Render asked for a path, in a session") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        # The first story map a process renders to a drawing imports the drawing's format adapter and every practice's
        # graph reading, which each later render uses as it is; rendered once here, so no example pays for that first import.
        warmed = ThrowawayProject()
        (warmed.root / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
        Render().for_call(ToolCall({}, warmed.root)).render("stories-story-map", format="drawio", paths=["story-map.md"], source="markdown")
        warmed.close()

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.made = _SessionProject()
        self.project, self.folder, self.action = self.made.project, self.made.folder, self.made.action

    with after.each:
        self.made.close()
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with context("that is outside the session's root"):
        with before.each:
            self.outside = Path(SPEC_FOLDERS.made(prefix="render-outside-")) / "story-map.md"
            self.outside.write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            self.render = lambda: self.action.render("stories-story-map", format="drawio", paths=[str(self.outside)], source="markdown")

        with it("should refuse the path by name, as validate does"):
            expect(self.render).to(raise_error(NamedPathNotFoundError, contain("under the session's root")))

        with it("should write no drawing beside it"):
            try:
                self.render()
            except NamedPathNotFoundError:
                pass
            expect((self.outside.parent / "story-map.drawio").exists()).to(equal(False))

    with context("that is not there"):
        with it("should refuse the path by name"):
            render = lambda: self.action.render("stories-story-map", format="drawio", paths=["nope/missing.md"], source="markdown")
            expect(render).to(raise_error(NamedPathNotFoundError, contain("nope/missing.md")))

    with context("that is under the session's root"):
        with before.all:
            self.own = _SessionProject()
            self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")

        with after.all:
            self.own.close()

        with it("should save the drawing beside it"):
            expect((self.own.folder / "story-map.drawio").read_text(encoding="utf-8")).to(contain("Browse Product Catalog"))

        # Card e7b9a3baf139: the graph never reads a drawing in a render format, so its stamp says whose it is.
        with it("should stamp the drawing in the session's graph as written by the story map's render"):
            stamped = self.own.action.session.graph.render_stamps.rendered_by("stories")
            expect(stamped).to(equal({(self.own.folder / "story-map.drawio").resolve(): "story_map"}))

        # Card c51ea64a8c6e: a checkout git brings the drawing to with no stamps stamps it as a tool's only by its mark.
        with it("should mark the drawing it saved as a tool's draw of it, in the file"):
            expect(DrawnMark((self.own.folder / "story-map.drawio").read_text(encoding="utf-8")).is_drawn_by_a_tool).to(equal(True))

    # Card e2a3eca59432: a render drew over a drawing a person changed, and the words and colours they changed were lost.
    with context("that is under the session's root, whose drawing a person changed by hand since it was rendered"):
        with before.all:
            self.own = _SessionProject()
            self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            self.drawing = self.own.folder / "story-map.drawio"
            self.edited = self.drawing.read_text(encoding="utf-8").replace("Browse Product Catalog", "Browse The Catalog")
            _saved_later(self.drawing, self.edited)
            self.refused = _refusal_of(lambda: self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown"))

        with after.all:
            self.own.close()

        with it("should refuse to draw over it, naming the file"):
            expect(str(self.refused)).to(contain(str(self.drawing.resolve())))

        with it("should say how to draw over it"):
            expect(str(self.refused)).to(contain("replace=true"))

        with it("should leave the person's edit in the file"):
            expect(self.drawing.read_text(encoding="utf-8")).to(equal(self.edited))

    with context("that is under the session's root, whose drawing a person changed by hand, rendered with replace"):
        with before.all:
            self.own = _SessionProject()
            self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            self.drawing = self.own.folder / "story-map.drawio"
            _saved_later(self.drawing, self.drawing.read_text(encoding="utf-8").replace("Browse Product Catalog", "Browse The Catalog"))
            self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown", replace=True)

        with after.all:
            self.own.close()

        with it("should draw the model over it"):
            expect(self.drawing.read_text(encoding="utf-8")).to(contain("Browse Product Catalog"))

        with it("should find no hand edit in it once drawn"):
            expect(self.own.action.session.graph.render_stamps.changed_by_hand(self.drawing)).to(equal(False))

    with context("that is under the session's root, whose drawing a tool drew before tools marked their draws"):
        with before.all:
            self.own = _SessionProject()
            self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            drawing = self.own.folder / "story-map.drawio"
            _saved_later(drawing, DrawnMark(drawing.read_text(encoding="utf-8")).unmarked.replace("Browse Product Catalog", "Browse The Catalog"))
            self.refused = _refusal_of(lambda: self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown"))

        with after.all:
            self.own.close()

        with it("should say it carries no mark"):
            expect(str(self.refused)).to(contain("drawn before tools marked their draws"))

        with it("should say a render that replaces it clears that"):
            expect(str(self.refused)).to(contain("replace=true"))

    # Card 31469da3fb10: in a checkout with no stamps, an old drawing nobody touched, which the model draws as it is, was
    # refused as a hand edit, and every render of it was blocked.
    with context("that is under the session's root, whose committed drawing a tool drew before tools marked their draws, as the model draws it now"):
        with before.all:
            self.drawn = _SessionProject()
            self.drawn.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            untouched = DrawnMark((self.drawn.folder / "story-map.drawio").read_text(encoding="utf-8")).unmarked
            self.own = _SessionProject()
            self.drawing = self.own.folder / "story-map.drawio"
            self.drawing.write_text(untouched, encoding="utf-8")
            self.own.action.session.graph.render_stamps.opened_on(_DrawingsCommitted([self.drawing]))
            self.refused = _refusal_of(lambda: self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown"))

        with after.all:
            self.drawn.close()
            self.own.close()

        with it("should draw over it without being told to replace it"):
            expect(self.refused).to(equal(None))

        with it("should mark it as a tool's draw of it"):
            expect(DrawnMark(self.drawing.read_text(encoding="utf-8")).is_drawn_by_a_tool).to(equal(True))

        with it("should find no hand edit in it once drawn"):
            expect(self.own.action.session.graph.render_stamps.changed_by_hand(self.drawing)).to(equal(False))

    with context("that is under the session's root, whose committed drawing with no mark a person changed"):
        with before.all:
            self.drawn = _SessionProject()
            self.drawn.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            edited = DrawnMark((self.drawn.folder / "story-map.drawio").read_text(encoding="utf-8")).unmarked.replace("Browse Product Catalog", "Browse The Catalog")
            self.own = _SessionProject()
            self.drawing = self.own.folder / "story-map.drawio"
            self.drawing.write_text(edited, encoding="utf-8")
            self.own.action.session.graph.render_stamps.opened_on(_DrawingsCommitted([self.drawing]))
            self.refused = _refusal_of(lambda: self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown"))

        with after.all:
            self.drawn.close()
            self.own.close()

        with it("should still refuse to draw over it"):
            expect(str(self.refused)).to(contain("replace=true"))

    # Card 31469da3fb10: git not answering in time read every drawing with no stamp as a person's edit.
    with context("that is under the session's root, whose drawing has no stamp and whose checkout git does not answer in time"):
        with before.all:
            self.drawn = _SessionProject()
            self.drawn.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            self.own = _SessionProject()
            self.drawing = self.own.folder / "story-map.drawio"
            self.drawing.write_text((self.drawn.folder / "story-map.drawio").read_text(encoding="utf-8"), encoding="utf-8")
            self.own.action.session.graph.render_stamps.opened_on(_DrawingsCommitted([self.drawing], answers=False))
            with patch("cdd_guidance.actions.render.render._LOGGER") as self.logger:
                self.refused = _refusal_of(lambda: self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown"))

        with after.all:
            self.drawn.close()
            self.own.close()

        with it("should draw over it"):
            expect(self.refused).to(equal(None))

        with it("should log that it could not tell whether a person changed it"):
            expect(str(self.logger.warning.call_args)).to(contain("story-map.drawio"))

    # Card 6c0ce42c10d4: with git slow, a person's uncommitted edit of a drawing with no stamp was drawn over at once,
    # and only a log line told of it.
    with context("that is under the session's root, whose drawing has no stamp, a person changed, and whose checkout git does not answer in time"):
        with before.all:
            self.drawn = _SessionProject()
            self.drawn.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            self.edited = DrawnMark((self.drawn.folder / "story-map.drawio").read_text(encoding="utf-8")).unmarked.replace("Browse Product Catalog", "Browse The Catalog")
            self.own = _SessionProject()
            self.drawing = self.own.folder / "story-map.drawio"
            self.drawing.write_text(self.edited, encoding="utf-8")
            self.own.action.session.graph.render_stamps.opened_on(_DrawingsCommitted([self.drawing], answers=False))
            self.refused = _refusal_of(lambda: self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown"))

        with after.all:
            self.drawn.close()
            self.own.close()

        with it("should refuse to draw over it, saying git did not answer"):
            expect(str(self.refused)).to(contain("git did not answer"))

        with it("should say a render that replaces it draws over it"):
            expect(str(self.refused)).to(contain("replace=true"))

        with it("should leave the person's edit as it was"):
            expect(self.drawing.read_text(encoding="utf-8")).to(equal(self.edited))

        # Card 385fd5a42b01: the refusal says what to do while git is slow, not only how to draw over it.
        with it("should say to render again in a minute"):
            expect(str(self.refused)).to(contain("Render again in a minute"))

    with context("that is under the session's root, whose drawing has no stamp, a tool's draw behind its model, and whose checkout git does not answer in time"):
        with before.all:
            self.drawn = _SessionProject()
            self.drawn.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            self.own = _SessionProject()
            (self.own.folder / "story-map.md").write_text(_MARKDOWN_STORY_MAP.replace("Browse Product Catalog", "Browse The Catalog"), encoding="utf-8")
            self.drawing = self.own.folder / "story-map.drawio"
            self.drawing.write_text((self.drawn.folder / "story-map.drawio").read_text(encoding="utf-8"), encoding="utf-8")
            self.own.action.session.graph.render_stamps.opened_on(_DrawingsCommitted([self.drawing], answers=False))
            self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")

        with after.all:
            self.drawn.close()
            self.own.close()

        with it("should draw the model over it"):
            expect(self.drawing.read_text(encoding="utf-8")).to(contain("Browse The Catalog"))

    with context("that is under the session's root, whose drawing has no stamp and no mark, drawn as the model draws it, and whose checkout git does not answer in time"):
        with before.all:
            self.drawn = _SessionProject()
            self.drawn.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            self.own = _SessionProject()
            self.drawing = self.own.folder / "story-map.drawio"
            self.drawing.write_text(DrawnMark((self.drawn.folder / "story-map.drawio").read_text(encoding="utf-8")).unmarked, encoding="utf-8")
            self.own.action.session.graph.render_stamps.opened_on(_DrawingsCommitted([self.drawing], answers=False))
            self.refused = _refusal_of(lambda: self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown"))

        with after.all:
            self.drawn.close()
            self.own.close()

        with it("should draw over it"):
            expect(self.refused).to(equal(None))

    with context("that is under the session's root, whose drawing has no stamp, a person changed, and whose checkout git does not answer in time, rendered with replace"):
        with before.all:
            self.drawn = _SessionProject()
            self.drawn.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            edited = DrawnMark((self.drawn.folder / "story-map.drawio").read_text(encoding="utf-8")).unmarked.replace("Browse Product Catalog", "Browse The Catalog")
            self.own = _SessionProject()
            self.drawing = self.own.folder / "story-map.drawio"
            self.drawing.write_text(edited, encoding="utf-8")
            self.own.action.session.graph.render_stamps.opened_on(_DrawingsCommitted([self.drawing], answers=False))
            self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown", replace=True)

        with after.all:
            self.drawn.close()
            self.own.close()

        with it("should draw the model over it"):
            expect(self.drawing.read_text(encoding="utf-8")).not_to(contain("Browse The Catalog"))

    with context("that is under the session's root, whose drawing has no stamp, a person changed, refused while git did not answer, then rendered after the minute with git answering"):
        with before.all:
            self.drawn = _SessionProject()
            self.drawn.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            edited = DrawnMark((self.drawn.folder / "story-map.drawio").read_text(encoding="utf-8")).unmarked.replace("Browse Product Catalog", "Browse The Catalog")
            self.own = _SessionProject()
            self.drawing = self.own.folder / "story-map.drawio"
            self.drawing.write_text(edited, encoding="utf-8")
            in_git = _DrawingsCommitted([self.drawing], answers=False)
            self.own.action.session.graph.render_stamps.opened_on(in_git)
            render = lambda: self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")  # noqa: E731
            _refusal_of(render)
            in_git.answers = True
            with patch("harness.graph.render_stamps.GIT_UNANSWERED_FOR_NS", 0):
                self.refused = _refusal_of(render)

        with after.all:
            self.drawn.close()
            self.own.close()

        with it("should refuse it as a hand edit"):
            expect(str(self.refused)).to(contain("carries no mark of a tool's draw"))

    # Card e2a3eca59432: a board is marked as a drawing is, and keeping its address in the file keeps it the tool's.
    with context("that is under the session's root, rendered to a whiteboard and published to its board"):
        with before.all:
            self.own = _SessionProject()
            self.own.action.render("stories-story-map", format="claude_artifact", paths=[".context/story-map.md"], source="markdown")
            self.board = self.own.folder / "story-map.whiteboard"
            self.own.action.record_board(str(self.board), "https://claude.ai/artifact/StoryMapBoard")

        with after.all:
            self.own.close()

        with it("should keep the board's address in the file"):
            expect(Whiteboard.board_of(self.board)).to(equal("https://claude.ai/artifact/StoryMapBoard"))

        with it("should keep the board marked as a tool's draw of it, in the file"):
            expect(DrawnMark(self.board.read_text(encoding="utf-8")).is_drawn_by_a_tool).to(equal(True))

        with it("should find no hand edit in it"):
            expect(self.own.action.session.graph.render_stamps.changed_by_hand(self.board)).to(equal(False))

    with context("that is under the session's root, with a story file at its story's path beside the story map"):
        with before.all:
            self.own = _SessionProject()
            story_file = self.own.folder / "story_tests" / "manage-customer-orders" / "place-new-order" / "browse_product_catalog_story.test.md"
            story_file.parent.mkdir(parents=True)
            story_file.write_text("## Story: Browse Product Catalog\n", encoding="utf-8")
            self.own.action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")

        with after.all:
            self.own.close()

        # A path named from the project's root is the project's, never the folder the process happens to run in.
        with it("should link each story to its own file in the project"):
            expect((self.own.folder / "story-map.drawio").read_text(encoding="utf-8")).to(contain('link="story_tests/manage-customer-orders/place-new-order/browse_product_catalog_story.test.md"'))

    # Defect #118: a render of one story map made the session's whole graph current first, which, with no saved graph
    # it could use, read every practice over the whole working copy and held a server thread for minutes. A drawing
    # needs only the nodes of the map it draws and the story files its stories link to.
    with context("that is a story map, in a session with no saved graph it can use"):
        # One render serves every example here, since each only reads what it read and saved; the render is made in a
        # project of its own, as the session each example is given starts with no graph at all.
        with before.all:
            self.unsaved = ThrowawayProject()
            folder = self.unsaved.root / ".context"
            story_file = folder / "story_tests" / "manage-customer-orders" / "place-new-order" / "browse_product_catalog_story.test.md"
            story_file.parent.mkdir(parents=True)
            (folder / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            story_file.write_text("## Story: Browse Product Catalog\n", encoding="utf-8")
            (self.unsaved.root / "shop").mkdir()
            (self.unsaved.root / "shop" / "cart.py").write_text(_PYTHON, encoding="utf-8")
            action = Render().for_call(ToolCall({}, self.unsaved.root))
            action.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            self.unsaved_graph = action.session.session_graph

        with after.all:
            self.unsaved.close()

        with it("should read no file but the story map's into the session's graph"):
            saved = SavedGraph.from_graph(self.unsaved_graph.graph)
            expect({node.file for practice in saved.practices.values() for node in practice.nodes}).not_to(contain("shop/cart.py"))

        with it("should read the story file the story is headed in"):
            stories = self.unsaved_graph.graph.practices.named("stories").reading
            story = next(iter(stories.in_graph.nodes("Story")))
            expect([(place.file, place.line) for place in stories.headings_of(story)]).to(equal([(".context/story_tests/manage-customer-orders/place-new-order/browse_product_catalog_story.test.md", 1)]))

        with it("should start no build of the whole graph, which saves it"):
            expect(self.unsaved_graph.saved_file.exists()).to(equal(False))

        with it("should still link the story to its own file"):
            drawing = self.unsaved.root / ".context" / "story-map.drawio"
            expect(drawing.read_text(encoding="utf-8")).to(contain('link="story_tests/manage-customer-orders/place-new-order/browse_product_catalog_story.test.md"'))

    # Card 16954ff0f043: a whiteboard render of an increment, a file no practice's graph reads, waited minutes on a
    # refresh of it in a worker build, only to answer "Drawn without links". A graph that holds the whole working copy
    # and no node of the file has nothing a refresh of it would draw.
    with context("that is a file no practice reads, in a session whose graph holds the whole working copy"):
        with before.all:
            self.whole = ThrowawayProject()
            folder = self.whole.root / ".context"
            (folder / "increments").mkdir(parents=True)
            (folder / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            self.increment = folder / "increments" / "complete-graph-first-architecture.md"
            self.increment.write_text("# Complete graph-first architecture\n\nNotes on the increment.\n", encoding="utf-8")
            self.whole_action = Render().for_call(ToolCall({}, self.whole.root))
            self.whole_action.session.graph.current()
            self.whole_rendered, self.refreshed = _whiteboard_refreshing(self.whole_action, ".context/increments/complete-graph-first-architecture.md")

        with after.all:
            self.whole.close()

        with it("should not refresh the graph with the file before drawing it"):
            expect(self.refreshed).not_to(contain("complete-graph-first-architecture.md"))

        # Issue #140 (card d774c781981d): the board a render saves is refreshed only when a practice may read it.
        with it("should not refresh the graph with the whiteboard it saved, which no practice reads"):
            expect(self.refreshed).not_to(contain("complete-graph-first-architecture.whiteboard"))

        with it("should still say the render drew it without links"):
            expect(self.whole_rendered[0].unlinked).to(contain("Drawn without links"))

        with context("then a story map written since the graph read the working copy, rendered"):
            with before.all:
                later = self.whole.root / ".context" / "later" / "story-map.md"
                later.parent.mkdir()
                later.write_text(_OTHER_STORY_MAP, encoding="utf-8")
                self.later_refreshed = _whiteboard_refreshing(self.whole_action, ".context/later/story-map.md")[1]

            with it("should still refresh the graph with that story map"):
                expect(self.later_refreshed).to(contain("story-map.md"))

    # Exploratory testing, r3-gizmo-03: a mockup rendered to claude_design answered {} and saved nothing, and a canvas
    # could not be read back. The person's answer (2026-11-23): a mockup render to claude_design works and renders back.
    with context("that is a mockup in html, rendered to claude_artifact, the design canvas"):
        # One render serves the examples that only read what it saved; an example that changes the canvas renders into
        # the project made for it.
        with before.all:
            self.mockup = HtmlUxMap.create().render(OrderingMap().build(UxMap.create()))
            self.rendered = _rendered_mockup_project(self.mockup)
            self.rendered_action = Render().for_call(ToolCall({}, self.rendered.root))
            self.rendered_canvas = self.rendered.root / "design-canvas"

        with after.all:
            self.rendered.close()

        with it("should save canvas.json and a prototype page for each screen in the canvas's first version"):
            saved = sorted(path.relative_to(self.rendered_canvas).as_posix() for path in self.rendered_canvas.rglob("*") if path.is_file())
            expect(saved).to(equal(["version-1/project/canvas.json", "version-1/project/screens/cart-saved.dc.html",
                                    "version-1/project/screens/cart.dc.html", "version-1/project/screens/catalog.dc.html"]))

        # Card e01cb67f39a6: a page in a render format is a UX fidelity's only when its stamp says a UX render wrote it.
        with it("should stamp each prototype page in the session's graph as written by mockup's render"):
            stamped = self.rendered_action.session.graph.render_stamps.rendered_by("ux")
            pages = sorted(file.relative_to(self.rendered_canvas.resolve()).as_posix() for file in stamped if file.suffix == ".html")
            expect(pages).to(equal(["version-1/project/screens/cart-saved.dc.html", "version-1/project/screens/cart.dc.html", "version-1/project/screens/catalog.dc.html"]))

        with it("should render back to the same HTML mockup from its canvas.json"):
            back = self.rendered_action.render(
                "ux-mockup", format="html", paths=["design-canvas/version-1/project/canvas.json"], source="claude_artifact"
            )
            expect(back[0].content).to(equal(self.mockup))

        # Each of these renders its canvas once, into a project of its own, before its example asks for the render it
        # refuses; the example times only that refusal.
        with context("whose canvas's latest version is published"):
            with before.all:
                self.published = _rendered_mockup_project(self.mockup)
                CanvasVersions.in_practice_root(self.published.root).latest.publish_at("https://claude.ai/artifact/canvas", ScreenWalkReport([]))

            with after.all:
                self.published.close()

            with it("should refuse to write into it"):
                expect(lambda: _render_mockup(self.published)).to(raise_error(PublishedVersion))

        with context("whose canvas holds a screen people ported where a prototype page goes"):
            with before.all:
                self.ported = _rendered_mockup_project(self.mockup)
                cart_page = self.ported.root / "design-canvas" / "version-1" / "project" / "screens" / "cart.dc.html"
                cart_page.write_text("<html>ported cart</html>", encoding="utf-8")

            with after.all:
                self.ported.close()

            with it("should refuse to write over it"):
                expect(lambda: _render_mockup(self.ported)).to(raise_error(CanvasFileNotRendered, contain("cart.dc.html")))

    # Exploratory testing, r3-rivet-08: a realization rendered from a saved graph was saved as graph.md beside the graph,
    # a name no fidelity writes, while the fidelity declares .context/{scope}-bdd-realization.md. The person's answer
    # (2026-11-20): every render ends in a saved file, so its scope is named from what the graph was read from.
    with context("that is a saved graph read from one spec, rendered to the markdown realization"):
        with before.all:
            self.own = _SessionProject()
            (self.own.root / "src" / "ordering").mkdir(parents=True)
            (self.own.root / "src" / "ordering" / "cart_spec.py").write_text(_CART_SPEC, encoding="utf-8")
            graph = self.own.action.session.graph
            graph.load_files(str(self.own.root), ["bdd"], ["src/ordering/cart_spec.py"])
            self.graph_file = Path(graph.save_json().path)
            self.results = self.own.action.render("bdd-realization", format="markdown", source="graph", paths=[str(self.graph_file)])

        with after.all:
            self.own.close()

        with it("should save the realization where the fidelity declares it, its scope named for the spec"):
            expect(Path(self.results[0].path).relative_to(self.own.root).as_posix()).to(equal(".context/cart-bdd-realization.md"))

        with it("should write the spec's subject into it"):
            expect((self.own.folder / "cart-bdd-realization.md").read_text(encoding="utf-8")).to(contain("a cart"))

        with it("should answer no content for the agent to save"):
            expect(data_of(self.results[0])).not_to(have_key("content"))

    with context("that is a saved graph holding no spec, rendered to the markdown realization"):
        with before.all:
            self.own = _SessionProject()
            self.graphs = self.own.root / "graphs"
            self.graphs.mkdir()
            (self.graphs / "graph.json").write_text(SavedGraph.from_violations([]).text, encoding="utf-8")
            self.refusal = _refusal_of(lambda: self.own.action.render("bdd-realization", format="markdown", source="graph", paths=["graphs/graph.json"]))

        with after.all:
            self.own.close()

        with it("should refuse, since nothing in the graph names the realization's scope"):
            expect((type(self.refusal), "{scope}" in str(self.refusal))).to(equal((RenderHasNoDeclaredPlace, True)))

        with it("should save no file named after the graph"):
            expect(sorted(path.name for path in self.graphs.iterdir())).to(equal(["graph.json"]))

    with context("that is a spec in Python, rendered to TypeScript"):
        with before.all:
            self.own = _SessionProject()
            (self.own.root / "src" / "ordering").mkdir(parents=True)
            (self.own.root / "src" / "ordering" / "cart_spec.py").write_text(_CART_SPEC, encoding="utf-8")
            self.results = self.own.action.render("bdd-behavior", format="typescript", paths=["src/ordering/cart_spec.py"])

        with after.all:
            self.own.close()

        with it("should save the spec beside it under the name TypeScript specs carry"):
            saved = [Path(path).relative_to(self.own.root).as_posix() for path in self.results[0].paths]
            expect(saved).to(equal(["src/ordering/cart.spec.ts"]))

    with context("that is a realization in markdown, rendered to Python"):
        with before.all:
            self.own = _SessionProject()
            (self.own.folder / "bookshop-bdd-realization.md").write_text(_REALIZATION, encoding="utf-8")
            self.results = self.own.action.render("bdd-realization", format="python", paths=[".context/bookshop-bdd-realization.md"])

        with after.all:
            self.own.close()

        with it("should save one spec named for the realization's scope, in the folder its .context sits in"):
            saved = [Path(path).relative_to(self.own.root).as_posix() for path in self.results[0].paths]
            expect(saved).to(equal(["bookshop_spec.py"]))

    # The person's decision (2026-11-22): nobody fills the record of a module's test tiers by hand; the render that
    # writes the module's tests fills it.
    with context("that is a TypeScript spec in a module's folder, rendered to the Python spec BDD development fills"):
        # Both examples read what one render recorded, so it renders once, into a project made for it.
        with before.all:
            self.module_project = ThrowawayProject()
            module = self.module_project.root / "shop" / ".context"
            module.mkdir(parents=True)
            (module / "module-context.md").write_text("# shop\n", encoding="utf-8")
            (self.module_project.root / "shop" / "cart.spec.ts").write_text(_CART_SPEC_IN_TYPESCRIPT, encoding="utf-8")
            self.results = Render().for_call(ToolCall({}, self.module_project.root)).render(
                "bdd-development", format="python", paths=["shop/cart.spec.ts"]
            )
            self.session = Sessions(self.module_project.root).current()

        with after.all:
            self.module_project.close()

        with it("should record the unit tier, with its test tool, for the module the spec was saved in"):
            expect(self.session.test_tiers.recorded).to(equal({"shop": {"unit": "mamba"}}))

        with it("should answer what it recorded and what is left for the agent to decide"):
            expect(data_of(self.results[0])["test_tiers"]).to(contain("shop: unit (mamba)", "cannot tell whether shop"))

    with context("that is a realization in markdown, rendered to the Python spec of a fidelity that keeps no test tiers"):
        with before.all:
            self.own = _SessionProject()
            (self.own.folder / "bookshop-bdd-realization.md").write_text(_REALIZATION, encoding="utf-8")
            self.results = self.own.action.render("bdd-realization", format="python", paths=[".context/bookshop-bdd-realization.md"])

        with after.all:
            self.own.close()

        with it("should answer nothing about test tiers"):
            expect(data_of(self.results[0])).not_to(have_key("test_tiers"))

    # Exploratory testing, r3-bolt-06 and r3-sparky-07: a render to code answered its content and saved nothing. The
    # person's answer (2026-11-20): every render ends in a saved file.
    # Each render here reads the domain model into a graph, so each context renders once, in a project of its own, and
    # its examples only read what that left.
    with context("that is a domain model in markdown, rendered to Python"):
        with before.all:
            self.domain_project = ThrowawayProject()
            (self.domain_project.root / ".context").mkdir()
            (self.domain_project.root / ".context" / "domain-model.md").write_text(_DOMAIN_MODEL, encoding="utf-8")
            self.domain_render = Render().for_call(ToolCall({}, self.domain_project.root))
            self.domain_results = self.domain_render.render("ddd-model", format="python", paths=[".context/domain-model.md"])
            self.cart = self.domain_project.root / "ordering" / "cart" / "cart.py"
            self.cart_first_text = self.cart.read_text(encoding="utf-8")

        with after.all:
            self.domain_project.close()

        with it("should save a file for each aggregate where the fidelity declares it"):
            saved = sorted(Path(path).relative_to(self.domain_project.root).as_posix() for path in self.domain_results[0].paths)
            expect(saved).to(equal(["ordering/cart/cart.py", "ordering/order/order.py"]))

        with it("should write the aggregate's classes into its file"):
            expect(self.cart_first_text).to(contain("class Cart"))

        with it("should answer no code for the agent to save"):
            expect(data_of(self.domain_results[0])).not_to(have_key("content"))

        with context("whose code a person then changed, rendered again"):
            with before.all:
                self.cart.write_text("class Cart:" + chr(10) + "    def total(self):" + chr(10) + "        return 5" + chr(10), encoding="utf-8")
                self.rerendered = self.domain_render.render("ddd-model", format="python", paths=[".context/domain-model.md"])
                self.cart_kept_text = self.cart.read_text(encoding="utf-8")

            with it("should keep the code the person wrote"):
                expect(self.cart_kept_text).to(contain("return 5"))

            with it("should name the file among those that hold the render"):
                expect("cart.py" in [Path(path).name for path in self.rerendered[0].paths]).to(equal(True))

    # The person's answer (2026-11-21): a render reshapes an existing file and loses nothing. Their example: a class
    # that already has code, an operation added in the markdown model, rendered again.
    with context("that is a class model whose class already has code, with an operation added in the markdown, rendered again"):
        with before.all:
            self.added_project = ThrowawayProject()
            rendering = Render().for_call(ToolCall({}, self.added_project.root))
            model = self.added_project.root / "src" / "ordering" / ".context" / "ordering-model.md"
            model.parent.mkdir(parents=True)
            model.write_text(_CART_MODEL, encoding="utf-8")
            rendering.render("clean-engineering-model", format="python", paths=["src/ordering/.context/ordering-model.md"])
            code = self.added_project.root / "src" / "ordering" / "ordering.py"
            code.write_text(code.read_text(encoding="utf-8").replace(_EMPTY_TOTAL, _TOTAL_WITH_CODE), encoding="utf-8")
            model.write_text(_CART_MODEL + "+ check_out(): int" + chr(10), encoding="utf-8")
            self.added_results = rendering.render("clean-engineering-model", format="python", paths=["src/ordering/.context/ordering-model.md"])
            self.written = code.read_text(encoding="utf-8")

        with after.all:
            self.added_project.close()

        with it("should put the code back in the class"):
            expect(self.written).to(contain(_TOTAL_WITH_CODE))

        with it("should add the new operation empty"):
            expect(self.written).to(contain("    def check_out(self) -> int:" + chr(10) + "        raise NotImplementedError"))

        with it("should name the file as holding the render, with nothing to migrate"):
            expect((len(self.added_results[0].paths), self.added_results[0].migrate)).to(equal((1, [])))

    # The same class model, its code written, then total renamed to subtotal in the markdown and rendered again: three
    # renders, made once in a project of their own so each example only reads what they left.
    with context("that is a class model whose class has code, with total then renamed to subtotal in the markdown, rendered again"):
        with before.all:
            self.renamed_project = ThrowawayProject()
            rendering = Render().for_call(ToolCall({}, self.renamed_project.root))
            model = self.renamed_project.root / "src" / "ordering" / ".context" / "ordering-model.md"
            model.parent.mkdir(parents=True)
            model.write_text(_CART_MODEL, encoding="utf-8")
            rendering.render("clean-engineering-model", format="python", paths=["src/ordering/.context/ordering-model.md"])
            self.renamed_code = self.renamed_project.root / "src" / "ordering" / "ordering.py"
            self.renamed_code.write_text(self.renamed_code.read_text(encoding="utf-8").replace(_EMPTY_TOTAL, _TOTAL_WITH_CODE), encoding="utf-8")
            model.write_text(_CART_MODEL.replace("+ total(): int", "+ subtotal(): int"), encoding="utf-8")
            self.renamed_migrate = rendering.render("clean-engineering-model", format="python", paths=["src/ordering/.context/ordering-model.md"])[0].migrate

        with after.all:
            self.renamed_project.close()

        with it("should list total as kept, and subtotal among what may have replaced it"):
            kept = next(each for each in self.renamed_migrate if each.kept == "Cart.total")
            expect("Cart.subtotal" in kept.may_have_replaced_it).to(equal(True))

        with it("should keep total's code in the file, marked as no longer in the model"):
            written = self.renamed_code.read_text(encoding="utf-8")
            expect(written.index("no longer in the model: Cart.total") < written.index("return sum(line.subtotal for line in self.lines)")).to(equal(True))

    with context("that tells the agent what to do after a render kept members no longer in the model"):
        with it("should tell it to move each kept body into the member that replaced it, and only then delete it"):
            expect(Render.place_rendered.__doc__).to(contain("migrate as your next step", "move its body into the member that replaced it", "Delete the kept member and its marking line only once"))

    with context("that is the class model of one module in markdown, rendered to Python"):
        with before.all:
            self.own = _SessionProject()
            (self.own.root / "src" / "ordering" / ".context").mkdir(parents=True)
            (self.own.root / "src" / "ordering" / ".context" / "ordering-model.md").write_text(_CLASS_MODEL, encoding="utf-8")
            self.results = self.own.action.render("clean-engineering-model", format="python", paths=["src/ordering/.context/ordering-model.md"])

        with after.all:
            self.own.close()

        with it("should save the module's code in the module's own folder, where the model's .context sits"):
            saved = [Path(path).relative_to(self.own.root).as_posix() for path in self.results[0].paths]
            expect(saved).to(equal(["src/ordering/ordering.py"]))

    # The heavy tier, 2026-11-20: the guidance diagnostics probe renders a file of its own, which no fidelity
    # declares, into the format it is already in, and was refused. A document or a drawing is never refused.
    with context("that is a markdown file no fidelity declares, rendered to markdown by two fidelities"):
        with before.all:
            self.own = _SessionProject()
            self.notes = self.own.root / "notes" / "probe.md"
            self.notes.parent.mkdir()
            self.notes.write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            self.results = self.own.action.render(["stories", "clean-engineering-model"], format="markdown", source="markdown", paths=["notes/probe.md"])

        with after.all:
            self.own.close()

        with it("should name the file itself for each, since it is already in that format"):
            expect([Path(result.path) for result in self.results]).to(equal([self.notes, self.notes]))

        with it("should keep the file as it was"):
            expect(self.notes.read_text(encoding="utf-8")).to(equal(_MARKDOWN_STORY_MAP))

    with context("that is a sketch no fidelity's file is named for, rendered to markdown"):
        with before.all:
            self.own = _SessionProject()
            (self.own.root / "design").mkdir()
            (self.own.root / "design" / "cart-sketch.md").write_text("Cart\n  owner\n", encoding="utf-8")
            self.results = self.own.action.render("clean-engineering-model", format="markdown", source="sketch", paths=["design/cart-sketch.md"])

        with after.all:
            self.own.close()

        with it("should save the document beside the sketch under the sketch's own name"):
            expect(Path(self.results[0].path).relative_to(self.own.root).as_posix()).to(equal("design/cart.md"))

        with it("should write the sketch's class into it"):
            expect((self.own.root / "design" / "cart.md").read_text(encoding="utf-8")).to(contain("Cart"))

    # The heavy tier, 2026-11-20: a sketch of Cart rendered to Python was saved as knowledge_graph/knowledge_graph.py,
    # after the module name the sketch reader gives a sketch that names none.
    with context("that is a sketch naming no module, rendered to Python"):
        with before.all:
            self.own = _SessionProject()
            (self.own.root / "design").mkdir()
            (self.own.root / "design" / "cart-sketch.md").write_text("Cart\n  owner\n", encoding="utf-8")
            self.results = self.own.action.render("clean-engineering-model", format="python", source="sketch", paths=["design/cart-sketch.md"])

        with after.all:
            self.own.close()

        with it("should save the code beside the sketch, as a module named for the sketch"):
            saved = [Path(path).relative_to(self.own.root).as_posix() for path in self.results[0].paths]
            expect(saved).to(equal(["design/cart/cart.py"]))

    # The person's answer (2026-11-21): a render must not ever remove what is already there. On the Bookshop a note a
    # person added to a story map's drawing was gone after the next render.
    # Each render below happens once, in a project of its context's own, and the examples read what it left: a render
    # in an example or its setup ran a few milliseconds over the unit tier's budget for one example.
    with context("that is a story map rendered to drawio"):
        with before.all:
            self.drawn_project = _story_map_project()
            _render_story_map(self.drawn_project)

        with after.all:
            self.drawn_project.close()

        with it("should save the drawing beside the story map"):
            expect((self.drawn_project.root / ".context" / "story-map.drawio").read_text(encoding="utf-8")).to(contain("<mxfile"))

    with context("that is a story map whose drawing a person added a note to, rendered to drawio again"):
        with before.all:
            self.noted_again = _story_map_project()
            _render_story_map(self.noted_again)
            self.drawing = self.noted_again.root / ".context" / "story-map.drawio"
            self.drawing.write_text(self.drawing.read_text(encoding="utf-8").replace("</root>", _NOTE_CELL + "</root>", 1), encoding="utf-8")
            self.results = _render_story_map(self.noted_again)

        with after.all:
            self.noted_again.close()

        with it("should keep the note in the drawing"):
            expect(self.drawing.read_text(encoding="utf-8")).to(contain('id="person-note"', "Ask Dana before changing this"))

        with it("should name the note as kept, for whoever decides where it belongs"):
            expect([(Path(each.file).name, each.kept) for each in self.results[0].migrate]).to(equal([("story-map.drawio", "person-note 'Ask Dana before changing this'")]))

        # The person's ruling, 2026-11-22: what the source no longer holds goes to an agent who decides by reading.
        with it("should tell the agent to decide what becomes of the note by reading it against the story map"):
            expect(data_of(self.results[0])["decide"]).to(contain("decide by reading the leftover against what the source now holds"))

    # The coordinator, 2026-11-21: a drawing that held only a person's note, and no card of the map, was saved as
    # rendered and the note was gone.
    # The render happens once, in a project of the context's own, and both examples read what it left: a render in
    # each example's setup ran a few milliseconds over the unit tier's budget for one example.
    with context("that is a story map whose drawing holds only a note a person wrote, rendered to drawio"):
        with before.all:
            self.noted = ThrowawayProject()
            noted_folder = self.noted.root / ".context"
            noted_folder.mkdir()
            (noted_folder / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            self.noted_drawing = noted_folder / "story-map.drawio"
            self.noted_drawing.write_text(_NOTE_ONLY_DRAWING, encoding="utf-8")
            rendering = Render().for_call(ToolCall({}, self.noted.root))
            self.noted_results = rendering.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")

        with after.all:
            self.noted.close()

        with it("should keep the note beside the cards the render drew"):
            expect(self.noted_drawing.read_text(encoding="utf-8")).to(contain('id="person-note"', "Browse Product Catalog"))

        with it("should name the note as kept"):
            expect([each.kept for each in self.noted_results[0].migrate]).to(equal(["person-note 'Ask Dana before changing this'"]))

    with context("that tells the agent what to do with what it rendered"):
        with it("should not tell the agent to write rendered content itself"):
            expect(Render.place_rendered.__doc__).not_to(contain("write it yourself"))

    # Exploratory testing, r3-sparky-01: the thin slice, a file the story map fidelity declares, was drawn over the story
    # map's drawing.
    # The two renders happen once, in a project of the context's own, and every example reads what they left.
    with context("that is the story map's thin slice, beside the story map's drawing"):
        with before.all:
            self.sliced = ThrowawayProject()
            self.sliced_folder = self.sliced.root / ".context"
            self.sliced_folder.mkdir()
            (self.sliced_folder / "story-map.md").write_text(_MARKDOWN_STORY_MAP, encoding="utf-8")
            rendering = Render().for_call(ToolCall({}, self.sliced.root))
            rendering.render("stories-story-map", format="drawio", paths=[".context/story-map.md"], source="markdown")
            self.drawn = (self.sliced_folder / "story-map.drawio").read_text(encoding="utf-8")
            (self.sliced_folder / "thin-slice.md").write_text(_THIN_SLICE, encoding="utf-8")
            self.sliced_results = rendering.render("stories-story-map", format="drawio", paths=[".context/thin-slice.md"], source="markdown")

        with after.all:
            self.sliced.close()

        with it("should save the thin slice's drawing under the name the fidelity declares for it"):
            expect(Path(self.sliced_results[0].path).name).to(equal("thin-slice.drawio"))

        with it("should leave the story map's drawing as it was"):
            expect((self.sliced_folder / "story-map.drawio").read_text(encoding="utf-8")).to(equal(self.drawn))

    # Exploratory testing, r3-widget-01: one drawing of every module was saved in the first module's own folder.
    with context("that is the module card of each of two modules, rendered to one drawing"):
        with before.all:
            self.own = _SessionProject()
            for module in ("catalogue", "ordering"):
                card = self.own.root / "src" / module / ".context" / "module-context.md"
                card.parent.mkdir(parents=True)
                card.write_text(_MODULE_CARD.format(module=module), encoding="utf-8")
            cards = ["src/catalogue/.context/module-context.md", "src/ordering/.context/module-context.md"]
            self.results = self.own.action.render("clean-engineering-modules", format="drawio", paths=cards)

        with after.all:
            self.own.close()

        with it("should save the drawing in the root's .context, where the modules fidelity declares it"):
            expect(Path(self.results[0].path)).to(equal(self.own.folder / "modules.drawio"))

        with it("should save no drawing in the first module's folder"):
            expect((self.own.root / "src" / "catalogue" / ".context" / "modules.drawio").exists()).to(equal(False))

    # Exploratory testing, r3-widget-05 and widget-09: a .md file with no source named was read in the format the
    # fidelity works in, Python for a class model, and refused as Python that does not parse.
    # A class diagram in a session is drawn from the session's knowledge graph, which the render reads first, so one
    # render serves the examples that only read what it saved.
    with context("that is a class model in markdown, with no source named, at a fidelity that works in Python"):
        with before.all:
            self.modelled = ThrowawayProject()
            model = self.modelled.root / "src" / "ordering" / ".context" / "ordering-model.md"
            model.parent.mkdir(parents=True)
            model.write_text(_CLASS_MODEL, encoding="utf-8")
            self.modelled_results = Render().for_call(ToolCall({}, self.modelled.root)).render(
                "clean-engineering-model", format="drawio", paths=["src/ordering/.context/ordering-model.md"])

        with after.all:
            self.modelled.close()

        with it("should read the file as the markdown its name says it is"):
            expect(Path(self.modelled_results[0].path).read_text(encoding="utf-8")).to(contain("Cart"))

        with it("should save the drawing beside the model, under the name the fidelity declares for the module"):
            expect(Path(self.modelled_results[0].path)).to(equal(self.modelled.root / "src" / "ordering" / ".context" / "ordering-model.drawio"))

    # The dev lane's server, 2026-11-22: a render read a module card's `**Purpose:**` line as Python, because the files
    # it read in the format the fidelity works in were named by a folder, a sketch's name, or a source the call named.
    with context("that is a module's .context folder of markdown, with no source named, at a fidelity that works in Python"):
        with before.all:
            self.foldered = ThrowawayProject()
            folder = self.foldered.root / "src" / "ordering" / ".context"
            folder.mkdir(parents=True)
            (folder / "ordering-model.md").write_text(_CLASS_MODEL, encoding="utf-8")
            (folder / "module-context.md").write_text(_MODULE_CARD.format(module="ordering"), encoding="utf-8")
            self.foldered_results = Render().for_call(ToolCall({}, self.foldered.root)).render(
                "clean-engineering-model", format="drawio", paths=["src/ordering/.context"])

        with after.all:
            self.foldered.close()

        with it("should read the folder's files as the markdown their names say they are"):
            expect(Path(self.foldered_results[0].path).read_text(encoding="utf-8")).to(contain("Cart"))

    with context("that is a sketch, with no source named, at a fidelity that works in Python"):
        with before.all:
            self.own = _SessionProject()
            (self.own.root / "design").mkdir()
            (self.own.root / "design" / "cart-sketch.md").write_text("Cart\n  owner\n", encoding="utf-8")
            self.results = self.own.action.render("clean-engineering-model", format="drawio", paths=["design/cart-sketch.md"])

        with after.all:
            self.own.close()

        with it("should read the file as the sketch its name says it is"):
            expect(Path(self.results[0].path).read_text(encoding="utf-8")).to(contain("Cart"))

    with context("that is a class model in markdown, with python named as its source"):
        with before.each:
            model = self.project.root / "src" / "ordering" / ".context" / "ordering-model.md"
            model.parent.mkdir(parents=True)
            model.write_text(_CLASS_MODEL, encoding="utf-8")
            self.render = lambda: self.action.render("clean-engineering-model", format="drawio", paths=["src/ordering/.context/ordering-model.md"], source="python")

        with it("should refuse the render, naming the file and the format its name says it is in"):
            expect(self.render).to(raise_error(SourceFormatRefused, contain("ordering-model.md", "markdown", "python")))

    # The heavy tier, 2026-11-24: a UX view in CheckoutView.tsx, named as typescript, was refused as a tsx file.
    with context("that is code in a .tsx file, with typescript named as its source"):
        with before.all:
            self.own = _SessionProject()
            (self.own.root / "src").mkdir()
            (self.own.root / "src" / "Cart.tsx").write_text("export class Cart {\n  total(): number {\n    return 0;\n  }\n}\n", encoding="utf-8")
            self.results = self.own.action.render("clean-engineering-model", format="markdown", paths=["src/Cart.tsx"], source="typescript")

        with after.all:
            self.own.close()

        with it("should read the file as the TypeScript its extension says it is"):
            expect(Path(self.results[0].path).read_text(encoding="utf-8")).to(contain("Cart"))

    with context("that is a file in a format the fidelity reads none of"):
        with before.each:
            (self.project.root / "design").mkdir()
            (self.project.root / "design" / "cart.png").write_bytes(b"\x89PNG\r\n")
            self.render = lambda: self.action.render("clean-engineering-model", format="drawio", paths=["design/cart.png"])

        with it("should refuse the render, naming the file and its format"):
            expect(self.render).to(raise_error(SourceFormatRefused, contain("cart.png", "png", "clean-engineering-model")))

        with it("should save no drawing beside it"):
            try:
                self.render()
            except SourceFormatRefused:
                pass
            expect((self.project.root / "design" / "cart.drawio").exists()).to(equal(False))

    with context("that is two files in different formats, with no source named"):
        with before.each:
            (self.folder / "story-map.drawio").write_text("<mxfile></mxfile>", encoding="utf-8")
            paths = [".context/story-map.md", ".context/story-map.drawio"]
            self.render = lambda: self.action.render("stories-story-map", format="claude_artifact", paths=paths)

        with it("should refuse the render, naming each file's format"):
            expect(self.render).to(raise_error(SourceFormatRefused, contain("story-map.md", "markdown", "story-map.drawio", "drawio")))

    # Exploratory testing, widget-16: one render of the story map and the scenarios to drawio wrote the scenarios'
    # drawing over the story map's, though the scenarios fidelity declares no drawing.
    with context("that is the story map, rendered to drawio at the story map and at the scenarios at once"):
        with before.each:
            self.render = lambda: self.action.render(["stories-story-map", "stories-scenarios"], format="drawio", paths=[".context/story-map.md"], source="markdown")

        with it("should refuse the fidelity that declares no drawing, naming it and the format"):
            expect(self.render).to(raise_error(FormatNotDeclared, contain("stories-scenarios", "drawio")))

        with it("should save no drawing for either fidelity"):
            try:
                self.render()
            except FormatNotDeclared:
                pass
            expect((self.folder / "story-map.drawio").exists()).to(equal(False))

    with context("that is the story map, rendered to drawio at the story map alone"):
        with before.all:
            self.own = _SessionProject()
            self.results = self.own.action.render(["stories-story-map"], format="drawio", paths=[".context/story-map.md"], source="markdown")

        with after.all:
            self.own.close()

        with it("should save the drawing under the story map fidelity's own name for it"):
            expect([Path(result.path).name for result in self.results]).to(equal(["story-map.drawio"]))

    # Exploratory testing, widget-15: a class model rendered from code to markdown was saved beside the code under the
    # code's own name, not under the name the model fidelity writes markdown to.
    with context("that is TypeScript code in a module's folder, named for none of its classes, rendered to markdown at the class model"):
        with before.all:
            self.own = _SessionProject()
            code = self.own.root / "src" / "ordering" / "cart.ts"
            code.parent.mkdir(parents=True)
            code.write_text("export class Cart {\n  total(): number {\n    return 0;\n  }\n}\n", encoding="utf-8")
            self.results = self.own.action.render("clean-engineering-model", format="markdown", paths=["src/ordering/cart.ts"])

        with after.all:
            self.own.close()

        with it("should save the model in the module's .context, under the name the fidelity writes markdown to"):
            expect(Path(self.results[0].path).relative_to(self.own.root).as_posix()).to(equal("src/ordering/.context/ordering-model.md"))

    with context("that is Python code in a module's folder, rendered to markdown at the class model"):
        with before.all:
            self.own = _SessionProject()
            code = self.own.root / "src" / "ordering" / "order.py"
            code.parent.mkdir(parents=True)
            code.write_text(_DESCRIBED_ORDER, encoding="utf-8")
            self.results = _rendered_without_reading_code(lambda: self.own.action.render("clean-engineering-model", format="markdown", paths=["src/ordering/order.py"]))
            self.written = Path(self.results[0].path).read_text(encoding="utf-8")

        with after.all:
            self.own.close()

        with it("should write the class model the knowledge graph holds of the code, with the fields the class holds"):
            expect(self.written).to(contain("+ number: str"))

        with it("should write what the class is for, as its code says it"):
            expect(self.written).to(contain("An order a customer places."))

    # Exploratory testing, r3-rivet-11: a finished spec rendered to a tree format came back as signatures only.
    with context("that is a finished Python spec, rendered to the markdown realization"):
        with before.all:
            self.own = _SessionProject()
            spec = self.own.root / "src" / "cart_spec.py"
            spec.parent.mkdir()
            spec.write_text(_FINISHED_SPEC, encoding="utf-8")
            self.refusal = _refusal_of(lambda: self.own.action.render("bdd-realization", format="markdown", paths=["src/cart_spec.py"]))

        with after.all:
            self.own.close()

        with it("should refuse the render, naming the test whose body would be lost"):
            expect(self.refusal).to(be_a(SpecBodiesNotKept))
            expect(str(self.refusal)).to(contain("should total its lines"))

    with context("that is a finished Python spec, rendered to markdown at development, which declares none"):
        with it("should refuse the render, naming the fidelity and the format"):
            (self.project.root / "src").mkdir()
            (self.project.root / "src" / "cart_spec.py").write_text(_FINISHED_SPEC, encoding="utf-8")
            render = lambda: self.action.render("bdd-development", format="markdown", paths=["src/cart_spec.py"])
            expect(render).to(raise_error(FormatNotDeclared, contain("bdd-development", "markdown")))


def _project_with_whiteboard() -> _SessionProject:
    """A project whose story map has a whiteboard file beside it, not published yet."""
    made = _SessionProject()
    (made.folder / "story-map.whiteboard").write_text(Whiteboard("Story Map").save(), encoding="utf-8")
    return made


with description("A comment a person left on a board in Claude") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    # Each context publishes its board once, in a project of its own, and its examples read the answer.
    with context("on the board the story map's whiteboard file was published to"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.own = _project_with_whiteboard()
            self.own.action.record_board(str(self.own.folder / "story-map.whiteboard"), "https://claude.ai/artifact/StoryMapBoard")
            answer = AgentInstructions.for_callable(Render.answer_board_comment, self.own.action)
            self.text = answer.expand({"board": "https://claude.ai/artifact/StoryMapBoard"}).instructions

        with after.all:
            self.own.close()
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should hand the agent the rules of the fidelity that draws the board"):
            expect(self.text).to(contain("verb-noun-format"))

        with it("should name the whiteboard file the board was published from"):
            expect(self.text).to(contain(".context/story-map.whiteboard"))

        with it("should name the story map file to change, which the board is drawn from"):
            expect(self.text).to(contain(".context/story-map.md"))

    # Exploratory testing, ember-05: the address a comment arrives with depends on where the person opened the board.
    with context("on the board the story map's whiteboard was published to, given in another form of its address"):
        with before.all:
            self.own = _project_with_whiteboard()
            self.own.action.record_board(str(self.own.folder / "story-map.whiteboard"), "https://claude.ai/code/artifact/ember-board-1")
            answer = AgentInstructions.for_callable(Render.answer_board_comment, self.own.action)
            self.answered = {form: answer.expand({"board": address}).instructions for form, address in (
                ("outside Claude Code", "https://claude.ai/artifact/ember-board-1"),
                ("trailing slash", "https://claude.ai/code/artifact/ember-board-1/"),
                ("query", "https://claude.ai/code/artifact/ember-board-1?version=3"),
            )}

        with after.all:
            self.own.close()

        with it("should name the story map file to change for the address outside Claude Code"):
            expect(self.answered["outside Claude Code"]).to(contain(".context/story-map.md"))

        with it("should name the story map file to change for the address with a trailing slash"):
            expect(self.answered["trailing slash"]).to(contain(".context/story-map.md"))

        with it("should name the story map file to change for the address with a query"):
            expect(self.answered["query"]).to(contain(".context/story-map.md"))

    with context("on a board no whiteboard file in the project was published to"):
        with before.all:
            self.own = _project_with_whiteboard()
            answer = AgentInstructions.for_callable(Render.answer_board_comment, self.own.action)
            self.refusal = _refusal_of(lambda: answer.expand({"board": "https://claude.ai/artifact/Elsewhere"}))

        with after.all:
            self.own.close()

        with it("should refuse, naming the board, rather than let the agent answer without the guidance"):
            expect(self.refusal).to(be_a(RecipeLineFailed))
            expect(str(self.refusal)).to(contain(BoardNotKept.__name__, "keeps the board https://claude.ai/artifact/Elsewhere"))

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


_CANVAS_LINK = "https://claude.ai/artifact/StoryCanvas"
_CANVAS_STORY_MAP = """\
# (E) Sell Books

## (E) Browse Books

### (S) Customer --> Browse Book List

### (S) Customer --> Find Book

### (S) Customer --> Return Book
"""
_CANVAS_STORY_FILE = "story_tests/sell-books/browse-books/browse-book-list/browse_book_list_story.test.md"
_CANVAS_SCENARIOS = """\
# Story: Browse Book List

#### Scenario: List every book

*Given* the ++shelf++ holds ++two books++
*When* the **Customer** opens the book list
*Then* every book is listed

#### Scenario Outline: Order a number of copies

*Given* the **Customer** has an empty basket
*When* the **Customer** orders <copies> copies
*Then* the basket holds <copies> lines

#### Examples

| example | copies |
| --- | --- |
| one copy | 1 |
| three copies | 3 |
"""
# The scenarios of Find Book, held in the scenarios file of its sub-epic, Browse Books, which is named for no story.
_CANVAS_SUB_EPIC_FILE = "story_tests/sell-books/browse-books/browse_books_story.test.md"
_CANVAS_SUB_EPIC_SCENARIOS = """# Sub-epic: Browse Books

## Story: Find Book

#### Scenario: Find a book by its title

*Given* the ++shelf++ holds ++two books++
*When* the **Customer** searches for a title
*Then* the book with that title is listed
"""
# The UX map the canvas is drawn with: the book list shows its story; find book shows the scenario the comment is not on.
_CANVAS_UX_MAP = {
    "name": "Bookshop",
    "screens": [
        {"name": "Book List", "shows": ["[Browse Book List](#sell-books/browse-books/browse-book-list)"], "prototype": "screens/book-list.dc.html", "regions": []},
        {"name": "Search", "shows": ["[Find Book](#sell-books/browse-books/find-book)"], "regions": []},
    ],
}


def _canvas_project() -> ThrowawayProject:
    """A throwaway project holding the story map, the scenarios files, the UX map and the published canvas version."""
    project = ThrowawayProject()
    files = {
        ".context/story-map.md": _CANVAS_STORY_MAP,
        _CANVAS_STORY_FILE: _CANVAS_SCENARIOS,
        _CANVAS_SUB_EPIC_FILE: _CANVAS_SUB_EPIC_SCENARIOS,
        "ux/ux.json": json.dumps(_CANVAS_UX_MAP, indent=2),
        "ux/design-canvas/versions.json": json.dumps({"version-1": _CANVAS_LINK}),
        "ux/design-canvas/version-1/project/canvas.json": "{}",
    }
    for relative, text in files.items():
        (project.root / relative).parent.mkdir(parents=True, exist_ok=True)
        (project.root / relative).write_text(text, encoding="utf-8")
    return project


with description("A comment a person left on a published design canvas") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = _canvas_project()
        self.action = Render().for_call(ToolCall({}, self.project.root))
        self.answer = lambda anchor: AgentInstructions.for_callable(Render.answer_board_comment, self.action).expand(
            {"board": _CANVAS_LINK, "anchor": anchor}).instructions

    with after.all:
        self.project.close()
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with context("anchored to a step's row of the story explorer, as the comment shows it"):
        with before.all:
            self.text = self.answer("Story explorer › row 7 of 12 › text {{row.label}}\nGiven the shelf holds two bo… id:sell-books/browse-books/browse-book-list/list-every-book/step-1")

        with it("should name the step and the scenario it sits in"):
            expect(self.text).to(contain("Step 'Given the shelf holds two books' of scenario 'List every book' in story 'Browse Book List'"))

        with it("should name the scenarios file to change at the step's line"):
            expect(self.text).to(contain(f"change {_CANVAS_STORY_FILE}#L5"))

        with it("should name the screen the graph says shows the step, through its story"):
            expect(self.text).to(contain("shown on screen Book List (ux/ux.json), drawn by screens/book-list.dc.html, through its story 'Browse Book List'"))

        with it("should hand over the rules of the scenarios fidelity, which writes the step"):
            expect(self.text).to(contain("plain-english-gwt-steps"))

        with it("should name the UX practice's render_story_canvas as the MCP tool that renders the canvas again"):
            expect(self.text).to(contain("Use MCP tool: `ux.render_story_canvas"))

        with it("should say the canvas rendered again is ready to publish, and not to publish it until the person says so in chat"):
            expect(self.text).to(contain("ready to publish; do not publish it until the person says so in chat"))

    with context("anchored to a step's row whose path the comment writes in brackets, before the row's location"):
        with before.all:
            self.text = self.answer("Given the shelf holds two books (id:sell-books/browse-books/browse-book-list/list-every-book/step-1) — Story explorer, row 7 of 12")

        with it("should name the step at the path in the brackets"):
            expect(self.text).to(contain("Step 'Given the shelf holds two books' of scenario 'List every book' in story 'Browse Book List'"))

    with context("anchored to a scenario's name"):
        with before.all:
            self.text = self.answer("List every book id:sell-books/browse-books/browse-book-list/list-every-book")

        with it("should name the scenario and the line of its heading"):
            expect(self.text).to(contain("Scenario 'List every book' of story 'Browse Book List'", f"{_CANVAS_STORY_FILE}#L3"))

    with context("anchored to a story with a scenarios file of its own"):
        with before.all:
            self.text = self.answer("Browse Book List id:sell-books/browse-books/browse-book-list")

        with it("should name the scenarios file at the story's heading for a change inside the story"):
            expect(self.text).to(contain(f"to change something inside it, change {_CANVAS_STORY_FILE}#L1 under the stories-scenarios rules"))

        with it("should name both the story map's line and the scenarios file's heading for a rename"):
            expect(self.text).to(contain(f"to rename it, change both .context/story-map.md#L5 under the stories-story-map rules and {_CANVAS_STORY_FILE}#L1 under the stories-scenarios rules"))

        with it("should hand over the rules of the story map fidelity, which writes the story map's line"):
            expect(self.text).to(contain("Rules of stories-story-map", "verb-noun-format"))

        with it("should hand over the rules of the scenarios fidelity, which writes the story's heading and everything inside it"):
            expect(self.text).to(contain("plain-english-gwt-steps"))

    with context("anchored to a story whose scenarios its sub-epic's scenarios file holds"):
        with before.all:
            self.text = self.answer("Find Book id:sell-books/browse-books/find-book")

        with it("should name that scenarios file at the story's heading"):
            expect(self.text).to(contain(f"to change something inside it, change {_CANVAS_SUB_EPIC_FILE}#L3"))

        with it("should name the story map's line of the story for a rename"):
            expect(self.text).to(contain(f"to rename it, change both .context/story-map.md#L7 under the stories-story-map rules and {_CANVAS_SUB_EPIC_FILE}#L3"))

    with context("anchored to a story with no scenarios file yet"):
        with before.all:
            self.text = self.answer("Return Book id:sell-books/browse-books/return-book")

        with it("should name the story map's line, under the story map's rules, to rename it"):
            expect(self.text).to(contain("to rename it, change .context/story-map.md#L9 under the stories-story-map rules"))

        with it("should say a change inside the story writes its scenarios file under the scenarios rules"):
            expect(self.text).to(contain("no scenarios file holds it yet: a change inside it writes one under the stories-scenarios rules"))

    with context("anchored to a scenario its sub-epic's scenarios file holds"):
        with before.all:
            self.text = self.answer("Find a book by its title id:sell-books/browse-books/find-book/find-a-book-by-its-title")

        with it("should name that scenarios file at the scenario's heading"):
            expect(self.text).to(contain(f"change {_CANVAS_SUB_EPIC_FILE}#L5"))

    with context("anchored to an outline's row, by its example's name"):
        with before.all:
            self.text = self.answer("three copies id:sell-books/browse-books/browse-book-list/order-a-number-of-copies/three-copies")

        with it("should name the example and its outline, at the line of its row"):
            expect(self.text).to(contain("Outline example 'three copies' of scenario 'Order a number of copies'", f"{_CANVAS_STORY_FILE}#L20"))

    with context("anchored to a step an outline fills with its row"):
        with before.all:
            self.text = self.answer("When the Customer orders 3 copies id:sell-books/browse-books/browse-book-list/order-a-number-of-copies/step-2")

        with it("should name the outline's step the filled words say"):
            expect(self.text).to(contain("Step 'When the Customer orders <copies> copies' of scenario 'Order a number of copies'"))

    with context("anchored to a row whose path names nothing on the story map"):
        with before.all:
            self.refusal = _refusal_of(lambda: self.answer("Given a step nobody wrote id:sell-books/browse-books/browse-book-list/list-every-book/step-9"))

        with it("should refuse, naming the anchor"):
            expect(self.refusal).to(be_a(RecipeLineFailed))
            expect(str(self.refusal)).to(contain("AnchorNamesNoStory", "a step nobody wrote"))

    with context("anchored by a row's words alone, with no path"):
        with before.all:
            self.refusal = _refusal_of(lambda: self.answer("List every book"))

        with it("should refuse rather than find the scenario by its words"):
            expect(self.refusal).to(be_a(RecipeLineFailed))
            expect(str(self.refusal)).to(contain("AnchorCarriesNoPath", "List every book"))

    with context("anchored to a row's path, whatever words the row shows"):
        with before.all:
            self.text = self.answer("Story explorer › row 3 of 12\nSome other words id:sell-books/browse-books/browse-book-list/list-every-book")

        with it("should name the node at the path"):
            expect(self.text).to(contain("Scenario 'List every book' of story 'Browse Book List'", f"{_CANVAS_STORY_FILE}#L3"))

    # Exploratory testing, ember-05: a canvas published at one form of its address is commented on at the other.
    with context("given in Claude Code's form of the address the canvas was published at"):
        with before.all:
            self.text = AgentInstructions.for_callable(Render.answer_board_comment, self.action).expand(
                {"board": _CANVAS_LINK.replace("claude.ai/artifact", "claude.ai/code/artifact"), "anchor": "List every book id:sell-books/browse-books/browse-book-list/list-every-book"}).instructions

        with it("should name the scenario and the line of its heading"):
            expect(self.text).to(contain(f"{_CANVAS_STORY_FILE}#L3"))

    with context("with no anchor"):
        with before.all:
            self.refusal = _refusal_of(lambda: self.answer(""))

        with it("should refuse, asking for the row the comment sits on"):
            expect(self.refusal).to(be_a(RecipeLineFailed))
            expect(str(self.refusal)).to(contain("CanvasCommentNeedsAnchor", "pass anchor"))


# Exploratory testing, wren-06: a comment answered once, then answered again after the scenarios file changed on disk,
# was answered from the graph as it was first read: it named a line that no longer held the step, and refused the step's
# new wording.
with description("A comment on a published design canvas, after the scenarios file it names changed on disk") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = _canvas_project()
        self.action = Render().for_call(ToolCall({}, self.project.root))
        self.answer = lambda anchor: AgentInstructions.for_callable(Render.answer_board_comment, self.action).expand(
            {"board": _CANVAS_LINK, "anchor": anchor}).instructions
        self.answer("List every book id:sell-books/browse-books/browse-book-list/list-every-book")
        scenarios = self.project.root / _CANVAS_STORY_FILE
        scenarios.write_text(scenarios.read_text(encoding="utf-8").replace(
            "*Given* the ++shelf++ holds ++two books++",
            "*Given* the **Customer** is signed in\n*And* the ++shelf++ holds ++three books++"), encoding="utf-8")
        self.reworded = self.answer("And the shelf holds three books id:sell-books/browse-books/browse-book-list/list-every-book/step-1/step-1")
        self.added = self.answer("Given the Customer is signed in id:sell-books/browse-books/browse-book-list/list-every-book/step-1")

    with after.all:
        self.project.close()
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with it("should name the step by its new wording, at the line that holds it now"):
        expect(self.reworded).to(contain(f"change {_CANVAS_STORY_FILE}#L6"))

    with it("should name a step added above it at its own line"):
        expect(self.added).to(contain(f"change {_CANVAS_STORY_FILE}#L5"))


# Exploratory testing, wren-06b: the published canvas shows a step in the words it was published with, so a comment's
# anchor carries them; once the step was reworded and the graph read the file again, those words named nothing and the
# comment was refused.
with description("A comment on a published design canvas quoting a step reworded since it was published") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = _canvas_project()
        self.action = Render().for_call(ToolCall({}, self.project.root))
        self.answer = lambda anchor: AgentInstructions.for_callable(Render.answer_board_comment, self.action).expand(
            {"board": _CANVAS_LINK, "anchor": anchor}).instructions
        # The step is at its place in its scenario, which it keeps when it is reworded: the one thing the comment's step is matched by.
        scenarios = self.project.root / _CANVAS_STORY_FILE
        self.answer("List every book id:sell-books/browse-books/browse-book-list/list-every-book")
        published = self.project.root / "ux/design-canvas/version-1/project" / GRAPH_SCRIPT
        published.write_text(CanvasGraph(self.action.graph).script(), encoding="utf-8")
        scenarios.write_text(scenarios.read_text(encoding="utf-8").replace(
            "# Story: Browse Book List\n", "# Story: Browse Book List\n\nThe books a customer can browse.\n").replace(
            "*When* the **Customer** opens the book list", "*When* the **Customer** browses the shelf"), encoding="utf-8")
        self.text = self.answer("When the Customer opens the book list id:sell-books/browse-books/browse-book-list/list-every-book/step-2")
        self.refusal = _refusal_of(lambda: self.answer("When the Customer burns the books id:sell-books/browse-books/browse-book-list/list-every-book/step-9"))

    with after.all:
        self.project.close()
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with it("should name the step as it is worded now, at the line that holds it now"):
        expect(self.text).to(contain(
            "Step 'When the Customer browses the shelf' of scenario 'List every book'", f"change {_CANVAS_STORY_FILE}#L8"))

    with it("should say the step was reworded since the canvas was published, matched by its path"):
        expect(self.text).to(contain(
            "The canvas shows 'When the Customer opens the book list'", "the step is reworded since", "matched by its path sell-books/browse-books/browse-book-list/list-every-book/step-2"))

    with it("should still refuse a path neither the canvas nor the story map holds"):
        expect((type(self.refusal), "AnchorNamesNoStory" in str(self.refusal))).to(equal((RecipeLineFailed, True)))


# Card 3c459f46946b: a published canvas version keeps the graph it was drawn with, in the shape of the code that drew it.
# A newer shape makes the working copy's graph.json be read again; a version already published is never drawn again, so
# its steps are read from it whatever shape it was saved in.
with description("A comment on a published design canvas whose graph was saved in an older shape") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        self.project = _canvas_project()
        self.action = Render().for_call(ToolCall({}, self.project.root))
        self.answer = lambda anchor: AgentInstructions.for_callable(Render.answer_board_comment, self.action).expand(
            {"board": _CANVAS_LINK, "anchor": anchor}).instructions
        scenarios = self.project.root / _CANVAS_STORY_FILE
        self.answer("List every book id:sell-books/browse-books/browse-book-list/list-every-book")
        published = self.project.root / "ux/design-canvas/version-1/project" / GRAPH_SCRIPT
        script = CanvasGraph(self.action.graph).script()
        published.write_text(script.replace(f'"version":{SAVED_SHAPE_VERSION},', f'"version":{SAVED_SHAPE_VERSION - 1},', 1), encoding="utf-8")
        self.older = f'"version":{SAVED_SHAPE_VERSION - 1},' in published.read_text(encoding="utf-8")
        scenarios.write_text(scenarios.read_text(encoding="utf-8").replace(
            "*When* the **Customer** opens the book list", "*When* the **Customer** browses the shelf"), encoding="utf-8")
        self.text = self.answer("When the Customer opens the book list id:sell-books/browse-books/browse-book-list/list-every-book/step-2")

    with after.all:
        self.project.close()
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with it("should hold a graph saved in the shape before this code's"):
        expect(self.older).to(be_true)

    with it("should still say the step was reworded since the canvas was published, matched by its path"):
        expect(self.text).to(contain("The canvas shows 'When the Customer opens the book list'", "the step is reworded since"))
