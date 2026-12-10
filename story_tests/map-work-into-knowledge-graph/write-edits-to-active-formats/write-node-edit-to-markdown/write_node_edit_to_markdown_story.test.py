from __future__ import annotations

import json
import logging
import sys
from pathlib import Path

from expects import be_empty, contain, equal, expect

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.data_class import data_of
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from harness.graph.change_log import FidelityFormat  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402
from story_test import and_, given, scenario, story, then, when  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from node_edit_examples import AGGREGATE_CODE, AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT, BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, CLASS_CODE, CLASS_CODE_TEXT, CLASS_MEMBERS_MODEL_TEXT, BDD_REALIZATION, BDD_REALIZATION_TEXT, BDD_REALIZATION_TWO_CONTEXTS_TEXT, CLASS_MODEL, CLASS_MODEL_TEXT, DOMAIN_MODEL, DOMAIN_MODEL_TEXT, DOMAIN_MODEL_TWO_AGGREGATES_TEXT, STORY_MAP, STORY_MAP_TEXT  # noqa: E402

# Epic: Map Work Into Knowledge Graph
# Sub-epic: Write Edits To Active Formats
# Map: ../../../../.context/story-map.md
# Scenarios: write_node_edit_to_markdown_story.test.md#story-write-node-edit-to-markdown
# The Scenario Outline runs once for each practice whose nodes write their own markdown lines; the practices still to
# come (UX, BDD) join it as each is built (Increment 12 of the thin slice).

SESSION = "write-markdown"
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
    "cdd_guidance.practices.ddd.model.building_blocks:DomainClass",
    "cdd_guidance.practices.bdd.model.bdd_model:BddModel",
    "cdd_guidance.practices.bdd.model.nodes:Context",
    "cdd_guidance.practices.bdd.model.nodes:Description",
    "cdd_guidance.practices.ux.model.nodes:Screen",
)
# The card of the value object OrderLine in the domain model, with the blank line after it.
CARD_ORDER_LINE = '#### OrderLine <<Value Object>>\n\n------\n+ title: Title\n+ price: Money\n----\n\n'


class MarkdownProject:
    """A throwaway project holding one practice's markdown file, whose node tools run on a cdd server's toolsets as an
    agent's chat calls them, with markdown chosen for the fidelity that writes the file."""

    def __init__(self, file: str, text: str, practice: str, fidelity: str, also: dict[str, str] | None = None) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / SESSION
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": SESSION}), encoding="utf-8")
        self.file = file
        self.text = text
        self.practice = practice
        (self.root / file).parent.mkdir(parents=True, exist_ok=True)
        (self.root / file).write_text(text, encoding="utf-8")
        for other, written in (also or {}).items():
            (self.root / other).parent.mkdir(parents=True, exist_ok=True)
            (self.root / other).write_text(written, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(reference) for reference in TOOLSETS])
        self.server.invoke("sessions.switch", {"name": SESSION, "create": True})
        self.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": practice, "fidelity": fidelity, "format": "markdown", "is_chosen": True})

    def call_from_chat(self, tool: str, **arguments: str) -> dict:
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call."""
        answered = self.server.answer(tool, ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True)))
        return json.loads(json.dumps(answered, default=data_of))

    @property
    def written(self) -> str:
        return (self.root / self.file).read_text(encoding="utf-8")

    @property
    def markdown_passed(self) -> int:
        """The last change of the session's change log the markdown format has written."""
        return ToolCall({}, self.root).session.graph.changes.lowest_position_of("markdown")

    @property
    def last_change(self) -> int:
        return ToolCall({}, self.root).session.graph.changes.last_position

    def nodes_held(self) -> list[tuple]:
        """Each node the session's knowledge graph holds read from the file, by its kind, name, path and lines, with the
        names of its children in order and its description."""
        graph = ToolCall({}, self.root).session.graph
        held = []
        for practice in graph.practices.opened.values():
            nodes = practice.reading.in_graph
            held.extend((node.type, node.name, node.path, node.source.start_line, node.source.end_line, [child.name for child in nodes.edge_index.direct_children(node)], node.get_fact("description")) for node in nodes.nodes() if node.source is not None and node.source.file == self.file)
        return sorted(held, key=str)

    def nodes_read_again(self) -> list[tuple]:
        """The nodes the graph holds of the file once it reads the file again (``nodes_held``)."""
        ToolCall({}, self.root).session.graph.reads.refresh([str(self.root / self.file)], apart=False, checks=False)
        return self.nodes_held()

    def fact_held(self, path: str, fact: str) -> object:
        """The fact the session's knowledge graph holds on the node at path read from the file."""
        graph = ToolCall({}, self.root).session.graph
        nodes = [node for practice in graph.practices.opened.values() for node in practice.reading.in_graph.nodes_at_path(path) if node.source is not None and node.source.file == self.file]
        return nodes[0].get_fact(fact) if nodes else None

    def fact_read_again(self, path: str, fact: str) -> object:
        """The fact the graph holds on the node at path once it reads the file again (``fact_held``)."""
        ToolCall({}, self.root).session.graph.reads.refresh([str(self.root / self.file)], apart=False, checks=False)
        return self.fact_held(path, fact)

    def places_held(self) -> list[tuple]:
        """Each node of the practice the session's knowledge graph places in the file, read from it or from another file,
        by its kind, path and lines there."""
        graph = ToolCall({}, self.root).session.graph
        held = []
        for practice in graph.practices.opened.values():
            if practice.key == self.practice:
                held.extend((node.type, node.path, place.line, place.end_line) for node in practice.reading.in_graph.nodes() for place in node.places.values() if place.file == self.file)
        return sorted(held, key=str)

    def places_read_again(self) -> list[tuple]:
        """The places of the file the graph holds once it reads the files again (``places_held``)."""
        ToolCall({}, self.root).session.graph.reads.refresh([str(self.root / self.file), *(str(path) for path in self.root.rglob("*.py"))], apart=False, checks=False)
        return self.places_held()

    def lines_changed(self) -> list[tuple[str, str]]:
        """Each line of the file that differs from what it was written with, as it was and as it is."""
        return [(before, after) for before, after in zip(self.text.splitlines(), self.written.splitlines()) if before != after]


class FailuresTold(logging.Handler):
    """What the server's log is told of each write a format failed, which a graph whose session has no live chat tells
    there instead of the chat."""

    def __init__(self) -> None:
        super().__init__()
        self.told: list[str] = []
        logging.getLogger("harness.graph.write_failures").addHandler(self)

    def emit(self, record: logging.LogRecord) -> None:
        self.told.append(record.getMessage())


# Story: Write Node Edit To Markdown
# Actor: Agent
with story("Write Node Edit To Markdown"):
    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | Stories | story Add Book | .context/story-map.md"):
        with given("the markdown format is active for the Stories practice"):
            self.project = MarkdownProject(STORY_MAP, STORY_MAP_TEXT, "stories", "story_map")
        with and_(".context/story-map.md holds the story Add Book on its own lines"):
            pass
        with when("the Agent renames the story Add Book through its node tool"):
            # Agent -> story.rename -> StoryNode.persist(change) -> OutlineNodeLines.renamed -> ChangeLog.passed("markdown")
            self.project.call_from_chat("story.rename", file=STORY_MAP, read_path="sell-books/fill-cart/add-book", name="Add One Book")
        with then(".context/story-map.md holds the new name on the story Add Book's own lines"):
            expect(self.project.written.splitlines()[2]).to(equal("### (S) Shopper --> Add One Book"))
        with and_("every other line of .context/story-map.md is as it was"):
            expect(self.project.lines_changed()).to(equal([("### (S) Shopper --> Add Book", "### (S) Shopper --> Add One Book")]))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | Clean Engineering | class ChangeLog | harness/graph/.context/change-log-persistence-model.md"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class ChangeLog on its own lines"):
            pass
        with when("the Agent renames the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename -> PersistentNode.persist(change) -> MarkdownOoadClass.renamed_on_own_lines
            #   -> NodeLines.first_written_over -> NodeNames.call -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.rename", file=CLASS_MODEL, read_path="change-log", name="ChangeJournal")
        with then("harness/graph/.context/change-log-persistence-model.md holds the new name on the class ChangeLog's own lines"):
            expect(self.project.written.splitlines()[2]).to(equal("## ChangeJournal"))
        with and_("every other line of harness/graph/.context/change-log-persistence-model.md is as it was"):
            expect(self.project.lines_changed()).to(equal([("## ChangeLog", "## ChangeJournal")]))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | DDD | aggregate Order | .context/domain-model.md"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_(".context/domain-model.md holds the aggregate Order on its own lines"):
            pass
        with when("the Agent renames the aggregate Order through its node tool"):
            # Agent -> aggregate.rename -> PersistentNode.persist(change) -> Aggregate.renamed_on_own_lines
            #   -> NodeLines.heading_renamed -> NodeNames.call -> ChangeLog.passed("markdown")
            self.project.call_from_chat("aggregate.rename", file=DOMAIN_MODEL, read_path="ordering/order", name="Purchase")
        with then(".context/domain-model.md holds the new name on the aggregate Order's own lines"):
            expect(self.project.lines_changed()).to(equal([("### Order", "### Purchase")]))
        with and_("every other line of .context/domain-model.md is as it was"):
            expect(len(self.project.written.splitlines())).to(equal(len(DOMAIN_MODEL_TEXT.splitlines())))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | DDD | value object OrderLine | .context/domain-model.md"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_('.context/domain-model.md holds the value object OrderLine on its own lines'):
            pass
        with when('the Agent renames the value object OrderLine through its node tool'):
            self.project.call_from_chat('domain-class.rename', file=DOMAIN_MODEL, read_path="ordering/order/order-line", name="Line")
        with then(".context/domain-model.md holds the new name on the value object OrderLine's own lines, every other line as it was"):
            # Order's card types its lines by OrderLine (hasType) and its total() calls OrderLine.price (invokes), both
            # linked by the graph to the class, so both name Line too.
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace("#### OrderLine <<Value Object>>\n", "#### Line <<Value Object>>\n").replace("lines: OrderLine\n", "lines: Line\n").replace("-> OrderLine.price\n", "-> Line.price\n")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_('the markdown format has passed the rename in the Change Log'):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A building block renamed on its card is renamed in each card that types a member by it, as the graph links them"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_("the root Order's card types its property lines by the value object OrderLine, which the knowledge graph links to OrderLine"):
            pass
        with when("the Agent renames the value object OrderLine to Line through its node tool"):
            # Agent -> domain-class.rename -> DomainClass.renamed_on_own_lines -> DomainClass._references_renamed_on_cards
            #   -> edge_index hasType/returnType -> Order's card: DomainClass._span_rendered("reference_renamed") -> span_taken
            self.project.call_from_chat("domain-class.rename", file=DOMAIN_MODEL, read_path="ordering/order/order-line", name="Line")
        with then("Order's card types its property lines by Line"):
            expect(self.project.lines_changed()).to(contain(("+ << composition >> lines: OrderLine", "+ << composition >> lines: Line")))
        with and_("the knowledge graph types the property lines by Line, as a read of the file does now"):
            expect(self.project.fact_held("ordering/order/order/lines", "value_type")).to(equal("Line"))
            expect(self.project.fact_read_again("ordering/order/order/lines", "value_type")).to(equal("Line"))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | DDD | bounded context Ordering | .context/domain-model.md"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_(".context/domain-model.md holds the bounded context Ordering on its own lines"):
            pass
        with when("the Agent renames the bounded context Ordering through its node tool"):
            # Agent -> bounded-context.rename -> PersistentNode.persist(change) -> BoundedContext.renamed_on_own_lines
            #   -> BoundedContext.span_read -> BoundedContext.span_render -> NodeLines.rendered_over -> NodeNames.call -> ChangeLog.passed("markdown")
            self.project.call_from_chat("bounded-context.rename", file=DOMAIN_MODEL, read_path="ordering", name="Sales")
        with then(".context/domain-model.md holds the new name on the bounded context Ordering's own lines"):
            expect(self.project.lines_changed()).to(equal([("## Ordering | custom", "## Sales | custom")]))
        with and_("every other line of .context/domain-model.md is as it was"):
            expect(len(self.project.written.splitlines())).to(equal(len(DOMAIN_MODEL_TEXT.splitlines())))
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | DDD | bounded context Ordering | .context/bounded-context-map.md"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, "ddd", "bounded_context")
        with and_(".context/bounded-context-map.md holds the bounded context Ordering on its own lines"):
            pass
        with when("the Agent renames the bounded context Ordering through its node tool"):
            # Agent -> bounded-context.rename -> PersistentNode.persist(change) -> BoundedContext.renamed_on_own_lines
            #   -> BoundedContext.span_read -> BoundedContext.span_render -> NodeLines.rendered_over -> NodeNames.call -> ChangeLog.passed("markdown")
            self.project.call_from_chat("bounded-context.rename", file=BOUNDED_CONTEXT_MAP, read_path="ordering", name="Sales")
        with then(".context/bounded-context-map.md holds the new name on the bounded context Ordering's own lines"):
            expect(self.project.lines_changed()).to(equal([("## Ordering | custom", "## Sales | custom")]))
        with and_("every other line of .context/bounded-context-map.md is as it was"):
            expect(len(self.project.written.splitlines())).to(equal(len(BOUNDED_CONTEXT_MAP_TEXT.splitlines())))
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | DDD | aggregate Order | .context/bounded-context-map.md"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, "ddd", "bounded_context")
        with and_(".context/bounded-context-map.md holds the aggregate Order on its own lines"):
            pass
        with when("the Agent renames the aggregate Order through its node tool"):
            # Agent -> aggregate.rename -> PersistentNode.persist(change) -> Aggregate.renamed_on_own_lines
            #   -> Aggregate.span_read -> Aggregate.span_render -> NodeLines.rendered_over -> NodeNames.call -> ChangeLog.passed("markdown")
            self.project.call_from_chat("aggregate.rename", file=BOUNDED_CONTEXT_MAP, read_path="ordering/order", name="Purchase")
        with then(".context/bounded-context-map.md holds the new name on the aggregate Order's own lines"):
            expect(self.project.lines_changed()).to(equal([("### Order", "### Purchase")]))
        with and_("every other line of .context/bounded-context-map.md is as it was"):
            expect(len(self.project.written.splitlines())).to(equal(len(BOUNDED_CONTEXT_MAP_TEXT.splitlines())))
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's edit on the node's own lines in its markdown file | BDD | spec change log | .context/change-log-bdd-realization.md"):
        with given("the markdown format is active for the BDD practice"):
            self.project = MarkdownProject(BDD_REALIZATION, BDD_REALIZATION_TEXT, "bdd", "realization")
        with and_(".context/change-log-bdd-realization.md holds the spec change log on its own lines"):
            pass
        with when("the Agent renames the spec change log through its node tool"):
            # Agent -> spec.rename -> PersistentNode.persist(change) -> BddModel.renamed_on_own_lines
            #   -> NodeLines.heading_renamed -> NodeNames.call -> ChangeLog.passed("markdown")
            self.project.call_from_chat("spec.rename", file=BDD_REALIZATION, read_path="change-log", name="graph change log")
        with then(".context/change-log-bdd-realization.md holds the new name on the spec change log's title and on its first top describe's heading, the subject the spec describes"):
            # The spec and its first top describe are renamed as one change (BddModel.rename).
            expect(self.project.lines_changed()).to(equal([("# BDD Realization — change log", "# BDD Realization — graph change log"), ("### the change log a graph keeps its edits in", "### graph change log")]))
        with and_("every other line of .context/change-log-bdd-realization.md is as it was"):
            expect(len(self.project.written.splitlines())).to(equal(len(BDD_REALIZATION_TEXT.splitlines())))
        with and_("the markdown format has passed the rename in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice moves or removes its node on the node's own heading lines in its markdown file | Clean Engineering | moves before | class NodeChange | class ChangeLog | harness/graph/.context/change-log-persistence-model.md | the card of NodeChange just before the card of ChangeLog"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class NodeChange under its heading, beside the class ChangeLog under the same parent"):
            pass
        with when("the Agent moves before the class NodeChange through its node tool"):
            # Agent -> ooad-class.move_before -> PersistentNode.persist(change) -> PersistentNode.moved_before
            #   -> HeadingNodeLines.moved_before -> MovedInGraph.made -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.move_before", file=CLASS_MODEL, read_path="node-change", other={"file": CLASS_MODEL, "read_path": "change-log"})
        with then("harness/graph/.context/change-log-persistence-model.md holds the card of NodeChange just before the card of ChangeLog, every other line as it was"):
            expect(self.project.written.splitlines()).to(equal(["# Change Log Persistence Model", "", "## NodeChange <<Value Object>>", "", "One edit to the model.", "", "+ position: int", "", "## ChangeLog", "", "The session's record of every edit, see [ChangeLog](#changelog).", "", "+ append(change: NodeChange): NodeChange", "- _write(change: NodeChange): None"]))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the moves before in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice moves or removes its node on the node's own heading lines in its markdown file | Clean Engineering | removes | class NodeChange | class ChangeLog | harness/graph/.context/change-log-persistence-model.md | no card of NodeChange"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class NodeChange under its heading, beside the class ChangeLog under the same parent"):
            pass
        with when("the Agent removes the class NodeChange through its node tool"):
            # Agent -> ooad-class.remove -> PersistentNode.persist(change) -> PersistentNode.removed
            #   -> HeadingNodeLines.taken_out_with_under -> MovedInGraph.removed -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.remove", file=CLASS_MODEL, read_path="node-change")
        with then("harness/graph/.context/change-log-persistence-model.md holds no card of NodeChange, every other line as it was"):
            expect(self.project.written).to(equal(CLASS_MODEL_TEXT.split("\n\n## NodeChange")[0] + "\n"))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the removes in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice moves or removes its node on the node's own heading lines in its markdown file | DDD | moves before | aggregate Payment | aggregate Order | .context/domain-model.md | Payment and the classes headed under it just before Order"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TWO_AGGREGATES_TEXT, "ddd", "model")
        with and_(".context/domain-model.md holds the aggregate Payment under its heading, beside the aggregate Order under the same parent"):
            pass
        with when("the Agent moves before the aggregate Payment through its node tool"):
            # Agent -> aggregate.move_before -> PersistentNode.persist(change) -> PersistentNode.moved_before
            #   -> HeadingNodeLines.moved_before -> MovedInGraph.made -> ChangeLog.passed("markdown")
            self.project.call_from_chat("aggregate.move_before", file=DOMAIN_MODEL, read_path="ordering/payment", other={"file": DOMAIN_MODEL, "read_path": "ordering/order"})
        with then(".context/domain-model.md holds Payment and the classes headed under it just before Order, every other line as it was"):
            payment = "### Payment\n" + DOMAIN_MODEL_TWO_AGGREGATES_TEXT.split("### Payment\n")[1].split("## Catalog")[0]
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace("### Order\n", payment + "### Order\n")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the moves before in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice moves or removes its node on the node's own heading lines in its markdown file | DDD | removes | aggregate Order | aggregate Payment | .context/domain-model.md | no Order, nor any class headed under it"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TWO_AGGREGATES_TEXT, "ddd", "model")
        with and_(".context/domain-model.md holds the aggregate Order under its heading, beside the aggregate Payment under the same parent"):
            pass
        with when("the Agent removes the aggregate Order through its node tool"):
            # Agent -> aggregate.remove -> PersistentNode.persist(change) -> PersistentNode.removed
            #   -> HeadingNodeLines.taken_out_with_under -> MovedInGraph.removed -> ChangeLog.passed("markdown")
            self.project.call_from_chat("aggregate.remove", file=DOMAIN_MODEL, read_path="ordering/order")
        with then(".context/domain-model.md holds no Order, nor any class headed under it, every other line as it was"):
            order = "### Order\n" + DOMAIN_MODEL_TWO_AGGREGATES_TEXT.split("### Order\n")[1].split("### Payment\n")[0]
            expect(self.project.written).to(equal(DOMAIN_MODEL_TWO_AGGREGATES_TEXT.replace(order, "")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the removes in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice moves or removes its node on the node's own heading lines in its markdown file | DDD | moves before | value object OrderLine | repository OrderRepository | .context/domain-model.md | the card of OrderLine just before the card of OrderRepository"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_('.context/domain-model.md holds the value object OrderLine under its heading, beside the repository OrderRepository under the same parent'):
            pass
        with when('the Agent moves before the value object OrderLine through its node tool'):
            self.project.call_from_chat('domain-class.move_before', file=DOMAIN_MODEL, read_path="ordering/order/order-line", other={"file": DOMAIN_MODEL, "read_path": "ordering/order/order-repository"})
        with then('.context/domain-model.md holds the card of OrderLine just before the card of OrderRepository, every other line as it was'):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace(CARD_ORDER_LINE, "").replace("#### OrderRepository", CARD_ORDER_LINE + "#### OrderRepository", 1)))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_('the markdown format has passed the moves before in the Change Log'):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice moves or removes its node on the node's own heading lines in its markdown file | DDD | removes | value object OrderLine | repository OrderRepository | .context/domain-model.md | no card of OrderLine"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_('.context/domain-model.md holds the value object OrderLine under its heading, beside the repository OrderRepository under the same parent'):
            pass
        with when('the Agent removes the value object OrderLine through its node tool'):
            self.project.call_from_chat('domain-class.remove', file=DOMAIN_MODEL, read_path="ordering/order/order-line")
        with then('.context/domain-model.md holds no card of OrderLine, every other line as it was'):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace(CARD_ORDER_LINE, "")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_('the markdown format has passed the removes in the Change Log'):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice moves or removes its node on the node's own heading lines in its markdown file | BDD | moves before | context that an edit is withdrawn | context that an edit is appended | .context/change-log-bdd-realization.md | the context that an edit is withdrawn just before the context that an edit is appended"):
        with given("the markdown format is active for the BDD practice"):
            self.project = MarkdownProject(BDD_REALIZATION, BDD_REALIZATION_TWO_CONTEXTS_TEXT, "bdd", "realization")
        with and_(".context/change-log-bdd-realization.md holds the context that an edit is withdrawn under its heading, beside the context that an edit is appended under the same parent"):
            pass
        with when("the Agent moves before the context that an edit is withdrawn through its node tool"):
            # Agent -> context.move_before -> PersistentNode.persist(change) -> PersistentNode.moved_before
            #   -> HeadingNodeLines.moved_before -> MovedInGraph.made -> ChangeLog.passed("markdown")
            self.project.call_from_chat("context.move_before", file=BDD_REALIZATION, read_path="change-log/the-change-log-a-graph-keeps-its-edits-in/that-an-edit-is-withdrawn", other={"file": BDD_REALIZATION, "read_path": "change-log/the-change-log-a-graph-keeps-its-edits-in/that-an-edit-is-appended"})
        with then(".context/change-log-bdd-realization.md holds the context that an edit is withdrawn just before the context that an edit is appended, every other line as it was"):
            withdrawn = "#### that an edit is withdrawn\n" + BDD_REALIZATION_TWO_CONTEXTS_TEXT.split("#### that an edit is withdrawn\n")[1] + "\n"
            expect(self.project.written).to(equal(BDD_REALIZATION_TEXT.replace("#### that an edit is appended\n", withdrawn + "#### that an edit is appended\n")))
        with and_("the knowledge graph holds the nodes of .context/change-log-bdd-realization.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the moves before in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice moves or removes its node on the node's own heading lines in its markdown file | BDD | removes | context that an edit is withdrawn | context that an edit is appended | .context/change-log-bdd-realization.md | no context that an edit is withdrawn"):
        with given("the markdown format is active for the BDD practice"):
            self.project = MarkdownProject(BDD_REALIZATION, BDD_REALIZATION_TWO_CONTEXTS_TEXT, "bdd", "realization")
        with and_(".context/change-log-bdd-realization.md holds the context that an edit is withdrawn under its heading, beside the context that an edit is appended under the same parent"):
            pass
        with when("the Agent removes the context that an edit is withdrawn through its node tool"):
            # Agent -> context.remove -> PersistentNode.persist(change) -> PersistentNode.removed
            #   -> HeadingNodeLines.taken_out_with_under -> MovedInGraph.removed -> ChangeLog.passed("markdown")
            self.project.call_from_chat("context.remove", file=BDD_REALIZATION, read_path="change-log/the-change-log-a-graph-keeps-its-edits-in/that-an-edit-is-withdrawn")
        with then(".context/change-log-bdd-realization.md holds no context that an edit is withdrawn, every other line as it was"):
            expect(self.project.written).to(equal(BDD_REALIZATION_TEXT))
        with and_("the knowledge graph holds the nodes of .context/change-log-bdd-realization.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the removes in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's description under the node's heading in its markdown file | Clean Engineering | class ChangeLog | harness/graph/.context/change-log-persistence-model.md"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class ChangeLog under its heading, its description just under it"):
            pass
        with when("the Agent edits the description of the class ChangeLog through its node tool"):
            # Agent -> ooad-class.edit_description -> PersistentNode.persist(change) -> PersistentNode.described
            #   -> HeadingNodeLines.described -> the practice reads the file again -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.edit_description", file=CLASS_MODEL, read_path="change-log", description="Every edit the session made, in order.")
        with then("harness/graph/.context/change-log-persistence-model.md holds the new description under the class ChangeLog's heading, every other line as it was"):
            expect(self.project.lines_changed()).to(equal([("The session's record of every edit, see [ChangeLog](#changelog).", "Every edit the session made, in order.")]))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the description edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's description under the node's heading in its markdown file | DDD | aggregate Order | .context/domain-model.md"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_(".context/domain-model.md holds the aggregate Order under its heading, its description just under it"):
            pass
        with when("the Agent edits the description of the aggregate Order through its node tool"):
            # Agent -> aggregate.edit_description -> PersistentNode.persist(change) -> PersistentNode.described
            #   -> HeadingNodeLines.described -> the practice reads the file again -> ChangeLog.passed("markdown")
            self.project.call_from_chat("aggregate.edit_description", file=DOMAIN_MODEL, read_path="ordering/order", description="An order keeps its lines and its total together.")
        with then(".context/domain-model.md holds the new description under the aggregate Order's heading, every other line as it was"):
            expect(self.project.lines_changed()).to(equal([("An order keeps its lines and its total in step.", "An order keeps its lines and its total together.")]))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the description edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's description under the node's heading in its markdown file | DDD | aggregate Order | .context/bounded-context-map.md"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT, "ddd", "bounded_context")
        with and_(".context/bounded-context-map.md holds the aggregate Order under its heading, its description just under it"):
            pass
        with when("the Agent edits the description of the aggregate Order through its node tool"):
            # Agent -> aggregate.edit_description -> PersistentNode.persist(change) -> PersistentNode.described
            #   -> HeadingNodeLines.described -> ChangeLog.passed("markdown")
            self.project.call_from_chat("aggregate.edit_description", file=BOUNDED_CONTEXT_MAP, read_path="ordering/order", description="An order keeps its lines and its total together.")
        with then(".context/bounded-context-map.md holds the new description under the aggregate Order's heading, every other line as it was"):
            expect(self.project.written).to(equal(BOUNDED_CONTEXT_MAP_TEXT.replace("### Order\n\n", "### Order\n\nAn order keeps its lines and its total together.\n\n")))
        with and_("the knowledge graph holds the nodes of .context/bounded-context-map.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the description edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes its node's description under the node's heading in its markdown file | DDD | value object OrderLine | .context/domain-model.md"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_('.context/domain-model.md holds the value object OrderLine under its heading, its description just under it'):
            pass
        with when('the Agent edits the description of the value object OrderLine through its node tool'):
            self.project.call_from_chat('domain-class.edit_description', file=DOMAIN_MODEL, read_path="ordering/order/order-line", description="A line holds one title at its price.")
        with then(".context/domain-model.md holds the new description under the value object OrderLine's heading, every other line as it was"):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace("#### OrderLine <<Value Object>>\n\n", "#### OrderLine <<Value Object>>\n\nA line holds one title at its price.\n\n")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_('the markdown format has passed the description edit in the Change Log'):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | moves before | class NodeChange | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | harness/graph/.context/change-log-persistence-model.md | the card of NodeChange just before the card of ChangeLog"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model", also={CLASS_CODE: CLASS_CODE_TEXT})
        with and_("harness/graph/change_log.py declares the class NodeChange, and harness/graph/.context/change-log-persistence-model.md holds its card under its heading"):
            pass
        with when("the Agent moves before the class NodeChange through its node tool, naming it by harness/graph/.context/change-log-persistence-model.md"):
            # Agent -> ooad-class.move_before -> PersistentNode.persist(change) -> PersistentNode.moved_before
            #   -> HeadingNodeLines at the class's place in the card file -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.move_before", file=CLASS_MODEL, read_path="graph/node-change", other={"file": CLASS_MODEL, "read_path": "graph/change-log"})
        with then("harness/graph/.context/change-log-persistence-model.md holds the card of NodeChange just before the card of ChangeLog, every other line as it was"):
            expect(self.project.written).to(equal("# Change Log Persistence Model\n\n## NodeChange <<Value Object>>\n\nOne edit to the model.\n\n+ position: int\n\n## ChangeLog\n\nThe session's record of every edit, see [ChangeLog](#changelog).\n\n+ append(change: NodeChange): NodeChange\n- _write(change: NodeChange): None\n"))
        with and_("the knowledge graph places each node of harness/graph/.context/change-log-persistence-model.md at the lines a read of the files does now"):
            held = self.project.places_held()
            expect(held).to(equal(self.project.places_read_again()))
        with and_("the markdown format has passed the moves before in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | moves before | class NodeChange | harness/graph/change_log.py | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | the card of NodeChange just before the card of ChangeLog"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model", also={CLASS_CODE: CLASS_CODE_TEXT})
        with and_("harness/graph/change_log.py declares the class NodeChange, and harness/graph/.context/change-log-persistence-model.md holds its card under its heading"):
            pass
        with when("the Agent moves before the class NodeChange through its node tool, naming it by harness/graph/change_log.py"):
            # Agent -> ooad-class.move_before -> PersistentNode.persist(change) -> PersistentNode.moved_before
            #   -> python writes no line -> lines_written_in("markdown") -> HeadingNodeLines at the card -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.move_before", file=CLASS_CODE, read_path="graph/node-change", other={"file": CLASS_CODE, "read_path": "graph/change-log"})
        with then("harness/graph/.context/change-log-persistence-model.md holds the card of NodeChange just before the card of ChangeLog, every other line as it was"):
            expect(self.project.written).to(equal("# Change Log Persistence Model\n\n## NodeChange <<Value Object>>\n\nOne edit to the model.\n\n+ position: int\n\n## ChangeLog\n\nThe session's record of every edit, see [ChangeLog](#changelog).\n\n+ append(change: NodeChange): NodeChange\n- _write(change: NodeChange): None\n"))
        with and_("the knowledge graph places each node of harness/graph/.context/change-log-persistence-model.md at the lines a read of the files does now"):
            held = self.project.places_held()
            expect(held).to(equal(self.project.places_read_again()))
        with and_("the markdown format has passed the moves before in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | edits the description of | class ChangeLog | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | harness/graph/.context/change-log-persistence-model.md | the new description under the heading of ChangeLog"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model", also={CLASS_CODE: CLASS_CODE_TEXT})
        with and_("harness/graph/change_log.py declares the class ChangeLog, and harness/graph/.context/change-log-persistence-model.md holds its card under its heading"):
            pass
        with when("the Agent edits the description of the class ChangeLog through its node tool, naming it by harness/graph/.context/change-log-persistence-model.md"):
            # Agent -> ooad-class.edit_description -> PersistentNode.persist(change) -> PersistentNode.described
            #   -> HeadingNodeLines at the class's place in the card file -> lines_written_in("python") renders its doc comment -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.edit_description", file=CLASS_MODEL, read_path="graph/change-log", description="Every edit the session made, in order.")
        with then("harness/graph/.context/change-log-persistence-model.md holds the new description under the heading of ChangeLog, every other line as it was"):
            expect(self.project.lines_changed()).to(equal([("The session's record of every edit, see [ChangeLog](#changelog).", "Every edit the session made, in order.")]))
        with and_("the knowledge graph places each node of harness/graph/.context/change-log-persistence-model.md at the lines a read of the files does now"):
            held = self.project.places_held()
            expect(held).to(equal(self.project.places_read_again()))
        with and_("the markdown format has passed the edits the description of in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | edits the description of | class ChangeLog | harness/graph/change_log.py | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | the new description under the heading of ChangeLog"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model", also={CLASS_CODE: CLASS_CODE_TEXT})
        with and_("harness/graph/change_log.py declares the class ChangeLog, and harness/graph/.context/change-log-persistence-model.md holds its card under its heading"):
            pass
        with when("the Agent edits the description of the class ChangeLog through its node tool, naming it by harness/graph/change_log.py"):
            # Agent -> ooad-class.edit_description -> PersistentNode.persist(change) -> PersistentNode.described
            #   -> lines_written_in("python") -> PersistentNode._rendered_in -> PythonClass.span_read -> OoadClass.span_edited (its doc comment)
            #   -> lines_written_in("markdown") -> PersistentNode._rendered_in -> MarkdownOoadClass.span_render -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.edit_description", file=CLASS_CODE, read_path="graph/change-log", description="Every edit the session made, in order.")
        with then("harness/graph/.context/change-log-persistence-model.md holds the new description under the heading of ChangeLog, every other line as it was"):
            expect(self.project.lines_changed()).to(equal([("The session's record of every edit, see [ChangeLog](#changelog).", "Every edit the session made, in order.")]))
        with and_("the knowledge graph places each node of harness/graph/.context/change-log-persistence-model.md at the lines a read of the files does now"):
            held = self.project.places_held()
            expect(held).to(equal(self.project.places_read_again()))
        with and_("the markdown format has passed the edits the description of in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A node code declares too is edited on its card's heading lines in its markdown file | Clean Engineering | removes | class NodeChange | harness/graph/change_log.py | harness/graph/change_log.py | harness/graph/.context/change-log-persistence-model.md | no card of NodeChange"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model", also={CLASS_CODE: CLASS_CODE_TEXT})
        with and_("harness/graph/change_log.py declares the class NodeChange, and harness/graph/.context/change-log-persistence-model.md holds its card under its heading"):
            pass
        with when("the Agent removes the class NodeChange through its node tool, naming it by harness/graph/change_log.py"):
            # Agent -> ooad-class.remove -> PersistentNode.persist(change) -> PersistentNode.removed (python writes no
            #   line; the graph takes the removal) -> lines_written_in("markdown") -> HeadingNodeLines at the card
            #   .taken_out_with_under -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.remove", file=CLASS_CODE, read_path="graph/node-change")
        with then("harness/graph/.context/change-log-persistence-model.md holds no card of NodeChange, every other line as it was"):
            expect(self.project.written).to(equal(CLASS_MODEL_TEXT.split("\n\n## NodeChange")[0] + "\n"))
        with and_("the knowledge graph places each node of harness/graph/.context/change-log-persistence-model.md at the lines a read of the files does now"):
            held = self.project.places_held()
            expect(held).to(equal(self.project.places_read_again()))
        with and_("the markdown format has passed the removes in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A removal the markdown missed is taken off its card by a later synch, the node already off the graph"):
        with given("the markdown format is switched off for the Clean Engineering practice's model"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model", also={CLASS_CODE: CLASS_CODE_TEXT})
            # The modules fidelity has markdown on too, and writes the class's card as the model does, so both are off:
            # modules keeps drawio, since a fidelity keeps one format at least.
            self.project.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": "clean_engineering", "fidelity": "modules", "format": "drawio", "is_chosen": True})
            for fidelity in ("model", "modules"):
                self.project.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": "clean_engineering", "fidelity": fidelity, "format": "markdown", "is_chosen": False})
        with and_("the Agent removed the class NodeChange its code declares, naming it by harness/graph/change_log.py, while harness/graph/.context/change-log-persistence-model.md still holds its card"):
            # Agent -> ooad-class.remove -> PersistentNode.persist -> PersistentNode._with_places_kept (the card's file,
            #   kept with the change while the node is on the graph) -> PersistentNode.removed -> ChangeLog.append
            self.project.call_from_chat("ooad-class.remove", file=CLASS_CODE, read_path="graph/node-change")
            expect(self.project.written).to(equal(CLASS_MODEL_TEXT))
        with when("the markdown format is switched on and the graph synchs it"):
            # graph.synch -> Graph._synched -> Graph.node_changed_by (no node at graph/node-change)
            #   -> PersistentNode.removal_written_at_path -> graph.reads.refresh(card file) -> PersistentNode.load(card
            #   file, graph/node-change).removed -> ChangeLog.passed("markdown")
            self.project.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": "clean_engineering", "fidelity": "model", "format": "markdown", "is_chosen": True})
            self.project.call_from_chat("graph.synch")
        with then("harness/graph/.context/change-log-persistence-model.md holds no card of NodeChange, every other line as it was"):
            expect(self.project.written).to(equal(CLASS_MODEL_TEXT.split("\n\n## NodeChange")[0] + "\n"))
        with and_("the knowledge graph places each node of the file at the lines a read of the files does now"):
            held = self.project.places_held()
            expect(held).to(equal(self.project.places_read_again()))
        with and_("the markdown format has passed the removal in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A removal code cannot write fails for the code alone, and every other format writes it"):
        with given("the markdown format is active for the Clean Engineering practice's model, and python for its code"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model", also={CLASS_CODE: CLASS_CODE_TEXT})
            self.project.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": "clean_engineering", "fidelity": "code", "format": "python", "is_chosen": True})
            self.failures = FailuresTold()
        with when("the Agent removes the class NodeChange its code declares, naming it by harness/graph/change_log.py"):
            # Agent -> ooad-class.remove -> PersistentNode.removed -> the graph takes the removal
            #   -> PersistentNode.write_in("python") -> lines_written_in -> False -> WriteFailuresTold.failed(FailedWrite)
            #   -> PersistentNode.write_in("markdown") -> HeadingNodeLines.taken_out_with_under -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.remove", file=CLASS_CODE, read_path="graph/node-change")
        with then("the chat is sent a Failed Write naming the removal, the python format and the code file"):
            expect([told for told in self.failures.told if told.startswith(f"python could not write change 1 (remove on graph/node-change) to {CLASS_CODE}")]).not_to(be_empty)
        with and_("harness/graph/.context/change-log-persistence-model.md holds no card of NodeChange"):
            expect(self.project.written).to(equal(CLASS_MODEL_TEXT.split("\n\n## NodeChange")[0] + "\n"))
        with and_("the Change Log keeps the removal for python while markdown has passed it"):
            log = ToolCall({}, self.project.root).session.graph.changes
            expect((log.position_of(FidelityFormat("clean_engineering", "code", "python")), self.project.markdown_passed)).to(equal((0, 1)))
            logging.getLogger("harness.graph.write_failures").removeHandler(self.failures)

    with scenario("Each practice adds a node with its own lines in its markdown file | Clean Engineering | class ChangeLog | class ChangeJournal | just after it | harness/graph/.context/change-log-persistence-model.md | the card of ChangeJournal, its description under it, between the cards of ChangeLog and NodeChange"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class ChangeLog"):
            pass
        with when("the Agent adds the class ChangeJournal just after it through the class ChangeLog's node tool"):
            # Agent -> ooad-class.new_class_after -> PersistentNode.persist(change) -> PersistentNode.put_after -> HeadingNodeLines.put_after
            #   -> MovedInGraph.added_at -> PracticeReading.parts_as_read.part_at_line -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.new_class_after", file=CLASS_MODEL, read_path="change-log", name="ChangeJournal", description="Where each change waits.")
        with then("harness/graph/.context/change-log-persistence-model.md holds the card of ChangeJournal, its description under it, between the cards of ChangeLog and NodeChange, every other line as it was"):
            expect(self.project.written).to(equal(CLASS_MODEL_TEXT.replace("## NodeChange", "## ChangeJournal\n\nWhere each change waits.\n\n## NodeChange")))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice adds a node with its own lines in its markdown file | Clean Engineering | class NodeChange | class FailedWrite | just after it, the last card of the file | harness/graph/.context/change-log-persistence-model.md | the card of FailedWrite at the end of the file"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the class NodeChange"):
            pass
        with when("the Agent adds the class FailedWrite just after it, the last card of the file through the class NodeChange's node tool"):
            # Agent -> ooad-class.new_class_after -> PersistentNode.persist(change) -> PersistentNode.put_after -> HeadingNodeLines.put_after
            #   -> MovedInGraph.added_at -> PracticeReading.parts_as_read.part_at_line -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.new_class_after", file=CLASS_MODEL, read_path="node-change", name="FailedWrite")
        with then("harness/graph/.context/change-log-persistence-model.md holds the card of FailedWrite at the end of the file, every other line as it was"):
            expect(self.project.written).to(equal(CLASS_MODEL_TEXT + "\n## FailedWrite\n"))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice adds a node with its own lines in its markdown file | DDD | bounded context Ordering | aggregate Payment | after its aggregates | .context/domain-model.md | the heading of Payment, its description under it, after Order and before Catalog"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_(".context/domain-model.md holds the bounded context Ordering"):
            pass
        with when("the Agent adds the aggregate Payment after its aggregates through the bounded context Ordering's node tool"):
            # Agent -> bounded-context.new_aggregate -> PersistentNode.persist(change) -> PersistentNode.put_under -> HeadingNodeLines.put_after_with_under
            #   -> MovedInGraph.added_at -> PracticeReading.parts_as_read.part_at_line -> ChangeLog.passed("markdown")
            self.project.call_from_chat("bounded-context.new_aggregate", file=DOMAIN_MODEL, read_path="ordering", name="Payment", description="Taking the money for an order.")
        with then(".context/domain-model.md holds the heading of Payment, its description under it, after Order and before Catalog, every other line as it was"):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace("## Catalog | custom", "### Payment\n\nTaking the money for an order.\n\n## Catalog | custom")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice adds a node with its own lines in its markdown file | DDD | bounded context Catalog | aggregate Shelf | after its aggregates, at the end of the file | .context/domain-model.md | the heading of Shelf at the end of the file, Catalog holding it"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_(".context/domain-model.md holds the bounded context Catalog"):
            pass
        with when("the Agent adds the aggregate Shelf after its aggregates, at the end of the file through the bounded context Catalog's node tool"):
            # Agent -> bounded-context.new_aggregate -> PersistentNode.persist(change) -> PersistentNode.put_under -> HeadingNodeLines.put_after_with_under
            #   -> MovedInGraph.added_at -> PracticeReading.parts_as_read.part_at_line -> ChangeLog.passed("markdown")
            self.project.call_from_chat("bounded-context.new_aggregate", file=DOMAIN_MODEL, read_path="catalog", name="Shelf")
        with then(".context/domain-model.md holds the heading of Shelf at the end of the file, Catalog holding it, every other line as it was"):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT + "\n### Shelf\n"))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario('Each practice adds a node with its own lines in its markdown file | DDD | root Order | value object Discount | just after it, its stereotypes Value Object | .context/domain-model.md | the card of Discount, its description under it, between the cards of Order and OrderRepository'):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_('.context/domain-model.md holds the root Order'):
            pass
        with when("the Agent adds the value object Discount just after it, its stereotypes Value Object through the root Order's node tool"):
            # Agent -> domain-class.new_class_after -> CardSection.lines -> PersistentNode.put_after -> HeadingNodeLines.put_after
            #   -> MovedInGraph.added_at -> DddReading.parts_as_read.part_at_line -> ChangeLog.passed("markdown")
            self.project.call_from_chat("domain-class.new_class_after", file=DOMAIN_MODEL, read_path="ordering/order/order", name="Discount", stereotypes=["Value Object"], description="A price cut on one line.")
        with then('.context/domain-model.md holds the card of Discount, its description under it, between the cards of Order and OrderRepository, every other line as it was'):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace("#### OrderRepository <<Repository>>", "#### Discount <<Value Object>>\n\nA price cut on one line.\n\n------\n\n#### OrderRepository <<Repository>>")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario('Each practice adds a node with its own lines in its markdown file | DDD | repository OrderRepository | entity Shipment | just after it, its stereotypes Entity | .context/domain-model.md | the card of Shipment between the cards of OrderRepository and OrderLine'):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_('.context/domain-model.md holds the repository OrderRepository'):
            pass
        with when("the Agent adds the entity Shipment just after it, its stereotypes Entity through the repository OrderRepository's node tool"):
            # Agent -> domain-class.new_class_after -> CardSection.lines -> PersistentNode.put_after -> HeadingNodeLines.put_after
            #   -> MovedInGraph.added_at -> DddReading.parts_as_read.part_at_line -> ChangeLog.passed("markdown")
            self.project.call_from_chat("domain-class.new_class_after", file=DOMAIN_MODEL, read_path="ordering/order/order-repository", name="Shipment", stereotypes=["Entity"])
        with then('.context/domain-model.md holds the card of Shipment between the cards of OrderRepository and OrderLine, every other line as it was'):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace(CARD_ORDER_LINE, "#### Shipment <<Entity>>\n\n------\n\n" + CARD_ORDER_LINE)))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice adds a node with its own lines in its markdown file | BDD | describe the change log a graph keeps its edits in | context that an edit is replayed | after its contexts, at the end of the file | .context/change-log-bdd-realization.md | the heading of that an edit is replayed at the end of the file"):
        with given("the markdown format is active for the BDD practice"):
            self.project = MarkdownProject(BDD_REALIZATION, BDD_REALIZATION_TWO_CONTEXTS_TEXT, "bdd", "realization")
        with and_(".context/change-log-bdd-realization.md holds the describe the change log a graph keeps its edits in"):
            pass
        with when("the Agent adds the context that an edit is replayed after its contexts, at the end of the file through the describe the change log a graph keeps its edits in's node tool"):
            # Agent -> description.new_context -> PersistentNode.persist(change) -> PersistentNode.put_under -> HeadingNodeLines.put_after_with_under
            #   -> MovedInGraph.added -> SpecAsRead -> BddGraphReading.behavior_added -> ChangeLog.passed("markdown")
            self.project.call_from_chat("description.new_context", file=BDD_REALIZATION, read_path="change-log/the-change-log-a-graph-keeps-its-edits-in", name="that an edit is replayed")
        with then(".context/change-log-bdd-realization.md holds the heading of that an edit is replayed at the end of the file, every other line as it was"):
            expect(self.project.written).to(equal(BDD_REALIZATION_TWO_CONTEXTS_TEXT + "\n#### that an edit is replayed\n"))
        with and_("the knowledge graph holds the nodes of .context/change-log-bdd-realization.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice adds a node with its own lines in its markdown file | BDD | context that an edit is appended | it should flush the change | after its own it, before the next context | .context/change-log-bdd-realization.md | a fence holding it should flush the change after the context's fence, before that an edit is withdrawn"):
        with given("the markdown format is active for the BDD practice"):
            self.project = MarkdownProject(BDD_REALIZATION, BDD_REALIZATION_TWO_CONTEXTS_TEXT, "bdd", "realization")
        with and_(".context/change-log-bdd-realization.md holds the context that an edit is appended"):
            pass
        with when("the Agent adds the it should flush the change after its own it, before the next context through the context that an edit is appended's node tool"):
            # Agent -> context.new_observation -> PersistentNode.persist(change) -> PersistentNode.put_in -> HeadingNodeLines.put_in
            #   -> MovedInGraph.added -> SpecAsRead -> BddGraphReading.behavior_added -> ChangeLog.passed("markdown")
            self.project.call_from_chat("context.new_observation", file=BDD_REALIZATION, read_path="change-log/the-change-log-a-graph-keeps-its-edits-in/that-an-edit-is-appended", name="should flush the change")
        with then(".context/change-log-bdd-realization.md holds a fence holding it should flush the change after the context's fence, before that an edit is withdrawn, every other line as it was"):
            expect(self.project.written).to(equal(BDD_REALIZATION_TWO_CONTEXTS_TEXT.replace("it should give the change the next position\n```\n", "it should give the change the next position\n```\n\n```\nit should flush the change\n```\n")))
        with and_("the knowledge graph holds the nodes of .context/change-log-bdd-realization.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice adds a node with its own lines in its markdown file | BDD | context that an edit is appended | context that the log is full | under it, after its it | .context/change-log-bdd-realization.md | the heading of that the log is full one level below the context's, after its fence"):
        with given("the markdown format is active for the BDD practice"):
            self.project = MarkdownProject(BDD_REALIZATION, BDD_REALIZATION_TEXT, "bdd", "realization")
        with and_(".context/change-log-bdd-realization.md holds the context that an edit is appended"):
            pass
        with when("the Agent adds the context that the log is full under it, after its it through the context that an edit is appended's node tool"):
            # Agent -> context.new_context -> PersistentNode.persist(change) -> PersistentNode.put_under -> HeadingNodeLines.put_after_with_under
            #   -> MovedInGraph.added -> SpecAsRead -> BddGraphReading.behavior_added -> ChangeLog.passed("markdown")
            self.project.call_from_chat("context.new_context", file=BDD_REALIZATION, read_path="change-log/the-change-log-a-graph-keeps-its-edits-in/that-an-edit-is-appended", name="that the log is full")
        with then(".context/change-log-bdd-realization.md holds the heading of that the log is full one level below the context's, after its fence, every other line as it was"):
            expect(self.project.written).to(equal(BDD_REALIZATION_TEXT + "\n##### that the log is full\n"))
        with and_("the knowledge graph holds the nodes of .context/change-log-bdd-realization.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A class takes a new member on its card in its markdown file | property | first_position: int | class ChangeLog | + first_position: int just after + last_position: int, before ----"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the card of the class ChangeLog"):
            pass
        with when("the Agent adds the property first_position: int to the class ChangeLog through its node tool"):
            # Agent -> ooad-class.new_member -> PersistentNode.persist(change) -> PersistentNode.rendered -> MarkdownOoadClass.span_read
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> OoadClass.read_again_from_span -> MovedInGraph.read_again -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.new_member", file=CLASS_MODEL, read_path="change-log", declaration="first_position: int")
        with then("the card of the class ChangeLog holds + first_position: int just after + last_position: int, before ----, every other line as it was"):
            expect(self.project.written).to(equal(CLASS_MEMBERS_MODEL_TEXT.replace("+ last_position: int\n", "+ last_position: int\n+ first_position: int\n")))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A class takes a new member on its card in its markdown file | operation | after(position: int): list[NodeChange] | class ChangeLog | + after(position: int): list[NodeChange] just after + append(change: NodeChange): NodeChange"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the card of the class ChangeLog"):
            pass
        with when("the Agent adds the operation after(position: int): list[NodeChange] to the class ChangeLog through its node tool"):
            # Agent -> ooad-class.new_member -> PersistentNode.persist(change) -> PersistentNode.rendered -> MarkdownOoadClass.span_read
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> OoadClass.read_again_from_span -> MovedInGraph.read_again -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.new_member", file=CLASS_MODEL, read_path="change-log", declaration="after(position: int): list[NodeChange]")
        with then("the card of the class ChangeLog holds + after(position: int): list[NodeChange] just after + append(change: NodeChange): NodeChange, every other line as it was"):
            expect(self.project.written).to(equal(CLASS_MEMBERS_MODEL_TEXT.replace("+ append(change: NodeChange): NodeChange\n", "+ append(change: NodeChange): NodeChange\n+ after(position: int): list[NodeChange]\n")))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A class takes a new member on its card in its markdown file | property | position: int | class NodeChange | ------ and + position: int under its description, at the end of the file"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the card of the class NodeChange"):
            pass
        with when("the Agent adds the property position: int to the class NodeChange through its node tool"):
            # Agent -> ooad-class.new_member -> PersistentNode.persist(change) -> PersistentNode.rendered -> MarkdownOoadClass.span_read
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> OoadClass.read_again_from_span -> MovedInGraph.read_again -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.new_member", file=CLASS_MODEL, read_path="node-change", declaration="position: int")
        with then("the card of the class NodeChange holds ------ and + position: int under its description, at the end of the file, every other line as it was"):
            expect(self.project.written).to(equal(CLASS_MEMBERS_MODEL_TEXT + "\n------\n+ position: int\n"))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A class takes a new member on its card in its markdown file | operation | replay_on(graph: Graph): None | class NodeChange | ------, ---- and + replay_on(graph: Graph): None under its description, at the end of the file"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the card of the class NodeChange"):
            pass
        with when("the Agent adds the operation replay_on(graph: Graph): None to the class NodeChange through its node tool"):
            # Agent -> ooad-class.new_member -> PersistentNode.persist(change) -> PersistentNode.rendered -> MarkdownOoadClass.span_read
            #   -> OoadClass.span_edited -> NodeLines.rendered_over -> OoadClass.read_again_from_span -> MovedInGraph.read_again -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.new_member", file=CLASS_MODEL, read_path="node-change", declaration="replay_on(graph: Graph): None")
        with then("the card of the class NodeChange holds ------, ---- and + replay_on(graph: Graph): None under its description, at the end of the file, every other line as it was"):
            expect(self.project.written).to(equal(CLASS_MEMBERS_MODEL_TEXT + "\n------\n----\n+ replay_on(graph: Graph): None\n"))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the addition in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A class's member is renamed or taken off by rendering its card again in its markdown file | takes off | property | last_position: int | no + last_position: int between ------ and ----"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the card of the class ChangeLog, its property last_position: int on it"):
            pass
        with when("the Agent takes off the property last_position: int of the class ChangeLog through its node tool"):
            # Agent -> ooad-class.remove_member -> PersistentNode.persist(change) -> PersistentNode.rendered -> MarkdownOoadClass.span_read
            #   -> MarkdownOoadClass.span_render -> OoadClass.span_edited -> NodeLines.rendered_over -> MovedInGraph.read_again
            #   -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.remove_member", file=CLASS_MODEL, read_path="change-log", member="last-position")
        with then("the card of the class ChangeLog holds no + last_position: int between ------ and ----, every other line as it was, as the markdown format's adapter renders the edited class"):
            expect(self.project.written).to(equal(CLASS_MEMBERS_MODEL_TEXT.replace('+ last_position: int\n', '')))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A class's member is renamed or taken off by rendering its card again in its markdown file | takes off | operation | append(change: NodeChange): NodeChange | no + append(change: NodeChange): NodeChange after ----"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the card of the class ChangeLog, its operation append(change: NodeChange): NodeChange on it"):
            pass
        with when("the Agent takes off the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool"):
            # Agent -> ooad-class.remove_member -> PersistentNode.persist(change) -> PersistentNode.rendered -> MarkdownOoadClass.span_read
            #   -> MarkdownOoadClass.span_render -> OoadClass.span_edited -> NodeLines.rendered_over -> MovedInGraph.read_again
            #   -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.remove_member", file=CLASS_MODEL, read_path="change-log", member="change-log/append")
        with then("the card of the class ChangeLog holds no + append(change: NodeChange): NodeChange after ----, every other line as it was, as the markdown format's adapter renders the edited class"):
            expect(self.project.written).to(equal(CLASS_MEMBERS_MODEL_TEXT.replace('+ append(change: NodeChange): NodeChange\n', '')))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A class's member is renamed or taken off by rendering its card again in its markdown file | renames to add | operation | append(change: NodeChange): NodeChange | + add(change: NodeChange): NodeChange in place of + append(change: NodeChange): NodeChange"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the card of the class ChangeLog, its operation append(change: NodeChange): NodeChange on it"):
            pass
        with when("the Agent renames to add the operation append(change: NodeChange): NodeChange of the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename_member -> PersistentNode.persist(change) -> PersistentNode.rendered -> MarkdownOoadClass.span_read
            #   -> MarkdownOoadClass.span_render -> OoadClass.span_edited -> NodeLines.rendered_over -> MovedInGraph.read_again
            #   -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.rename_member", file=CLASS_MODEL, read_path="change-log", member="change-log/append", name="add")
        with then("the card of the class ChangeLog holds + add(change: NodeChange): NodeChange in place of + append(change: NodeChange): NodeChange, every other line as it was, as the markdown format's adapter renders the edited class"):
            expect(self.project.written).to(equal(CLASS_MEMBERS_MODEL_TEXT.replace('+ append(', '+ add(')))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A class's member is renamed or taken off by rendering its card again in its markdown file | renames to first_position | property | last_position: int | + first_position: int in place of + last_position: int"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MEMBERS_MODEL_TEXT, "clean_engineering", "model")
        with and_("harness/graph/.context/change-log-persistence-model.md holds the card of the class ChangeLog, its property last_position: int on it"):
            pass
        with when("the Agent renames to first_position the property last_position: int of the class ChangeLog through its node tool"):
            # Agent -> ooad-class.rename_member -> PersistentNode.persist(change) -> PersistentNode.rendered -> MarkdownOoadClass.span_read
            #   -> MarkdownOoadClass.span_render -> OoadClass.span_edited -> NodeLines.rendered_over -> MovedInGraph.read_again
            #   -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.rename_member", file=CLASS_MODEL, read_path="change-log", member="last-position", name="first_position")
        with then("the card of the class ChangeLog holds + first_position: int in place of + last_position: int, every other line as it was, as the markdown format's adapter renders the edited class"):
            expect(self.project.written).to(equal(CLASS_MEMBERS_MODEL_TEXT.replace('+ last_position: int', '+ first_position: int')))
        with and_("the knowledge graph holds the nodes of harness/graph/.context/change-log-persistence-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A building block's members are added, renamed or taken off by rendering its card again in the domain model | adds the property quantity: int to | + quantity: int just after + price: Money, before ----"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_('.context/domain-model.md holds the card of the value object OrderLine, its property price: Money on it'):
            pass
        with when('the Agent adds the property quantity: int to the value object OrderLine through its node tool'):
            self.project.call_from_chat('domain-class.new_member', file=DOMAIN_MODEL, read_path="ordering/order/order-line", declaration="quantity: int")
        with then("the card of the value object OrderLine holds + quantity: int just after + price: Money, before ----, every other line as it was, as the markdown format's adapter renders the edited block"):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace("+ price: Money\n----\n\n## Catalog", "+ price: Money\n+ quantity: int\n----\n\n## Catalog")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_('the markdown format has passed the edit in the Change Log'):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A building block's members are added, renamed or taken off by rendering its card again in the domain model | renames to cost the property price: Money of | + cost: Money in place of + price: Money"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_('.context/domain-model.md holds the card of the value object OrderLine, its property price: Money on it'):
            pass
        with when('the Agent renames to cost the property price: Money of the value object OrderLine through its node tool'):
            self.project.call_from_chat('domain-class.rename_member', file=DOMAIN_MODEL, read_path="ordering/order/order-line", member="ordering/order/order-line/price", name="cost")
        with then("the card of the value object OrderLine holds + cost: Money in place of + price: Money, every other line as it was, as the markdown format's adapter renders the edited block"):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace("+ price: Money\n----\n\n## Catalog", "+ cost: Money\n----\n\n## Catalog")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_('the markdown format has passed the edit in the Change Log'):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A building block's members are added, renamed or taken off by rendering its card again in the domain model | takes off the property price: Money of | no + price: Money"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with and_('.context/domain-model.md holds the card of the value object OrderLine, its property price: Money on it'):
            pass
        with when('the Agent takes off the property price: Money of the value object OrderLine through its node tool'):
            self.project.call_from_chat('domain-class.remove_member', file=DOMAIN_MODEL, read_path="ordering/order/order-line", member="ordering/order/order-line/price")
        with then("the card of the value object OrderLine holds no + price: Money, every other line as it was, as the markdown format's adapter renders the edited block"):
            expect(self.project.written).to(equal(DOMAIN_MODEL_TEXT.replace("+ price: Money\n----\n\n## Catalog", "----\n\n## Catalog")))
        with and_("the knowledge graph holds the nodes of .context/domain-model.md as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_('the markdown format has passed the edit in the Change Log'):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on the node's heading in its markdown file | Clean Engineering | marks with stereotypes | class ChangeLog | Repository | harness/graph/.context/change-log-persistence-model.md | ## ChangeLog <<Repository>>"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model")
        with when("the Agent marks with stereotypes the class ChangeLog through its node tool"):
            # Agent -> ooad-class.set_stereotypes -> PersistentNode.persist(change) -> PersistentNode.headed
            #   -> MarkdownOoadClass.heading_with -> NodeLines.heading_written -> MovedInGraph.fact_given -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.set_stereotypes", file=CLASS_MODEL, read_path="change-log", stereotypes=["Repository"])
        with then("harness/graph/.context/change-log-persistence-model.md writes ## ChangeLog <<Repository>> as the class's heading, every other line as it was"):
            expect(self.project.lines_changed()).to(equal([("## ChangeLog", "## ChangeLog <<Repository>>")]))
        with and_("the knowledge graph holds the class's stereotypes as a read of the file does now"):
            held = (self.project.fact_held("change-log", "stereotypes"), self.project.nodes_held())
            expect(held).to(equal((self.project.fact_read_again("change-log", "stereotypes"), self.project.nodes_held())))
        with and_("the markdown format has passed the edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on the node's heading in its markdown file | Clean Engineering | gives base classes to | class NodeChange | ChangeLog | harness/graph/.context/change-log-persistence-model.md | ## NodeChange <<Value Object>> : ChangeLog"):
        with given("the markdown format is active for the Clean Engineering practice"):
            self.project = MarkdownProject(CLASS_MODEL, CLASS_MODEL_TEXT, "clean_engineering", "model")
        with when("the Agent gives base classes to the class NodeChange through its node tool"):
            # Agent -> ooad-class.set_bases -> PersistentNode.persist(change) -> PersistentNode.headed
            #   -> MarkdownOoadClass.heading_with -> NodeLines.heading_written -> MovedInGraph.fact_given -> ChangeLog.passed("markdown")
            self.project.call_from_chat("ooad-class.set_bases", file=CLASS_MODEL, read_path="node-change", bases=["ChangeLog"])
        with then("harness/graph/.context/change-log-persistence-model.md writes ## NodeChange <<Value Object>> : ChangeLog as the class's heading, every other line as it was"):
            expect(self.project.lines_changed()).to(equal([("## NodeChange <<Value Object>>", "## NodeChange <<Value Object>> : ChangeLog")]))
        with and_("the knowledge graph holds the class's base classes as a read of the file does now"):
            held = self.project.fact_held("node-change", "bases")
            expect(held).to(equal(self.project.fact_read_again("node-change", "bases")))
        with and_("the markdown format has passed the edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on the node's heading in its markdown file | DDD | makes an entity of | value object OrderLine | Entity | .context/domain-model.md | #### OrderLine <<Entity>>"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with when("the Agent makes an entity of the value object OrderLine through its node tool"):
            # Agent -> domain-class.set_stereotypes -> PersistentNode.persist(change) -> PersistentNode.headed
            #   -> DomainClass.heading_with -> NodeLines.heading_written -> DomainClass.heading_taken
            #   -> MovedInGraph.read_again -> DomainModelAsRead -> ChangeLog.passed("markdown")
            self.project.call_from_chat("domain-class.set_stereotypes", file=DOMAIN_MODEL, read_path="ordering/order/order-line", stereotypes=["Entity"])
        with then(".context/domain-model.md writes #### OrderLine <<Entity>> as the value object OrderLine's heading, every other line as it was"):
            expect(self.project.lines_changed()).to(equal([("#### OrderLine <<Value Object>>", "#### OrderLine <<Entity>>")]))
        with and_("the knowledge graph holds the fact as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on the node's heading in its markdown file | DDD | makes the aggregate's root | value object OrderLine | Aggregate Root, Entity | .context/domain-model.md | #### OrderLine <<Aggregate Root>> <<Entity>>"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with when("the Agent makes the aggregate's root the value object OrderLine through its node tool"):
            # Agent -> domain-class.set_stereotypes -> PersistentNode.persist(change) -> PersistentNode.headed
            #   -> DomainClass.heading_with -> NodeLines.heading_written -> DomainClass.heading_taken
            #   -> MovedInGraph.read_again -> DomainModelAsRead -> ChangeLog.passed("markdown")
            self.project.call_from_chat("domain-class.set_stereotypes", file=DOMAIN_MODEL, read_path="ordering/order/order-line", stereotypes=["Aggregate Root", "Entity"])
        with then(".context/domain-model.md writes #### OrderLine <<Aggregate Root>> <<Entity>> as the value object OrderLine's heading, every other line as it was"):
            expect(self.project.lines_changed()).to(equal([("#### OrderLine <<Value Object>>", "#### OrderLine <<Aggregate Root>> <<Entity>>")]))
        with and_("the knowledge graph holds the fact as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("Each practice writes a fact of its node on the node's heading in its markdown file | DDD | makes a value object of | root Order | Value Object | .context/domain-model.md | #### Order <<Value Object>>"):
        with given("the markdown format is active for the DDD practice"):
            self.project = MarkdownProject(DOMAIN_MODEL, DOMAIN_MODEL_TEXT, "ddd", "model")
        with when("the Agent makes a value object of the root Order through its node tool"):
            # Agent -> domain-class.set_stereotypes -> PersistentNode.persist(change) -> PersistentNode.headed
            #   -> DomainClass.heading_with -> NodeLines.heading_written -> DomainClass.heading_taken
            #   -> MovedInGraph.read_again -> DomainModelAsRead -> ChangeLog.passed("markdown")
            self.project.call_from_chat("domain-class.set_stereotypes", file=DOMAIN_MODEL, read_path="ordering/order/order", stereotypes=["Value Object"])
        with then(".context/domain-model.md writes #### Order <<Value Object>> as the root Order's heading, every other line as it was"):
            expect(self.project.lines_changed()).to(equal([("#### Order <<Aggregate Root>> <<Entity>>", "#### Order <<Value Object>>")]))
        with and_("the knowledge graph holds the fact as a read of the file does now"):
            held = self.project.nodes_held()
            expect(held).to(equal(self.project.nodes_read_again()))
        with and_("the markdown format has passed the edit in the Change Log"):
            expect(self.project.markdown_passed).to(equal(self.project.last_change))

    with scenario("A rename markdown cannot write yet fails for markdown alone and keeps the change"):
        with given("the markdown format is active for the DDD practice's model, and python for its tactics, and .context/domain-model.md writes the repository OrderRepository as a block inside the card of its root Order, which markdown cannot rename yet"):
            self.model_text = DOMAIN_MODEL_TEXT.replace("\n#### OrderRepository <<Repository>>\n\n", "\n**OrderRepository** «Repository»\n")
            self.project = MarkdownProject(DOMAIN_MODEL, self.model_text, "ddd", "model", also={AGGREGATE_CODE: AGGREGATE_CODE_TEXT, BOUNDED_CONTEXT: "# Ordering\n"})
            self.project.server.invoke("fidelity-session-output.choose_format", {"session": SESSION_FILE, "practice": "ddd", "fidelity": "tactics", "format": "python", "is_chosen": True})
            self.failures = FailuresTold()
        with when("the Agent renames the repository OrderRepository its code declares, naming it by ordering/order/order.py"):
            # Agent -> domain-class.rename -> PersistentNode.persist(change) -> PersistentNode.write_in("markdown", change)
            #   -> PersistentNode._place_renamed -> DomainClass.renamed_on_own_lines -> OwnLinesNotWritten -> WriteFailuresTold.failed(FailedWrite)
            self.project.call_from_chat("domain-class.rename", file=AGGREGATE_CODE, read_path="ordering/order/order-repository", name="OrderArchive")
        with then("the chat is sent a Failed Write naming the rename, the markdown format and the code file"):
            expect([told for told in self.failures.told if told.startswith(f"markdown could not write change 1 (rename on ordering/order/order-repository) to {AGGREGATE_CODE}")]).not_to(be_empty)
        with and_(".context/domain-model.md is as it was"):
            expect(self.project.written).to(equal(self.model_text))
        with and_("the Change Log keeps the rename for the model's markdown while python has passed it"):
            log = ToolCall({}, self.project.root).session.graph.changes
            expect((log.position_of(FidelityFormat("ddd", "model", "markdown")), log.position_of(FidelityFormat("ddd", "tactics", "python")))).to(equal((0, 1)))
            logging.getLogger("harness.graph.write_failures").removeHandler(self.failures)
