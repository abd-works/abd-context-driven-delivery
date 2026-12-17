from __future__ import annotations

import html
import json
import logging
import re
import sys
from pathlib import Path

from expects import be_empty, equal, expect, start_with

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.actions.render.render import Render  # noqa: E402
from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering  # noqa: E402
from cdd_guidance.practices.ddd.ddd import Ddd  # noqa: E402
from cdd_guidance.practices.stories.stories import Stories  # noqa: E402
from cdd_guidance.practices.ux.ux import Ux  # noqa: E402
from harness.graph.drawn_mark import DrawnMark  # noqa: E402
from harness.guidance.kept_document import KeptDocument  # noqa: E402
from harness.markdown.format import Format, SourceDocument  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, given, scenario, story, then, when  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from node_edit_examples import (  # noqa: E402
    AGGREGATE_CODE, AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT, BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, CLASS_CODE, CLASS_CODE_TEXT, CLASS_MEMBERS_MODEL_TEXT, CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_USER, CLASS_USER_TEXT,
    DOMAIN_MODEL, DOMAIN_MODEL_TEXT, DOMAIN_MODEL_TWO_AGGREGATES_TEXT, STORY_MAP, STORY_MAP_TEXT, UX_MAP, UX_MAP_TEXT,
)

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Write Edits To Active Formats
# Map: ../../../../.context/story-map.md
# Scenarios: write_node_edit_to_drawio_story.test.md#story-write-node-edit-to-drawio

SESSION = "write-drawio"
SESSION_FILE = f".sessions/{SESSION}/session.json"
TOOLSETS = (
    "space.session.sessions:Sessions",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "harness.graph.graph:Graph",
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass",
    "cdd_guidance.practices.ddd.model.nodes:Aggregate",
    "cdd_guidance.practices.ddd.model.nodes:BoundedContext",
    "cdd_guidance.practices.ux.model.nodes:Screen",
)
STORY_MAP_DRAWING = ".context/story-map.drawio"
CLASS_MODEL_DRAWING = "harness/graph/.context/change-log-persistence-model.drawio"
DOMAIN_MODEL_DRAWING = ".context/domain-model.drawio"
BOUNDED_CONTEXT_MAP_DRAWING = ".context/bounded-context-map.drawio"
UX_MAP_DRAWING = "ux/ux.drawio"
# Where a domain model's drawing names the aggregate Order or a card drawn inside it: a cell's id, or an arrow's end.
ADD_BOOK = "sell-books/fill-cart/add-book"
ORDER_DRAWN = re.compile(r'(?<![\w-])(?:id|source|target)="(?:aggregate-ordering-custom-order"|ordering-custom-order--)')


class DrawioProject:
    """A throwaway project holding one practice's file and the drawing its drawio format renders of it, whose node
    tools run on a cdd server's toolsets as an agent's chat calls them, with drawio chosen beside the file's own format
    for the fidelity that writes both."""

    def __init__(self, file: str, text: str, drawing: str, drawn: str, practice: str, fidelity: str) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / SESSION
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        self.drawing, self.drawn = drawing, drawn
        self._file, self._fidelity = file, f"{practice.replace('_', '-')}-{fidelity.replace('_', '-')}"
        for path, written in ((file, text), (drawing, drawn)):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(written, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})
        own = Format.from_extension(Path(file).suffix)
        # A format no person picks, such as a UX map's JSON, is written whatever is chosen, so only drawio is chosen.
        for chosen in ((own.name, "drawio") if own.is_offered else ("drawio",)):
            self.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": practice, "fidelity": fidelity, "format": chosen, "is_chosen": True})

    def rendered(self) -> DrawioProject:
        """The project with its drawing drawn by the Render action, as a person asks for one: each cell linked to where
        its node is written, which a drawing made of the file's text alone, with no graph, cannot say."""
        source = Format.from_extension(Path(self._file).suffix).name
        Render().for_call(ToolCall({"session": SESSION}, self.root)).render(self._fidelity, format="drawio", paths=[self._file], source=source)
        self.drawn = self.written
        return self

    def with_code(self, files: dict[str, str], practice: str, fidelity: str) -> DrawioProject:
        """The project with the code files that declare its nodes, and python chosen for fidelity, the practice's
        fidelity that writes code, so the graph reads those nodes from their code."""
        for path, written in files.items():
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            (self.root / path).write_text(written, encoding="utf-8")
        self.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": practice, "fidelity": fidelity, "format": "python", "is_chosen": True})
        return self

    def call_from_chat(self, tool: str, **arguments: str) -> dict:
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call."""
        answered = self.server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    @property
    def written(self) -> str:
        return (self.root / self.drawing).read_text(encoding="utf-8")

    def documented(self, drawing: str) -> str:
        """drawing keeping as its document the model file as it holds it now, as every edit's draw keeps it (card
        76b4ee2bb43f)."""
        now = SourceDocument(Format.from_extension(Path(self._file).suffix), (self.root / self._file).read_text(encoding="utf-8"))
        return KeptDocument(Format("drawio")).with_document(drawing, now)

    @property
    def drawio_passed(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.lowest_position_of("drawio")

    @property
    def last_change(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.last_position


class FailuresTold(logging.Handler):
    """What the server's log is told of each write a format failed, which a graph whose session has no live chat tells
    there instead of the chat."""

    def __init__(self) -> None:
        super().__init__()
        self.told: list[str] = []
        logging.getLogger("harness.graph.write_failures").addHandler(self)

    def emit(self, record: logging.LogRecord) -> None:
        self.told.append(record.getMessage())


def cell_of(drawing: str, cell_id: str) -> str:
    """What drawing writes for the cell with cell_id, up to the next cell; empty when it draws none."""
    found = re.search(rf'<(?:mxCell|UserObject)\b[^<]*?\bid="{re.escape(cell_id)}".*?(?=<mxCell\b|<UserObject\b|</root>)', drawing, re.DOTALL)
    return found.group(0) if found else ""


def cells_in(drawing: str) -> list[str]:
    """What drawing writes for each of its cells, in order. The cell that holds the others is left out: the Render action
    keeps the file it drew from on it, which an edit takes off, since the file then says something else."""
    cells = re.findall(r"<(?:mxCell|UserObject)\b[^<]*?\bid=.*?(?=<(?:mxCell|UserObject)\b[^<]*?\bid=|</root>)", drawing, re.DOTALL)
    return [cell.strip() for cell in cells[1:]]


def label_of(drawing: str, cell_id: str) -> str:
    """The label drawing writes on the cell with cell_id, as draw.io shows it: its html read back from the XML."""
    found = re.search(r'(?:value|label)="([^"]*)"', cell_of(drawing, cell_id))
    return html.unescape(found.group(1)) if found else ""


def members_drawn(drawing: str) -> str:
    """The label of the class ChangeLog's cell in drawing, which lists its members."""
    return re.search(r'(?:value|label)="([^"]*)"', cell_of(drawing, "change-log-persistence-model--changelog")).group(1)


def without_cells(drawing: str, *cell_ids: str) -> str:
    """drawing without the lines of each cell whose id is one of cell_ids, every other line as it was."""
    for cell_id in cell_ids:
        drawing = re.sub(rf'[ \t]*<(mxCell|UserObject)\b[^>]*?\bid="{re.escape(cell_id)}"(?:[^>]*?/>|[^>]*>.*?</\1>)[ \t]*\n?', "", drawing, count=1, flags=re.DOTALL)
    return drawing


def story_drawn(drawing: str, name: str):
    """The story called name as the Stories drawio format reads drawing back."""
    read = Stories().formats.adapter_class("drawio")().parse(drawing)
    return next(story for story in read.descendants.stories() if story.name == name)


def cells_but(drawing: str, path: str) -> list[str]:
    """What drawing writes for each of its cells but those drawn for the node at path or a node under it."""
    return [cell for cell in cells_in(drawing) if not re.search(rf'\bid="{re.escape(path)}(?:/[^"]*)?"', cell)]


def marked(drawing: str) -> str:
    """drawing as a tool writes it: carrying the mark of a tool's draw of it as it is (*DrawnMark*), which every draw an
    edit writes carries, so a person's later edit of the file is told from it (bd8dc75f2)."""
    return DrawnMark(drawing).marked


def drawn_by(practice: type, text: str, written_in: str = "markdown") -> str:
    """text, written in the practice's format written_in, by default markdown, as the practice's drawio format renders
    it."""
    formats = practice().formats
    return formats.adapter_class("drawio")().render(formats.adapter_class(written_in)().parse(text))


# Story: Write Node Edit To Drawio
# Actor: Agent
with story("Write Node Edit To Drawio"):
    with scenario("Each practice writes its node's edit on the node's own lines in its drawio file | Stories | story Add Book | .context/story-map.drawio"):
        with given("the drawio format is active for the Stories practice"):
            self.project = DrawioProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_DRAWING, drawn_by(Stories, STORY_MAP_TEXT), "stories", "story_map").rendered()
        with and_(".context/story-map.drawio holds the story Add Book on its own lines"):
            pass
        with when("the Agent renames the story Add Book through its node tool"):
            # Agent -> story.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> DrawnCells.renamed(old_id, new_id, label) -> ChangeLog.passed("drawio")
            self.project.call_from_chat("story.rename", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", name="Add Title")
        with then(".context/story-map.drawio holds the new name on the story's own lines"):
            expect(label_of(self.project.written, "sell-books/fill-cart/add-title")).to(equal("Add Title"))
        with and_("every other line of .context/story-map.drawio is as it was"):
            moved = self.project.drawn.replace('"sell-books/fill-cart/add-book', '"sell-books/fill-cart/add-title').replace('label="Add Book" link="story-map.md#s-shopper----add-book"', 'label="Add Title" link="story-map.md#s-shopper----add-title"')
            expect(cells_in(self.project.written)).to(equal(cells_in(moved)))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("A story removed is taken off the drawing"):
        with given("the drawio format is active for the Stories practice"):
            self.project = DrawioProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_DRAWING, drawn_by(Stories, STORY_MAP_TEXT), "stories", "story_map").rendered()
        with and_(".context/story-map.drawio holds the story Remove Book on its own lines"):
            expect(cell_of(self.project.written, "sell-books/fill-cart/remove-book")).not_to(be_empty)
        with when("the Agent removes the story Remove Book through its node tool"):
            # Agent -> story.remove -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   (DrawnBefore kept on the change) -> StoryNode.drawn_in -> RemovalWritten.written_in -> DrawnAgain.taken_out
            #   -> OpenedStoryMap.slice_taken_out -> ChangeLog.passed("drawio")
            self.project.call_from_chat("story.remove", file=STORY_MAP, read_path="sell-books/fill-cart/remove-book")
        with then(".context/story-map.drawio no longer draws the story Remove Book"):
            expect(cell_of(self.project.written, "sell-books/fill-cart/remove-book")).to(be_empty)
        with and_("it still draws the story Add Book"):
            expect(cell_of(self.project.written, "sell-books/fill-cart/add-book")).not_to(be_empty)
        with and_("the drawio format has passed the removal in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its drawio file | Clean Engineering | class ChangeLog | harness/graph/.context/change-log-persistence-model.drawio"):
        with given("the drawio format is active for the Clean Engineering practice"):
            self.project = DrawioProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_DRAWING, drawn_by(CleanEngineering, CLASS_MODEL_TEXT), "clean_engineering", "model").rendered()
        with and_("harness/graph/.context/change-log-persistence-model.drawio holds the class ChangeLog on its own lines"):
            pass
        with when("the Agent renames the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> MarkdownOoadClass.cell_id_of -> DrawnCells.renamed(old_id, new_id, old_name, new_name) -> ChangeLog.passed("drawio")
            self.project.call_from_chat("ooad-class.rename", file=CLASS_MODEL, read_path="change-log", name="ChangeJournal")
        with then("harness/graph/.context/change-log-persistence-model.drawio holds the new name on the class's own lines"):
            expect("ChangeJournal" in cell_of(self.project.written, "change-log-persistence-model--changejournal")).to(equal(True))
        with and_("every other line of harness/graph/.context/change-log-persistence-model.drawio is as it was"):
            expect(cell_of(self.project.written, "change-log-persistence-model--nodechange")).to(equal(cell_of(self.project.drawn, "change-log-persistence-model--nodechange")))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its drawio file | DDD | aggregate Order | .context/domain-model.drawio"):
        with given("the drawio format is active for the DDD practice"):
            self.project = DrawioProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, DOMAIN_MODEL_DRAWING, drawn_by(Ddd, DOMAIN_MODEL_TEXT), "ddd", "model").rendered()
        with and_(".context/domain-model.drawio holds the aggregate Order on its own lines"):
            pass
        with when("the Agent renames the aggregate Order through its node tool"):
            # Agent -> aggregate.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> Aggregate.cell_id_of, Aggregate.inner_cell_ids_of -> DrawnCells.renamed(old_id, new_id, old_name, new_name, inside)
            #   -> ChangeLog.passed("drawio")
            self.project.call_from_chat("aggregate.rename", file=DOMAIN_MODEL, read_path="ordering/order", name="Purchase")
        with then(".context/domain-model.drawio holds the new name on the aggregate's own lines"):
            expect('value="Purchase"' in cell_of(self.project.written, "aggregate-ordering-custom-purchase")).to(equal(True))
        with and_("every other line of .context/domain-model.drawio is as it was"):
            # The cards of the aggregate's classes take ids under its new name, as the next render gives them.
            moved = self.project.drawn.replace('"aggregate-ordering-custom-order"', '"aggregate-ordering-custom-purchase"').replace('value="Order" style="rounded=1', 'value="Purchase" style="rounded=1').replace('"ordering-custom-order--', '"ordering-custom-purchase--')
            # Each card names the aggregate it is drawn in by its new name too.
            moved = re.sub(r"(module=Ordering \| custom \S+ )Order;", r"\1Purchase;", moved)
            expect(cells_in(self.project.written)).to(equal(cells_in(moved)))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its drawio file | DDD | bounded context Ordering | .context/bounded-context-map.drawio"):
        with given("the drawio format is active for the DDD practice"):
            self.project = DrawioProject(BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, BOUNDED_CONTEXT_MAP_DRAWING, drawn_by(Ddd, BOUNDED_CONTEXT_MAP_TEXT), "ddd", "bounded_context")
        with and_(".context/bounded-context-map.drawio holds the bounded context Ordering on its own lines"):
            pass
        with when("the Agent renames the bounded context Ordering through its node tool"):
            # Agent -> bounded-context.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> the drawio adapter's render of the renamed node over its cells -> ChangeLog.passed("drawio")
            self.project.call_from_chat("bounded-context.rename", file=BOUNDED_CONTEXT_MAP, read_path="ordering", name="Sales")
        with then(".context/bounded-context-map.drawio holds the new name on the bounded context Ordering's own lines"):
            # The context's cell, its id from its new path, labels it by its new name.
            expect(label_of(self.project.written, "sales-custom")).to(start_with('<b style="font-size: 14px;">Sales | custom</b>'))
        with and_("every other line of .context/bounded-context-map.drawio is as it was"):
            # The drawing is what the drawio adapter renders of the renamed map, cell for cell.
            expect(self.project.written).to(equal(marked(drawn_by(Ddd, BOUNDED_CONTEXT_MAP_TEXT.replace("## Ordering | custom\n", "## Sales | custom\n")))))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its drawio file | DDD | aggregate Order | .context/bounded-context-map.drawio"):
        with given("the drawio format is active for the DDD practice"):
            self.project = DrawioProject(BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, BOUNDED_CONTEXT_MAP_DRAWING, drawn_by(Ddd, BOUNDED_CONTEXT_MAP_TEXT), "ddd", "bounded_context")
        with and_(".context/bounded-context-map.drawio holds the aggregate Order on its own lines"):
            pass
        with when("the Agent renames the aggregate Order through its node tool"):
            # Agent -> aggregate.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> the drawio adapter's render of the renamed node over its cells -> ChangeLog.passed("drawio")
            self.project.call_from_chat("aggregate.rename", file=BOUNDED_CONTEXT_MAP, read_path="ordering/order", name="Purchase")
        with then(".context/bounded-context-map.drawio holds the new name on the aggregate Order's own lines"):
            # The aggregate's cell, nested in its context's and labelled by its whole path, labels it by its new name.
            expect(label_of(self.project.written, "ordering-custom-purchase")).to(start_with('<b style="font-size: 14px;">Ordering | custom/Purchase</b>'))
        with and_("every other line of .context/bounded-context-map.drawio is as it was"):
            # The drawing is what the drawio adapter renders of the renamed map, cell for cell.
            expect(self.project.written).to(equal(marked(drawn_by(Ddd, BOUNDED_CONTEXT_MAP_TEXT.replace("### Order\n", "### Purchase\n")))))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its drawio file | UX | screen Story Map | .context/information-architecture.drawio"):
        with given("the drawio format is active for the UX practice"):
            self.project = DrawioProject(UX_MAP, UX_MAP_TEXT, UX_MAP_DRAWING, drawn_by(Ux, UX_MAP_TEXT, "json"), "ux", "ia")
        with and_("ux/ux.drawio holds the screen Catalog on its own lines"):
            pass
        with when("the Agent renames the screen Catalog through its node tool"):
            # Agent -> screen.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> Screen.cell_id_of, Screen.redrawn_cell_ids_of -> DrawnCells.renamed(old_id, new_id, old_name, new_name)
            #   -> Screen.joined_cell_ids_renamed -> DrawnCells.moved(old_id, new_id) -> ChangeLog.passed("drawio")
            self.project.call_from_chat("screen.rename", file=UX_MAP, read_path="ordering/catalog", name="Story Map")
        with then("ux/ux.drawio holds the new name on the screen's own lines, on the detailed page and on the site map"):
            expect(('value="Story Map"' in cell_of(self.project.written, "screen/ordering/story-map"), 'value="Story Map"' in cell_of(self.project.written, "flow/ordering/story-map"))).to(equal((True, True)))
        with and_("every other line of ux/ux.drawio is as it was"):
            # The cells drawn inside the screen take ids under its new path, and the arrows of the transitions joining
            # it ids from the screens' new paths, on both pages, as the next render gives them.
            moved = (
                self.project.drawn.replace('"screen/ordering/catalog', '"screen/ordering/story-map').replace('"flow/ordering/catalog"', '"flow/ordering/story-map"')
                .replace('transition/ordering/catalog/to/', 'transition/ordering/story-map/to/').replace('/to/ordering/catalog"', '/to/ordering/story-map"')
                .replace('value="Catalog"', 'value="Story Map"')
            )
            # The site map's note of the top nav names its destinations by the screens' new names and paths too.
            moved = re.sub(r"(Destinations:&lt;/b&gt; )Catalog", r"\1Story Map", moved).replace("uxPaths=catalog,", "uxPaths=story-map,")
            arrows = [cell_of(self.project.written, f"{page}transition/ordering/story-map/to/ordering/cart") for page in ("", "site-")]
            expect((self.project.written, all('edge="1"' in arrow for arrow in arrows))).to(equal((marked(moved), True)))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("A class's member edit is drawn again in its drawio file from the class the graph holds | takes off | operation | append(change: NodeChange): NodeChange | without append | harness/graph/.context/change-log-persistence-model.drawio"):
        with given("the drawio format is active for the Clean Engineering practice's model"):
            self.project = DrawioProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, CLASS_MODEL_DRAWING, drawn_by(CleanEngineering, CLASS_MEMBERS_MODEL_TEXT), "clean_engineering", "model").rendered()
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class ChangeLog with its operation append(change: NodeChange): NodeChange, which harness/graph/.context/change-log-persistence-model.drawio draws"):
            pass
        with when("the Agent takes off the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool"):
            # Agent -> ooad-class.remove_member -> PersistentNode.rendered (markdown) -> PersistentNode.write_in("drawio", change)
            #   -> PersistentNode._drawn_again -> DrawnAgain.drawn_from_graph -> ChangeLog.passed("drawio")
            self.project.call_from_chat("ooad-class.remove_member", file=CLASS_MODEL, read_path="change-log", member="change-log/append")
        with then("the cell of the class ChangeLog in harness/graph/.context/change-log-persistence-model.drawio lists its members as its drawio format renders the class without append, every other cell and its place as it was"):
            expect(members_drawn(self.project.written)).to(equal(members_drawn(drawn_by(CleanEngineering, CLASS_MEMBERS_MODEL_TEXT.replace('+ append(change: NodeChange): NodeChange\n', '')))))
            expect(cell_of(self.project.written, "change-log-persistence-model--nodechange")).to(equal(cell_of(self.project.drawn, "change-log-persistence-model--nodechange")))
        with and_("the drawio format has passed the edit in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("A class's member edit is drawn again in its drawio file from the class the graph holds | renames to add | operation | append(change: NodeChange): NodeChange | holding add(change: NodeChange): NodeChange | harness/graph/.context/change-log-persistence-model.drawio"):
        with given("the drawio format is active for the Clean Engineering practice's model"):
            self.project = DrawioProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, CLASS_MODEL_DRAWING, drawn_by(CleanEngineering, CLASS_MEMBERS_MODEL_TEXT), "clean_engineering", "model").rendered()
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class ChangeLog with its operation append(change: NodeChange): NodeChange, which harness/graph/.context/change-log-persistence-model.drawio draws"):
            pass
        with when("the Agent renames to add the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename_member -> PersistentNode.rendered (markdown) -> PersistentNode.write_in("drawio", change)
            #   -> PersistentNode._drawn_again -> DrawnAgain.drawn_from_graph -> ChangeLog.passed("drawio")
            self.project.call_from_chat("ooad-class.rename_member", file=CLASS_MODEL, read_path="change-log", member="change-log/append", name="add")
        with then("the cell of the class ChangeLog in harness/graph/.context/change-log-persistence-model.drawio lists its members as its drawio format renders the class holding add(change: NodeChange): NodeChange, every other cell and its place as it was"):
            expect(members_drawn(self.project.written)).to(equal(members_drawn(drawn_by(CleanEngineering, CLASS_MEMBERS_MODEL_TEXT.replace('+ append(', '+ add(')))))
            expect(cell_of(self.project.written, "change-log-persistence-model--nodechange")).to(equal(cell_of(self.project.drawn, "change-log-persistence-model--nodechange")))
        with and_("the drawio format has passed the edit in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice takes its removed node off its drawio file | Clean Engineering | class NodeChange | harness/graph/.context/change-log-persistence-model.drawio"):
        with given("the drawio format is active for the Clean Engineering practice"):
            self.project = DrawioProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_DRAWING, drawn_by(CleanEngineering, CLASS_MODEL_TEXT), "clean_engineering", "model").rendered()
        with and_("harness/graph/.context/change-log-persistence-model.drawio draws the class NodeChange"):
            expect(cell_of(self.project.written, "change-log-persistence-model--nodechange")).not_to(be_empty)
        with when("the Agent removes the class NodeChange through its node tool"):
            # Agent -> ooad-class.remove -> PersistentNode.removed (DrawnBefore of the drawing's ids, before it leaves the
            #   graph) -> PersistentNode.write_in("drawio", change) -> RemovalWritten.written_in -> DrawnAgain.taken_out
            #   -> ChangeLog.passed("drawio")
            self.project.call_from_chat("ooad-class.remove", file=CLASS_MODEL, read_path="node-change")
        with then("`harness/graph/.context/change-log-persistence-model.drawio` no longer draws the class NodeChange, nor anything drawn inside it or joining it, and keeps the model document as the file holds it now, every other line as it was"):
            expect(self.project.written).to(equal(marked(self.project.documented(without_cells(self.project.drawn, "change-log-persistence-model--nodechange")))))
        with and_("the drawio format has passed the removal in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice draws its added node in its drawio file | Clean Engineering | class ChangeEntry after class ChangeLog | harness/graph/.context/change-log-persistence-model.drawio"):
        with given("the drawio format is active for the Clean Engineering practice"):
            self.project = DrawioProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_DRAWING, drawn_by(CleanEngineering, CLASS_MODEL_TEXT), "clean_engineering", "model").rendered()
        with when("the Agent adds the class ChangeEntry after the class ChangeLog through its node tool"):
            # Agent -> ooad-class.new_class_after -> PersistentNode.put_after -> PersistentNode.write_in("drawio", change)
            #   -> PersistentNode._drawn_again -> DrawnAgain.drawn_from_graph (GraphClassModel) -> ChangeLog.passed("drawio")
            self.project.call_from_chat("ooad-class.new_class_after", file=CLASS_MODEL, read_path="change-log", name="ChangeEntry")
        with then("harness/graph/.context/change-log-persistence-model.drawio draws the class ChangeEntry in a cell of its own"):
            expect("ChangeEntry" in cell_of(self.project.written, "change-log-persistence-model--changeentry")).to(equal(True))
        with and_("every cell the drawing drew before is where it was"):
            for drawn in ("change-log-persistence-model--changelog", "change-log-persistence-model--nodechange"):
                expect(cell_of(self.project.written, drawn)).to(equal(cell_of(self.project.drawn, drawn)))
        with and_("the drawio format has passed the addition in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node in its node's cell in its drawio file | Clean Engineering | stereotype Value Object | class NodeChange | harness/graph/.context/change-log-persistence-model.drawio"):
        with given("the drawio format is active for the Clean Engineering practice"):
            self.project = DrawioProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_DRAWING, drawn_by(CleanEngineering, CLASS_MODEL_TEXT), "clean_engineering", "model").rendered()
        with when("the Agent marks the class NodeChange a Value Object through its node tool"):
            # Agent -> ooad-class.set_stereotypes -> PersistentNode.rendered -> PersistentNode.write_in("drawio", change)
            #   -> PersistentNode._drawn_again -> DrawnAgain.drawn_from_graph -> ChangeLog.passed("drawio")
            self.project.call_from_chat("ooad-class.set_stereotypes", file=CLASS_MODEL, read_path="node-change", stereotypes=["Value Object"])
        with then("the cell of the class NodeChange shows the stereotype Value Object in its label"):
            expect("&amp;lt;&amp;lt;Value Object&amp;gt;&amp;gt;" in cell_of(self.project.written, "change-log-persistence-model--nodechange")).to(equal(True))
        with and_("the cell of the class ChangeLog is as it was"):
            expect(cell_of(self.project.written, "change-log-persistence-model--changelog")).to(equal(cell_of(self.project.drawn, "change-log-persistence-model--changelog")))
        with and_("the drawio format has passed the stereotype in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on its node's cell in its drawio file | Stories | kind system | story Add Book | .context/story-map.drawio"):
        with given("the drawio format is active for the Stories practice"):
            self.project = DrawioProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_DRAWING, drawn_by(Stories, STORY_MAP_TEXT), "stories", "story_map").rendered()
        with when("the Agent marks the story Add Book with the kind system through its node tool"):
            # Agent -> story.change_kind -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> StoryNode.lines_written_in (Story.writes_edit_in: drawn again) -> OpenedStoryMap.drawn_again
            #   -> ChangeLog.passed("drawio")
            self.project.call_from_chat("story.change_kind", file=STORY_MAP, read_path=ADD_BOOK, kind="system")
        with then("the cell of the story Add Book in .context/story-map.drawio shows the kind system"):
            expect(story_drawn(self.project.written, "Add Book").story_type.value).to(equal("system"))
        with and_("every other cell is as it was"):
            expect(cells_but(self.project.written, ADD_BOOK)).to(equal(cells_but(self.project.drawn, ADD_BOOK)))
        with and_("the drawio format has passed the kind in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on its node's cell in its drawio file | Stories | actor Clerk | story Add Book | .context/story-map.drawio"):
        with given("the drawio format is active for the Stories practice"):
            self.project = DrawioProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_DRAWING, drawn_by(Stories, STORY_MAP_TEXT), "stories", "story_map").rendered()
        with when("the Agent marks the story Add Book with the actor Clerk through its node tool"):
            # Agent -> story.change_actor -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> StoryNode.lines_written_in (Story.writes_edit_in: drawn again) -> OpenedStoryMap.drawn_again
            #   -> ChangeLog.passed("drawio")
            self.project.call_from_chat("story.change_actor", file=STORY_MAP, read_path=ADD_BOOK, actor="Clerk")
        with then("the cell of the story Add Book in .context/story-map.drawio shows the actor Clerk"):
            expect(story_drawn(self.project.written, "Add Book").actor).to(equal("Clerk"))
        with and_("every other cell is as it was"):
            expect(cells_but(self.project.written, ADD_BOOK)).to(equal(cells_but(self.project.drawn, ADD_BOOK)))
        with and_("the drawio format has passed the actor in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("A removal the drawing missed is taken off it by a later synch, the node already off the graph | Clean Engineering | class NodeChange | harness/graph/.context/change-log-persistence-model.drawio"):
        with given("the drawio format is switched off for the Clean Engineering practice's model"):
            self.project = DrawioProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_DRAWING, drawn_by(CleanEngineering, CLASS_MODEL_TEXT), "clean_engineering", "model").rendered()
            self.project.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": "clean_engineering", "fidelity": "model", "format": "drawio", "is_chosen": False})
        with and_("the Agent removed the class NodeChange, which the drawing still draws"):
            # Agent -> ooad-class.remove -> PersistentNode.persist -> PersistentNode._with_places_kept (the drawing and
            #   the cells that drew it, kept with the change while the node is on the graph) -> ChangeLog.append
            self.project.call_from_chat("ooad-class.remove", file=CLASS_MODEL, read_path="node-change")
            expect(cell_of(self.project.written, "change-log-persistence-model--nodechange")).not_to(be_empty)
        with when("the drawio format is switched on and the graph synchs it"):
            # graph.synch -> Graph._synched -> DrawingsCaughtUp.draw_next -> DrawnBefore.from_said -> DrawnAgain.taken_out
            #   -> ChangeLog.wrote("drawio")
            self.project.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": "clean_engineering", "fidelity": "model", "format": "drawio", "is_chosen": True})
            self.project.call_from_chat("graph.synch")
        with then("`harness/graph/.context/change-log-persistence-model.drawio` no longer draws the class NodeChange and keeps the model document as the file holds it now, every other line as it was"):
            expect(self.project.written).to(equal(marked(self.project.documented(without_cells(self.project.drawn, "change-log-persistence-model--nodechange")))))
        with and_("the drawio format has passed the removal in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("Each practice takes its removed node off its drawio file | DDD | aggregate Order | .context/domain-model.drawio"):
        with given("the drawio format is active for the DDD practice"):
            self.project = DrawioProject(DOMAIN_MODEL, DOMAIN_MODEL_TWO_AGGREGATES_TEXT, DOMAIN_MODEL_DRAWING, drawn_by(Ddd, DOMAIN_MODEL_TWO_AGGREGATES_TEXT), "ddd", "model")
        with when("the Agent removes the aggregate Order through its node tool"):
            # Agent -> aggregate.remove -> PersistentNode.removed (DrawnBefore of the drawing's ids, before it leaves the
            #   graph) -> PersistentNode.write_in("drawio") -> RemovalWritten.written_in -> DrawnAgain.taken_out
            self.project.call_from_chat("aggregate.remove", file=DOMAIN_MODEL, read_path="ordering/order")
        with then("`.context/domain-model.drawio` no longer draws the aggregate Order, nor anything drawn inside it or joining it, and keeps the model document as the file holds it now, every other line as it was"):
            expect(ORDER_DRAWN.findall(self.project.written)).to(be_empty)
        with and_("every other line of .context/domain-model.drawio is as it was"):
            taken = [cell for cell in re.findall(r'id="([^"]+)"', self.project.drawn) if cell == "aggregate-ordering-custom-order" or cell.startswith("ordering-custom-order--") or ORDER_DRAWN.search(cell_of(self.project.drawn, cell))]
            expect(self.project.written).to(equal(marked(self.project.documented(without_cells(self.project.drawn, *taken)))))
        with and_("the drawio format has passed the removal in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("A drawing that does not draw what an edit changes is left as it was | Clean Engineering | moves before | class NodeChange | harness/graph/.context/change-log-persistence-model.drawio"):
        with given("the drawio format is active for the Clean Engineering practice"):
            self.project = DrawioProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_DRAWING, drawn_by(CleanEngineering, CLASS_MODEL_TEXT), "clean_engineering", "model").rendered()
        with when("the Agent moves the class NodeChange before the class ChangeLog through its node tool"):
            # Agent -> ooad-class.move_before -> PersistentNode.write_in("drawio") -> a class diagram keeps no order of
            #   its classes, so nothing to write -> ChangeLog.passed("drawio")
            self.project.call_from_chat("ooad-class.move_before", file=CLASS_MODEL, read_path="node-change", other={"file": CLASS_MODEL, "read_path": "change-log"})
        with then("harness/graph/.context/change-log-persistence-model.drawio is as it was"):
            expect(self.project.written).to(equal(self.project.drawn))
        with and_("the drawio format has passed the move in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("A drawing that does not draw what an edit changes is left as it was | DDD | edits the description of | aggregate Order | .context/domain-model.drawio"):
        with given("the drawio format is active for the DDD practice"):
            self.project = DrawioProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, DOMAIN_MODEL_DRAWING, drawn_by(Ddd, DOMAIN_MODEL_TEXT), "ddd", "model").rendered()
        with when("the Agent edits the description of the aggregate Order through its node tool"):
            # Agent -> aggregate.edit_description -> PersistentNode.write_in("drawio") -> a domain model's drawing draws
            #   no description -> ChangeLog.passed("drawio")
            self.project.call_from_chat("aggregate.edit_description", file=DOMAIN_MODEL, read_path="ordering/order", description="Every order a shopper places.")
        with then(".context/domain-model.drawio is as it was"):
            expect(self.project.written).to(equal(self.project.drawn))
        with and_("the drawio format has passed the edit in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("A node read from its code is drawn in the drawing of the model that holds it | Clean Engineering | class ChangeLog | code | harness/graph/.context/change-log-persistence-model.drawio"):
        with given("the drawio format is active for the Clean Engineering practice's model, and its code format for its code"):
            self.project = DrawioProject(CLASS_MODEL, CLASS_MODEL_TEXT, CLASS_MODEL_DRAWING, drawn_by(CleanEngineering, CLASS_MODEL_TEXT), "clean_engineering", "model").rendered()
            self.project.with_code({CLASS_CODE: CLASS_CODE_TEXT, CLASS_USER: CLASS_USER_TEXT}, "clean_engineering", "code")
        with and_("harness/graph/.context/change-log-persistence-model.drawio holds the class ChangeLog its code declares"):
            pass
        with when("the Agent renames the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> PersistentNode._drawn_in (the drawing beside the class model, which writes the class's card)
            #   -> MarkdownOoadClass.cell_id_of -> DrawnCells.renamed -> ChangeLog.passed("drawio")
            self.project.call_from_chat("ooad-class.rename", file=CLASS_CODE, read_path="graph/change-log", name="ChangeJournal")
        with then("harness/graph/.context/change-log-persistence-model.drawio holds the new name on the class's own lines"):
            expect("ChangeJournal" in cell_of(self.project.written, "change-log-persistence-model--changejournal")).to(equal(True))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("A node read from its code is drawn in the drawing of the model that holds it | DDD | aggregate Order | tactics | .context/domain-model.drawio"):
        with given("the drawio format is active for the DDD practice's model, and its code format for its tactics"):
            self.project = DrawioProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, DOMAIN_MODEL_DRAWING, drawn_by(Ddd, DOMAIN_MODEL_TEXT), "ddd", "model").rendered()
            # The folder of the aggregate's code marks its bounded context with a card that names no owner.
            self.project.with_code({AGGREGATE_CODE: AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT: "# Ordering\n"}, "ddd", "tactics")
        with and_(".context/domain-model.drawio holds the aggregate Order its code declares"):
            pass
        with when("the Agent renames the aggregate Order through its node tool"):
            # Agent -> aggregate.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> PersistentNode._drawn_in (the drawing beside the domain model, which heads the aggregate)
            #   -> Aggregate.cell_id_of (its context's owner, kept from the domain model's heading) -> DrawnCells.renamed
            #   -> ChangeLog.passed("drawio")
            self.project.call_from_chat("aggregate.rename", file=DOMAIN_MODEL, read_path="ordering/order", name="Purchase")
        with then(".context/domain-model.drawio holds the new name on the aggregate's own lines"):
            expect('value="Purchase"' in cell_of(self.project.written, "aggregate-ordering-custom-purchase")).to(equal(True))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect(self.project.drawio_passed).to(equal(self.project.last_change))

    with scenario("A drawing that does not draw the node yet draws it under its new name"):
        with given("the drawio format is active for a practice whose drawing was rendered before the node was written"):
            # Stories, with a drawing rendered before the story Add Book was written on the map: no cell draws the
            # story, so the drawing is drawn again from the graph and draws it anew.
            without = STORY_MAP_TEXT.replace("### (S) Shopper --> Add Book\n", "")
            self.project = DrawioProject(STORY_MAP, STORY_MAP_TEXT, STORY_MAP_DRAWING, drawn_by(Stories, without), "stories", "story_map").rendered()
        with when("the Agent renames one of its nodes"):
            # Agent -> story.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("drawio", change)
            #   -> DrawnAgain.renamed (no cell to give a new id) -> the drawing drawn again from the graph
            #   -> ChangeLog.passed("drawio")
            self.project.call_from_chat("story.rename", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", name="Add Title")
        with then(".context/story-map.drawio draws the story under its new name"):
            expect('Add Title' in self.project.written).to(equal(True))
        with and_("the drawio format has passed the rename in the Change Log"):
            expect((self.project.drawio_passed, self.project.last_change)).to(equal((1, 1)))
