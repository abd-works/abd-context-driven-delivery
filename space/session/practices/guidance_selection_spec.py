"""Specs for a page's waiting read of the guidance selection, the long poll that waits for the selection's version to
rise: its wait holds no interpreter, so the cdd server's watch counts it as waiting (#142)."""

import threading
import time
from types import SimpleNamespace
from unittest.mock import patch

from expects import be_above, be_below, equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from harness.agent_tools.thread_waits import THREAD_WAITS
from space.session.practices.guidance_selection import GuidanceSelection, ViolationsReport
from space.session.practices.practice_session_output import Practice

# Long enough to measure; short enough to keep each example inside the unit tier's budget.
WAIT_SECONDS = 0.01


class _Record:
    """A session's record holding only the guidance selection's version, as session.json holds it."""

    def __init__(self) -> None:
        self.fields = SimpleNamespace(guidance=SimpleNamespace(version=0))

    @property
    def fields_on_disk(self):
        return self.fields

    def update(self, change, said: str) -> None:
        change(self.fields)

    def read_again(self) -> None:
        pass


def _changed_after(selection: GuidanceSelection, seconds: float) -> threading.Thread:
    """Another call that changes the selection after seconds, waking the waiting read."""

    def change():
        time.sleep(seconds)
        selection.changed()

    changer = threading.Thread(target=change)
    changer.start()
    return changer


with description("a waiting read of the guidance selection") as self:
    with before.each:
        self.selection = GuidanceSelection(SimpleNamespace(record=_Record()))

    with context("that waits for another call to change the selection"):
        with before.each:
            thread = threading.get_ident()
            began = time.perf_counter()
            waited_before = THREAD_WAITS.seconds_waited(thread)
            changer = _changed_after(self.selection, WAIT_SECONDS)
            self.selection.wait_past(0)
            self.seconds_waited = THREAD_WAITS.seconds_waited(thread) - waited_before
            self.seconds_taken = time.perf_counter() - began
            changer.join()

        with it("should return with the version raised"):
            expect(self.selection.version).to(equal(1))

        with it("should count its wait for the change as waiting"):
            expect(self.seconds_waited).to(be_above(WAIT_SECONDS * 0.9))

        with it("should hold its thread running Python for almost none of the read"):
            expect(self.seconds_taken - self.seconds_waited).to(be_below(WAIT_SECONDS))


# The answer the selection is read in: what it counts is held for it.
ANSWER = 1


class _LiveGraphRules:
    """A session's choice of rules, every rule counted, beside a live graph holding one violation of rule on the nodes
    of practice. Each violation it hands over is new and has no hash, as a *HeldViolation* need not; it counts how often
    the live graph is asked."""

    def __init__(self, practice: str, rule: str) -> None:
        self._practice = practice
        self._rule = rule
        self.asks = 0

    def collection_on(self, key: str) -> bool:
        return False

    def rule_off(self, key: str) -> bool:
        return False

    def violations_of(self, practice: str, slugs: list[str]) -> list[SimpleNamespace]:
        self.asks += 1
        return [SimpleNamespace(rule=self._rule, node_id="Ticket.settings_of", practice=practice)] if practice == self._practice and self._rule in slugs else []


def _selection_choosing(practice, stages: list[str], chosen: _LiveGraphRules, overlays: tuple[str, ...] = ()) -> GuidanceSelection:
    """The guidance selection of a session working on practice alone in stages, its rules chosen by chosen, overlaying
    the patterns named in overlays."""
    practice.session = SimpleNamespace(rules_chosen=chosen)
    record = _Record()
    record.fields.guidance.stages = stages
    session = SimpleNamespace(record=record, answer=ANSWER, rules_chosen=chosen, session_graph=SimpleNamespace(checkout_graph=None), overlays=list(overlays))
    session.practices = SimpleNamespace(every=[_EnabledPractice(practice, session)])
    session.pattern_overlays = lambda: _PatternsMade.of(tuple(session.overlays))
    session.guidance = GuidanceSelection(session)
    return session.guidance


class _EnabledPractice(Practice):
    """A session's practice that is on, whatever its session's record keeps."""

    @property
    def enabled(self) -> bool:
        return True


class _PatternsMade:
    """The pattern overlays a session made for the overlays it names, counting how often one is made."""

    made = 0

    @classmethod
    def of(cls, overlays: tuple[str, ...]):
        from harness.graph.pattern_overlays import PatternOverlays

        cls.made += 1
        return PatternOverlays(list(overlays))


# Count Violations, 'A violation of a rule two chosen fidelities carry counts once on its practice'.
with description("the violations a guidance selection counts on each practice") as self:
    with before.all:
        # Read once: its markdown holds every rule of the practice.
        self.clean_engineering = CleanEngineering()

    with context("with Clean Engineering's model and code chosen, and one violation of a rule both carry"):
        with before.each:
            self.chosen = _LiveGraphRules("clean_engineering", "refuse-unreadable-input")
            self.selection = _selection_choosing(self.clean_engineering, ["specification", "implementation"], self.chosen)
            self.practice = next(practice for practice in self.selection.practices if practice.name == "clean_engineering")

        with it("should count it on each of the two fidelities' rules"):
            counts = {collection.key: collection.violation_count for collection in self.selection.rules}
            expect((counts["clean_engineering/model"], counts["clean_engineering/code"])).to(equal((1, 1)))

        with it("should count it once on the practice's chip"):
            expect(self.practice.violation_count).to(equal(1))

        with it("should count it once among every practice's violations, as the Knowledge Graph adds them up"):
            expect([violation.rule for violation in self.selection.violations_counted]).to(equal(["refuse-unreadable-input"]))

        with it("should ask the live graph once for the practice in an answer, however many counts read it"):
            self.chosen.asks = 0
            [self.practice.violation_count, self.selection.violations_counted, self.selection.violations_counted_on("clean_engineering")]
            expect(self.chosen.asks).to(equal(1))

        with it("should count no violation on a practice whose rules the selection does not show"):
            expect(self.selection.violations_counted_on("stories")).to(equal([]))




# The rules of stories as the session's guidance holds them: its shared rules and each fidelity's own.
RULES = {"stories": ["verb-noun-format"], "stories/story_map": ["story-has-actor"], "stories/scenarios": ["given-when-then"]}


class _FileNotRead(Exception):
    """A file the session's read cannot read."""


class _ReportedSession:
    """A session working on stories, listing files for each fidelity named in files, whose read of a file answers the
    violations of the rules files names for it, and fails on a file named unreadable. Its rules are each collection of
    RULES, every rule on until turned off."""

    def __init__(self, files: dict[str, dict[str, list[str]]], unreadable: tuple[str, ...] = ()) -> None:
        self._files = files
        self._unreadable = unreadable
        self.collections = {key: SimpleNamespace(key=key, is_on=True, rules=[SimpleNamespace(slug=slug, is_on=True) for slug in slugs]) for key, slugs in RULES.items()}
        fidelities = [SimpleNamespace(slug=f"stories-{name}", name=name, practice_guidance=SimpleNamespace(key="stories")) for name in files]
        listing = SimpleNamespace(of_fidelity=lambda slug, entry: entry)
        self.guidance = SimpleNamespace(covered=fidelities, listing=lambda slugs: listing, rules=list(self.collections.values()))
        self.practices = SimpleNamespace(every=[SimpleNamespace(name="stories", of_fidelity=self._output_of)])

    def _output_of(self, fidelity) -> SimpleNamespace:
        entries = [SimpleNamespace(path=path, exists=True, is_listed=True) for path in self._files[fidelity.name]]
        return SimpleNamespace(written=SimpleNamespace(files_to_review=lambda: {"markdown": entries}))

    def file(self, path: str, rules: bool) -> SimpleNamespace:
        if path in self._unreadable:
            raise _FileNotRead(f"{path} is not UTF-8")
        broken = next(files[path] for files in self._files.values() if path in files)
        return SimpleNamespace(violations=[SimpleNamespace(violation=SimpleNamespace(rule=rule)) for rule in broken])


STORY_MAP_FILES = {".context/story-map.md": ["story-has-actor", "verb-noun-format"]}
SCENARIOS_FILES = {"story_tests/cart/add-book.md": ["given-when-then", "verb-noun-format"], "story_tests/cart/remove-book.md": ["verb-noun-format"]}


def rules_of(report: ViolationsReport) -> list[str]:
    return [violation.rule for violation in report.violations]


# Filter All UIs By Rules And Violations, Open Violations Window: the right panel's report lists what the count counts.
with description("the violations report a rules count opens") as self:
    with context("of one fidelity's own rules"):
        with before.each:
            self.session = _ReportedSession({"story_map": STORY_MAP_FILES, "scenarios": SCENARIOS_FILES})
            self.report = ViolationsReport(self.session, "stories", ["story_map"]).read()

        with it("should list the violations of that fidelity's rules alone, in its own files"):
            expect(rules_of(self.report)).to(equal(["story-has-actor"]))

        with it("should be headed with the practice and the fidelity in words"):
            expect(self.report.title).to(equal("stories story map"))

    with context("of a practice's shared rules"):
        with before.each:
            self.report = ViolationsReport(_ReportedSession({"story_map": STORY_MAP_FILES, "scenarios": SCENARIOS_FILES}), "stories", [""]).read()

        with it("should list the violations of the shared rules in the files of every fidelity of the practice"):
            expect(rules_of(self.report)).to(equal(["verb-noun-format"] * 3))

        with it("should be headed with the practice's shared rules"):
            expect(self.report.title).to(equal("stories shared rules"))

    # Open Violations Window, 'A count in the Knowledge Graph opens its practice's violations in the right panel': the
    # page read one report for each fidelity and joined them, and headed the joined one with a title of its own.
    with context("of several fidelities of a practice, as a count in the Knowledge Graph opens them"):
        with before.each:
            self.report = ViolationsReport(_ReportedSession({"story_map": STORY_MAP_FILES, "scenarios": SCENARIOS_FILES}), "stories", ["story_map", "scenarios"]).read()

        with it("should list the violations of each fidelity's own rules, in each fidelity's files"):
            expect(rules_of(self.report)).to(equal(["story-has-actor", "given-when-then"]))

        with it("should count the files each fidelity listed and read"):
            expect((self.report.files_listed, self.report.files_read)).to(equal((3, 3)))

        with it("should be headed with the practice in words"):
            expect(self.report.title).to(equal("stories"))

    # Open Violations Window, 'The right panel tells each file it reads while the report is read'.
    with context("that is read"):
        with it("should tell each file it reads, numbered over every file of every fidelity"):
            told: list[str] = []
            with patch("space.session.practices.guidance_selection.report_progress", told.append):
                ViolationsReport(_ReportedSession({"story_map": STORY_MAP_FILES, "scenarios": SCENARIOS_FILES}), "stories", ["story_map", "scenarios"]).read()
            expect(told).to(equal(["Reading 1 of 3 files: .context/story-map.md", "Reading 2 of 3 files: story_tests/cart/add-book.md", "Reading 3 of 3 files: story_tests/cart/remove-book.md"]))

    with context("with a file it cannot read"):
        with before.each:
            self.report = ViolationsReport(_ReportedSession({"scenarios": SCENARIOS_FILES}, unreadable=("story_tests/cart/add-book.md",)), "stories", [""]).read()

        with it("should name the file and why in its problems"):
            expect(self.report.problems).to(equal(["story_tests/cart/add-book.md was not read: story_tests/cart/add-book.md is not UTF-8"]))

        with it("should go on to read the files after it"):
            expect((self.report.files_listed, self.report.files_read, rules_of(self.report))).to(equal((2, 1, ["verb-noun-format"])))

    with context("with a rule turned off alone"):
        with before.each:
            self.session = _ReportedSession({"scenarios": SCENARIOS_FILES})
            self.session.collections["stories/scenarios"].rules[0].is_on = False

        with it("should leave that rule's violations out while its rules are on"):
            expect(rules_of(ViolationsReport(self.session, "stories", ["scenarios"]).read())).to(equal([]))

        with it("should list every rule's violations while its rules are off, as the count counts them"):
            self.session.collections["stories/scenarios"].is_on = False
            expect(rules_of(ViolationsReport(self.session, "stories", ["scenarios"]).read())).to(equal(["given-when-then"]))


# Show Only Chosen Stages And Fidelities In Every Open UI: the person, 2026-12-17, "if i filter on dscovery only - stroy UI
# and KG shows scenarios", with All files chosen.
with description("the node types a guidance selection narrows every view to") as self:
    with before.all:
        from cdd_guidance.practices.stories.stories import Stories

        self.stories = Stories()

    with context("with Discovery alone chosen and every file shown"):
        with before.each:
            self.selection = _selection_choosing(self.stories, ["discovery"], _LiveGraphRules("stories", "verb-noun-format"))
            self.selection._session.record.fields.guidance.files_shown = "all"

        with it("should keep stories and leave scenarios out"):
            types = self.selection.graph_filter["types"]
            expect(("Story" in types, "Scenario" in types)).to(equal((True, False)))

        with it("should name no file a node must be written in"):
            expect("written_in" in self.selection.graph_filter).to(equal(False))


# The cdd_tool overlay's nodes in the Knowledge Graph (card c966afbaeaa2): the page keeps its trees to the node types the
# selection shows, by name, so a node type an overlay adds is shown with the type its is: refines.
with description("the node types a guidance selection shows of an overlay chosen for the session") as self:
    with before.all:
        import cdd_guidance.patterns  # noqa: F401  registers the patterns CDD ships

        self.clean_engineering = CleanEngineering()

    with context("with Implementation alone chosen on Clean Engineering and the cdd_tool overlay chosen"):
        with before.each:
            self.selection = _selection_choosing(self.clean_engineering, ["implementation"], _LiveGraphRules("clean_engineering", "refuse-unreadable-input"), ("cdd_tool",))
            self.types = self.selection.node_types_shown

        with it("should show the domain module, as the module it refines shows"):
            expect("CddDomainModule" in self.types).to(equal(True))

        with it("should show the domain class, its data fields and its operations, as the class, property and operation they refine show"):
            expect([node_type in self.types for node_type in ("CddDomainClass", "CddDataField", "CddAgenticOperation")]).to(equal([True, True, True]))

        with it("should show the CDD annotations, as the annotation they refine shows"):
            expect("CddAnnotation" in self.types).to(equal(True))

        with it("should show what an operation publishes, which refines no type and no fidelity makes, with any of its practice's types"):
            expect([node_type in self.types for node_type in ("CddMcpTool", "CddSkill", "CddGeneratedRoutes")]).to(equal([True, True, True]))

        with it("should narrow every view of the graph to them too"):
            self.selection._session.record.fields.guidance.files_shown = "all"
            expect("CddDomainClass" in self.selection.graph_filter["types"]).to(equal(True))

        with it("should make the session's pattern overlays once however often it is asked"):
            _PatternsMade.made = 0
            [self.selection.node_types_shown for _ in range(3)]
            expect(_PatternsMade.made).to(be_below(2))

    with context("with Discovery alone chosen on Clean Engineering and the cdd_tool overlay chosen"):
        with before.each:
            self.types = _selection_choosing(self.clean_engineering, ["discovery"], _LiveGraphRules("clean_engineering", "refuse-unreadable-input"), ("cdd_tool",)).node_types_shown

        with it("should show the domain module, as the module it refines shows"):
            expect("CddDomainModule" in self.types).to(equal(True))

        with it("should leave the domain class out, as the class it refines does not show"):
            expect("CddDomainClass" in self.types).to(equal(False))

    with context("with no overlay chosen"):
        with it("should show no node type of an overlay"):
            types = _selection_choosing(self.clean_engineering, ["implementation"], _LiveGraphRules("clean_engineering", "refuse-unreadable-input")).node_types_shown
            expect([node_type for node_type in types if node_type.startswith("Cdd")]).to(equal([]))


# Card 1fdf43015170, the judge's fault 1: whether the stages chosen show a story's scenarios is the selection's answer,
# which every page reads; no page works it out from the node types shown.
with description("whether a guidance selection shows the scenarios of a story") as self:
    with before.all:
        from cdd_guidance.practices.stories.stories import Stories

        self.stories = Stories()

    with it("should not show them with Discovery alone chosen"):
        selection = _selection_choosing(self.stories, ["discovery"], _LiveGraphRules("stories", "verb-noun-format"))
        expect(selection.shows_scenarios).to(equal(False))

    with it("should show them with Specification chosen beside it"):
        selection = _selection_choosing(self.stories, ["discovery", "specification"], _LiveGraphRules("stories", "verb-noun-format"))
        expect(selection.shows_scenarios).to(equal(True))

    with it("should show them with every stage chosen, as every node type shows"):
        selection = _selection_choosing(self.stories, ["discovery", "specification", "implementation", "hardening"], _LiveGraphRules("stories", "verb-noun-format"))
        expect(selection.shows_scenarios).to(equal(True))


# Show Only Chosen Formats In Every Open UI, walked 2026-12-19: with the diagram chip off, Session files listed the UX
# mockup's design canvases, since a canvas.json reads as json by its extension; the fidelity declares it in its
# claude_artifact output, which the diagram chip stands for.
with description("the formats a guidance selection says a fidelity declares a file in") as self:
    with before.all:
        from cdd_guidance.practices.ux.ux import Ux

        self.selection = _selection_choosing(Ux(), ["specification"], _LiveGraphRules("ux", "screen-has-regions"))

    with it("should name the Claude artifact for a design canvas's canvas.json, wherever its folder lies"):
        canvas = ".sessions/_complete/maintain-tickets-on-board/design-canvas/version-1/project/canvas.json"
        expect(self.selection.formats_declaring("ux-mockup", canvas)).to(equal(["claude_artifact"]))

    with it("should name none for a file the fidelity does not declare"):
        expect(self.selection.formats_declaring("ux-mockup", "notes/plan.json")).to(equal([]))
