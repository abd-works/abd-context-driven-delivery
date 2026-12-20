"""Specs for what a session's files filter, with the stages and practices chosen and the patterns overlaid, narrows
every view of the session's knowledge graph to."""

from expects import be_below, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from space.session.spec_support.guidance_session import LiveGraph, PatternsMade, session_choosing



# Show Only Chosen Stages And Fidelities In Every Open UI: the person, 2026-12-17, "if i filter on dscovery only - stroy UI
# and KG shows scenarios", with All files chosen.
with description("the node types a session's files filter narrows every view to") as self:
    with before.all:
        from cdd_guidance.practices.stories.stories import Stories

        self.stories = Stories()

    with context("with Discovery alone chosen and every file shown"):
        with before.each:
            self.session = session_choosing(self.stories, ["discovery"], LiveGraph("stories", "verb-noun-format"))
            self.session.record.fields.guidance.files_shown = "all"

        with it("should keep stories and leave scenarios out"):
            types = self.session.files_filter.graph_filter["types"]
            expect(("Story" in types, "Scenario" in types)).to(equal((True, False)))

        with it("should name no file a node must be written in"):
            expect("written_in" in self.session.files_filter.graph_filter).to(equal(False))


# The cdd_tool overlay's nodes in the Knowledge Graph (card c966afbaeaa2): the page keeps its trees to the node types the
# selection shows, by name, so a node type an overlay adds is shown with the type its is: refines.
with description("the node types a session's files filter shows of an overlay chosen for the session") as self:
    with before.all:
        import cdd_guidance.patterns  # noqa: F401  registers the patterns CDD ships

        self.clean_engineering = CleanEngineering()

    with context("with Implementation alone chosen on Clean Engineering and the cdd_tool overlay chosen"):
        with before.each:
            self.session = session_choosing(self.clean_engineering, ["implementation"], LiveGraph("clean_engineering", "refuse-unreadable-input"), ("cdd_tool",))
            self.types = self.session.files_filter.node_types_shown

        with it("should show the domain module, as the module it refines shows"):
            expect("CddDomainModule" in self.types).to(equal(True))

        with it("should show the domain class, its data fields and its operations, as the class, property and operation they refine show"):
            expect([node_type in self.types for node_type in ("CddDomainClass", "CddDataField", "CddAgenticOperation")]).to(equal([True, True, True]))

        with it("should show the CDD annotations, as the annotation they refine shows"):
            expect("CddAnnotation" in self.types).to(equal(True))

        with it("should show what an operation publishes, which refines no type and no fidelity makes, with any of its practice's types"):
            expect([node_type in self.types for node_type in ("CddMcpTool", "CddSkill", "CddGeneratedRoutes")]).to(equal([True, True, True]))

        with it("should narrow every view of the graph to them too"):
            self.session.record.fields.guidance.files_shown = "all"
            expect("CddDomainClass" in self.session.files_filter.graph_filter["types"]).to(equal(True))

        with it("should make the session's pattern overlays once however often it is asked"):
            PatternsMade.made = 0
            [self.session.files_filter.node_types_shown for _ in range(3)]
            expect(PatternsMade.made).to(be_below(2))

    with context("with Discovery alone chosen on Clean Engineering and the cdd_tool overlay chosen"):
        with before.each:
            self.types = session_choosing(self.clean_engineering, ["discovery"], LiveGraph("clean_engineering", "refuse-unreadable-input"), ("cdd_tool",)).files_filter.node_types_shown

        with it("should show the domain module, as the module it refines shows"):
            expect("CddDomainModule" in self.types).to(equal(True))

        with it("should leave the domain class out, as the class it refines does not show"):
            expect("CddDomainClass" in self.types).to(equal(False))

    with context("with no overlay chosen"):
        with it("should show no node type of an overlay"):
            types = session_choosing(self.clean_engineering, ["implementation"], LiveGraph("clean_engineering", "refuse-unreadable-input")).files_filter.node_types_shown
            expect([node_type for node_type in types if node_type.startswith("Cdd")]).to(equal([]))


# Card 1fdf43015170, the judge's fault 1: whether the stages chosen show a story's scenarios is the selection's answer,
# which every page reads; no page works it out from the node types shown.
with description("whether a session's files filter shows the scenarios of a story") as self:
    with before.all:
        from cdd_guidance.practices.stories.stories import Stories

        self.stories = Stories()

    with it("should not show them with Discovery alone chosen"):
        session = session_choosing(self.stories, ["discovery"], LiveGraph("stories", "verb-noun-format"))
        expect(session.files_filter.shows_scenarios).to(equal(False))

    with it("should show them with Specification chosen beside it"):
        session = session_choosing(self.stories, ["discovery", "specification"], LiveGraph("stories", "verb-noun-format"))
        expect(session.files_filter.shows_scenarios).to(equal(True))

    with it("should show them with every stage chosen, as every node type shows"):
        session = session_choosing(self.stories, ["discovery", "specification", "implementation", "hardening"], LiveGraph("stories", "verb-noun-format"))
        expect(session.files_filter.shows_scenarios).to(equal(True))


# Show Only Chosen Formats In Every Open UI, walked 2026-12-19: with the diagram chip off, Session files listed the UX
# mockup's design canvases, since a canvas.json reads as json by its extension; the fidelity declares it in its
# claude_artifact output, which the diagram chip stands for.
with description("the formats a session's stages say a fidelity declares a file in") as self:
    with before.all:
        from cdd_guidance.practices.ux.ux import Ux

        self.stages = session_choosing(Ux(), ["specification"], LiveGraph("ux", "screen-has-regions")).stages

    with it("should name the Claude artifact for a design canvas's canvas.json, wherever its folder lies"):
        canvas = ".sessions/_complete/maintain-tickets-on-board/design-canvas/version-1/project/canvas.json"
        expect(self.stages.formats_declaring("ux-mockup", canvas)).to(equal(["claude_artifact"]))

    with it("should name none for a file the fidelity does not declare"):
        expect(self.stages.formats_declaring("ux-mockup", "notes/plan.json")).to(equal([]))
