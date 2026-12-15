"""Every fact, link and place of a UX map's parts, changed through its node tool on the map of *map_edits_fixture*, kept
nested, as the knowledge graph's slice and in its mockup's page: the map says it, its board and its UX context are
written with it, no format fails or waits, and the graph holds what a fresh read of the files gives. The examples are
written once, as a shared context, and run for each way the map is kept."""

from expects import equal, expect
from mamba import before, context, description, included_context, it, shared_context

from cdd_guidance.practices.ux.model.html.nodes import HtmlUxMap
from cdd_guidance.practices.ux.model.json.map_edits_fixture import CONTEXT_FILE, NESTED, REFUSED, MapEdited, sliced_map
from cdd_guidance.practices.ux.model.markdown.nodes import MarkdownUxMap
from harness.agent_tools.agent_tools import ToolsetReference
from harness.guidance.node_tools import PracticeNodeTools
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from harness.mcp.mcp_server import ProjectToolsets

with shared_context("a map whose every part was edited"):
    with it("should refuse none of the edits"):
        expect(self.edited.refused).to(equal({}))

    with it("should hold what each edit wrote in the part it changes"):
        expect(self.edited.unlike).to(equal({}))

    with it("should leave no format failed or waiting"):
        expect(self.edited.unwritten).to(equal({}))

    with it("should hold on the graph the map a fresh read of its file gives"):
        expect(self.document).to(equal(self.edited.written))

    with it("should hold on the graph each part on the line, and with the links, a fresh read gives it"):
        expect(self.edited.said_unlike()).to(equal({}))

    with it("should write the map's scope, notes and invariants in its UX context"):
        held = self.document["context"]
        expect((self.context.scope, self.context.context.notes, self.context.context.invariants)).to(equal((self.document["scope"], held["notes"], held["invariants"])))


with description("a UX map edited through its node tools"):
    with context("that is kept nested"):
        with before.all:
            self.edited = MapEdited(NESTED)
            self.document = self.edited.document
            self.context = MarkdownUxMap().parse(self.edited.text_of(CONTEXT_FILE))

        with included_context("a map whose every part was edited"):
            pass

    with context("that is kept as the knowledge graph's slice"):
        with before.all:
            self.edited = MapEdited(sliced_map())
            self.document = self.edited.document
            self.context = MarkdownUxMap().parse(self.edited.text_of(CONTEXT_FILE))

        with included_context("a map whose every part was edited"):
            pass

    with context("that is kept in its mockup's page"):
        with before.all:
            self.edited = MapEdited()
            self.document = self.edited.document
            self.context = MarkdownUxMap().parse(self.edited.text_of(CONTEXT_FILE))
            self.page = self.edited.text_of(self.edited.file)
            self.drawn = HtmlUxMap().copy_of(HtmlUxMap().parse(self.page)).save()

        with included_context("a map whose every part was edited"):
            pass

        with it("should draw the page as a render of the whole map draws it"):
            expect(self.page).to(equal(self.drawn))

    with context("asked for an edit its part cannot hold"):
        with before.all:
            self.edited = MapEdited(NESTED, REFUSED)

        with it("should refuse each, saying what the part can hold"):
            expect(self.edited.refused_as()).to(equal([edit.holds for edit in REFUSED]))

        with it("should leave the file as it was"):
            expect(self.edited.text_of(self.edited.file)).to(equal(NESTED))


with description("UX's node toolsets, served to a chat"):
    with before.all:
        self.toolsets = ProjectToolsets()
        self.toolsets.start(ToolsetReference.of(kind) for kind in PracticeNodeTools(PRACTICE_CATALOGUE.create("ux", fidelity=None)).toolset_classes())

    with it("should all be served, none skipped"):
        expect(self.toolsets.skipped.as_data).to(equal([]))
