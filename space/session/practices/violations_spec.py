"""Specs for the violations a session counts, on each practice's chip and in the Knowledge Graph, and for the report a
count opens in the right panel."""

from types import SimpleNamespace
from unittest.mock import patch

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from space.session.practices.violations import ViolationsReport
from space.session.spec_support.guidance_session import LiveGraph, session_choosing


# Count Violations, 'A violation of a rule two chosen fidelities carry counts once on its practice'.
with description("the violations a session counts on each practice") as self:
    with before.all:
        # Read once: its markdown holds every rule of the practice.
        self.clean_engineering = CleanEngineering()

    with context("with Clean Engineering's model and code chosen, and one violation of a rule both carry"):
        with before.each:
            self.live_graph = LiveGraph("clean_engineering", "refuse-unreadable-input")
            self.session = session_choosing(self.clean_engineering, ["specification", "implementation"], self.live_graph)
            self.practice = next(practice for practice in self.session.practices.every if practice.name == "clean_engineering")

        with it("should count it on each of the two fidelities' rules"):
            counts = {collection.key: collection.violation_count for collection in self.session.rules.shown}
            expect((counts["clean_engineering/model"], counts["clean_engineering/code"])).to(equal((1, 1)))

        with it("should count it once on the practice's chip"):
            expect(self.practice.violations.count).to(equal(1))

        with it("should count it once among every practice's violations, as the Knowledge Graph adds them up"):
            expect([violation.rule for violation in self.session.rules.violations_counted]).to(equal(["refuse-unreadable-input"]))

        with it("should ask the live graph once for the practice in an answer, however many counts read it"):
            self.live_graph.asks = 0
            [self.practice.violations.count, self.session.rules.violations_counted, self.session.rules.violations_counted_on("clean_engineering")]
            expect(self.live_graph.asks).to(equal(1))

        with it("should count no violation on a practice whose rules the session does not show"):
            expect(self.session.rules.violations_counted_on("stories")).to(equal([]))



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
        self.stages = SimpleNamespace(covered=fidelities)
        self.files_filter = SimpleNamespace(listing=lambda slugs: listing)
        self.rules = SimpleNamespace(shown=list(self.collections.values()))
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
            with patch("space.session.practices.violations.report_progress", told.append):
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
