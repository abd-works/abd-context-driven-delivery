"""BDD spec — Validate action."""
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
for _cat in ("cdd_guidance/practices", "tools", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

import json
import os
import stat
import shutil
import threading
from datetime import datetime, timezone

from expects import contain, equal, expect, raise_error, start_with
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import AgentInstructions
from harness.agent_tools.tool_call import ToolCall
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject
from harness.guidance.fixtures.sample_tool.sample_tool_host import (
    SamplePracticeGuidance,
)
import space.session.validation.validation_report as validation_report_module
from harness.graph.saved_graph import SavedGraph
from cdd_guidance.actions.validate.report_files import ReportFiles
from space.session.files.session_files import EmptyPathNamedError, NamedPathNotFoundError
from cdd_guidance.actions.validate.checked_graph import NothingInAreas
from cdd_guidance.actions.validate.validate import UnknownRule, Validate
from cdd_guidance.actions.validate.validate_examples import ENTITY_ROOT_FILE, OVER_LIMIT, SPEC_FILE, STORY_FILE, OrdersAndReturns, SampleWorkingCopy, working_in
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns a session can overlay
from space.session.spec_support.spec_folders import SPEC_FOLDERS



# A BDD sketch, which no graph reading reads a node from.
_BDD_SKETCH = """Fidelity: behavior

## behavior driven development:

### a cart

#### when the cart is new

```
it should hold no lines
```
"""
# "Boarding Stuff" opens with a gerund, which verb-noun-format rejects. A word missing from the verb list passes, so the fixture needs an opening the rule flags.
_STORY_MAP = "# (E) Move Work On Board\n\n## (E) Display Board\n\n### (S) Person --> Open Board\n\n### (S) Person --> Boarding Stuff\n"
_INVOICE_MODEL = "# Orders\n\n## **Invoice** <<Entity Root>>\nA bill.\n\n### + pay(): void\n"
# A story map no checked rule fails, whose story Handle Ticket opens with a generic verb: a rule that requires a judge
# lists it as a candidate.
_MAP_WITH_A_CANDIDATE = (
    "# (E) Move Work On Board\n\n"
    "## (E) Display Board\n\n### (S) Person --> Open Board\n\n### (S) Person --> Close Board\n\n"
    "## (E) Change Ticket\n\n### (S) Person --> Handle Ticket\n\n### (S) Person --> Archive Ticket\n\n"
    "## (E) Review Report\n\n### (S) Person --> Read Report\n\n### (S) Person --> Accept Violation\n"
)
# The scenarios of the story map's Open Board story, in the file a story's heading links to.
_EMPTY_DRAWIO = '<mxfile><diagram name="Story Map"><mxGraphModel><root><mxCell id="0" /></root></mxGraphModel></diagram></mxfile>\n'
_OPEN_BOARD_SCENARIOS ="""from story_test import given, scenario, story, then, when

# Epic: Move Work On Board
# Sub-epic: Display Board
# Map: ../../story-map.md#s-person----open-board

# Story: Open Board
# Actor: Person
with story("Open Board"):
    with scenario("Open the board"):
        with given("the board is closed"):
            pass
        with when("the Person opens the board"):
            pass
        with then("the board shows its columns"):
            pass
"""


def _write(root: Path, relative: str, text: str) -> None:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class _ClockAtOneSecond(datetime):
    """The clock a report's name is dated by, stopped, so two calls fall in the same second."""

    @classmethod
    def now(cls, tz=None):
        return datetime(2026, 11, 7, 3, 43, 43, tzinfo=timezone.utc)


class _StoryMapFolder:
    """A folder holding the story map, in a throwaway project whose main session a validate checks it in, made to work
    in root, a folder of it. declared makes the story map fidelity declare the story map, and its drawio, as its output;
    drawio writes that drawio."""

    _MAP = "board/.context/story-map.md"

    def __init__(self, root: str = "", declared: bool = False, drawio: bool = False, story_map: str = _STORY_MAP) -> None:
        self.project = ThrowawayProject()
        self.folder = Path(SPEC_FOLDERS.made(prefix="validate-"))
        _write(self.folder, self._MAP, story_map)
        if drawio:
            _write(self.folder, "board/.context/story-map.drawio", _EMPTY_DRAWIO)
        self.action = Validate(session=working_in(self.project, self.folder, self.folder / root))
        self.session = Path(self.action.session.work_folder)
        if declared:
            outputs = {"markdown": [str(self.folder / self._MAP)], "drawio": [str(self.folder / "board/.context/story-map.drawio")]}
            self.action.session.practice("stories").guidance.fidelities.entries["story_map"].session_output.written.output_paths = lambda: outputs

    def validate(self, guidance: str = "stories-story-map", paths: list[str] | None = None) -> str:
        return self.action.validate(guidance=[guidance], paths=paths or [self._MAP])

    def validate_lines(self) -> list[str]:
        log = self.session / "session.log"
        return [line for line in log.read_text(encoding="utf-8").splitlines() if " validate " in line]

    def close(self) -> None:
        self.project.close()
        shutil.rmtree(self.folder, ignore_errors=True)


def _report_of(guidance: list[str], overlays: tuple[str, ...] = (), **asked) -> str:
    """The report of one validate in a throwaway project whose session overlays those patterns."""
    project = ThrowawayProject()
    try:
        action = Validate(session=ToolCall(project=project.root).session)
        if overlays:
            action.session.choose_overlays(list(overlays))
        return action.validate(guidance=guidance, **asked)
    finally:
        project.close()


def _refusal_of(call) -> str:
    try:
        call()
    except NothingInAreas as refused:
        return str(refused)
    return ""


def _expanded_validate(action, arguments):
    return AgentInstructions.for_callable(Validate.validate, action).expand(
        arguments
    ).instructions


with description("a validate action on practice guidance") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()
        self.project = ThrowawayProject()
        self.guidance = SamplePracticeGuidance(format="markdown")
        self.action = Validate(session=ToolCall(project=self.project.root).session)

    with after.each:
        self.project.close()
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()

    with context("with no rule passed"):
        with before.all:
            self.unruled_project = ThrowawayProject()
            action = Validate(session=ToolCall(project=self.unruled_project.root).session)
            guidance = [SamplePracticeGuidance(format="markdown")]
            self.unruled_prose = _expanded_validate(action, {"guidance": guidance})
            self.unruled_report = action.validate(guidance=guidance)

        with after.all:
            self.unruled_project.close()

        with it("should document graph JSON in validate instructions"):
            expect(self.unruled_prose).to(contain("graph_return_nodes"))

        with it("should return validate instructions for every rule in one shot"):
            expect(self.unruled_report).to(contain("sample-rule-one"))

    with context("with one rule named"):
        with before.all:
            self.one_rule_report = _report_of(["stories-story-map"], rule="verb-noun-format")

        with it("should return validate instructions for that rule"):
            expect(self.one_rule_report).to(contain("Evaluate the current context against this rule (verb-noun-format)"))

        with it("should leave the fidelity's other rules out"):
            expect(self.one_rule_report).not_to(contain("Evaluate the current context against this rule (vocabulary-traces-to-domain-source)"))

    with context("with a rule named that no listed guidance has"):
        with it("should refuse the rule by name"):
            validate = lambda: self.action.validate(guidance=["stories-story-map"], rule="no-such-rule")
            expect(validate).to(raise_error(UnknownRule, contain("no rule 'no-such-rule'")))

        with it("should list the rules there are"):
            validate = lambda: self.action.validate(guidance=["stories-story-map"], rule="no-such-rule")
            expect(validate).to(raise_error(UnknownRule, contain("verb-noun-format")))

    # From pml-web: its pml_mern overlay's persistence-wraps-mid-tier-calls was refused as rule=, so checking that one
    # rule needed a whole validate.
    with context("with a rule named that a pattern the session overlays adds"):
        with before.all:
            self.overlay_report = _report_of(["clean-engineering-code"], ("lern_domain_driven",), rule="node-tier-uses-node-suffix")

        with it("should check that rule alone"):
            expect(self.overlay_report).to(contain("Evaluate the current context against this rule (node-tier-uses-node-suffix)"))

        with it("should leave the practice's own rules out"):
            expect(self.overlay_report).not_to(contain("Evaluate the current context against this rule (hide-inner-details)"))

    with context("with a fidelity active"):
        with it("should pass that fidelity's rules with the shared rules"):
            guidance = SamplePracticeGuidance(format="markdown", fidelity="sketch")
            report = self.action.validate(guidance=[guidance])
            expect(report).to(contain("sample-rule-one"))
            expect(report).to(contain("sketch-rule"))
            expect(report).not_to(contain("spec-rule"))

    with context("with stories practice guidance"):
        with before.all:
            self.practice_report = _report_of(["stories"])
            self.fidelity_report = _report_of(["scenarios"])

        with it("should load the shared rules collection from the whole practice slug"):
            expect(self.practice_report).to(contain("vocabulary-traces-to-domain-source"))

        with it("should load shared and fidelity rules when the fidelity slug is scenarios"):
            expect(self.fidelity_report).to(contain("vocabulary-traces-to-domain-source"))
            expect(self.fidelity_report).to(contain("gwt-steps-trace-to-domain-operations"))

    with context("with ddd and stories guidance"):
        with before.all:
            self.both_report = _report_of(["ddd", "stories"])

        with it("should return shared and active-fidelity rules from each practice"):
            expect(self.both_report).to(contain("ubiquitous-language-everywhere"))
            expect(self.both_report).to(contain("experts-words-preferred"))
            expect(self.both_report).to(contain("do-not-invent-requirements"))
            expect(self.both_report).to(contain("verb-noun-format"))

    with context("with graph JSON paths"):
        with it("should append a graph-rule report from summary JSON and still include AI rules"):
            fixture = Path(__file__).resolve().with_name("fixtures") / "sample-graph-violations.json"
            report = self.action.validate(
                guidance=[self.guidance],
                graph=str(fixture),
            )
            expect(report).to(contain("Graph rule validation"))
            expect(report).to(contain("limit-operation-parameters"))
            expect(report).to(contain("**[graph rule]**"))
            expect(report).to(contain("sample-rule-one"))
            expect(report).not_to(contain("vscode://"))
            expect(report).not_to(contain("file://"))
            expect(report).to(contain("#L10"))
            expect(report).to(contain("[src/example.ts]("))
            expect(report).not_to(contain("[src\\example.ts]"))

        with it("should return the graph-rule report when the MCP prompt expands validate"):
            fixture = Path(__file__).resolve().with_name("fixtures") / "sample-graph-violations.json"
            prose = _expanded_validate(
                self.action,
                {"guidance": [self.guidance], "graph": str(fixture)},
            )
            expect(prose).to(contain("limit-operation-parameters"))
            expect(prose).to(contain("[src/example.ts]("))
            expect(prose).to(contain("sample-rule-one"))

    with context("with a graph named by a path that is not there"):
        with it("should refuse the path by name, read from the project"):
            validate = lambda: self.action.validate(guidance=["clean-engineering-code"], graph="no/such/graph.json")
            expect(validate).to(raise_error(NamedPathNotFoundError, contain("nothing at no/such/graph.json")))

    # Each validate below reads a graph, so each runs once, in before.all.
    with context("with the saved graph"):
        with before.all:
            self.saved_project = ThrowawayProject()
            folder = Path(__file__).resolve().with_name("fixtures") / "saved-graph"
            graph = folder / ".context" / "graph.json"
            action = Validate(session=working_in(self.saved_project, folder, folder))
            # A session's graph is the one created for it in its own folder, so the fixture's graph is put there.
            session = Path(action.session.work_folder)
            session.mkdir(parents=True, exist_ok=True)
            shutil.copy(graph, session / "graph.json")
            self.prose = _expanded_validate(action, {"guidance": ["ddd-tactics"], "graph": True})
            self.named_report = action.validate(guidance=["clean-engineering-code"], graph=str(graph))

        with after.all:
            self.saved_project.close()

        with it("should report the guidance practice's graph hits from graph.json when graph is true"):
            expect(self.prose).to(contain("load-with-identity-in-hand"))
            expect(self.prose).to(contain("[src/orders/order.ts]("))
            expect(self.prose).not_to(contain("sampleOp"))

        with it("should read a saved graph document passed as the graph path"):
            expect(self.named_report).to(contain("sampleOp"))
            expect(self.named_report).not_to(contain("OrderRepository"))

    with context("with a clean-engineering-violations.json left in the session and no saved graph"):
        with before.all:
            self.left_project = ThrowawayProject()
            self.left_folder = Path(SPEC_FOLDERS.made(prefix="validate-"))
            action = Validate(session=working_in(self.left_project, self.left_folder, self.left_folder))
            session = Path(action.session.work_folder)
            session.mkdir(parents=True, exist_ok=True)
            shutil.copy(Path(__file__).resolve().with_name("fixtures") / "sample-graph-violations.json", session / "clean-engineering-violations.json")
            self.left_report = action.validate(guidance=["clean-engineering-code"], graph=True)

        with after.all:
            self.left_project.close()
            shutil.rmtree(self.left_folder, ignore_errors=True)

        with it("should not report that file's hits when graph is true"):
            expect(self.left_report).not_to(contain("sampleOp"))

    # Each validate below builds a graph, so each context makes its files and validates once, in before.all, and its
    # examples read what that left; a context whose examples change what the next would see makes files of its own.
    with context("with the edited files"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.edited_project = ThrowawayProject()
            self.edited = Path(SPEC_FOLDERS.made(prefix="validate-"))
            _write(self.edited, "src/orders/order.ts", OVER_LIMIT.format(name="Order"))
            _write(self.edited, "src/billing/invoice.ts", OVER_LIMIT.format(name="Invoice"))
            action = Validate(session=working_in(self.edited_project, self.edited, self.edited))
            self.edited_report = action.validate(guidance=["clean-engineering-code"], paths=["src/orders/order.ts"])

        with after.all:
            self.edited_project.close()
            shutil.rmtree(self.edited, ignore_errors=True)
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should report the rule violations in those files as they are now"):
            expect(self.edited_report).to(contain("limit-operation-parameters"))
            expect(self.edited_report).to(contain("[src/orders/order.ts]("))

        # A rule of scope all runs over the whole working copy whatever paths are given, and what it finds outside them is
        # reported, marked: Invoice, which nothing uses, is reported by delete-unused-classes, which judges the model
        # fidelity too since one thing is one node. Every other finding in a file outside the paths is left out.
        with it("should leave each finding in files outside the edited paths out, but a whole working copy rule's"):
            outside = [line for line in self.edited_report.splitlines() if "src/billing/invoice.ts" in line]
            expect([line for line in outside if "*(outside the paths this validate was given)*" not in line]).to(equal([]))

        with it("should mark a whole working copy rule's finding outside the edited paths as outside them"):
            expect(self.edited_report).to(contain("delete it with its specs. No class uses it or is used by it, nothing calls into it, and none of the `code_reach` ways its `.context/config.json` names reaches it. *(outside the paths this validate was given)*"))

        with it("should not write the workspace graph"):
            expect((self.edited / ".context" / "graph.json").exists()).to(equal(False))

    # The person (2026-12-14): a validate runs on the files it names, or on the session's areas when it names none.
    with context("naming no file, in a session whose primary area of change holds one of its two packages"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.copy = OrdersAndReturns()
            session = self.copy.session
            session.add_to_area("primary_area_of_change", "clean_engineering", ["orders"])
            self.of_areas = self.copy.files_over_limit()
            self.of_areas_on_graph = self.copy.files_over_limit(graph=True)
            self.of_whole = self.copy.files_over_limit(whole=True)
            self.of_named = self.copy.files_over_limit(paths=["src/returns/refund.ts"])
            self.partly_held = self.copy.report("clean-engineering-code", "stories-story-map")
            self.log = (Path(session.work_folder) / "session.log").read_text(encoding="utf-8")
            # The story map sits beside a class model, and only the model's class is in an area.
            self.copy.write(".context/story-map.md", _STORY_MAP)
            self.copy.write(".context/orders-model.md", _INVOICE_MODEL)
            session.graph.refresh([".context/story-map.md", ".context/orders-model.md"])
            session.set_area("primary_area_of_change", "clean_engineering", ["invoice"])
            self.unread_report = self.copy.report("stories-story-map")
            # The package an area holds is deleted.
            session.set_area("primary_area_of_change", "clean_engineering", ["returns"])
            shutil.rmtree(self.copy.root / "src" / "returns")
            before_refusal = self.copy.saved_reports
            self.refused = _refusal_of(self.copy.report), _refusal_of(lambda: self.copy.report(graph=True))
            self.saved_by_refused = [name for name in self.copy.saved_reports if name not in before_refusal]

        with after.all:
            self.copy.close()
            self.made_all.remove()

        with it("should report only the violations in the area's files"):
            expect(self.of_areas).to(equal(["src/orders/order.ts"]))

        with it("should report only those when it names the session's graph too"):
            expect(self.of_areas_on_graph).to(equal(["src/orders/order.ts"]))

        with it("should report every package's violations when it asks for the whole"):
            expect(self.of_whole).to(equal(["src/orders/order.ts", "src/returns/refund.ts"]))

        with it("should report a file it names, though no area holds it"):
            expect(self.of_named).to(equal(["src/returns/refund.ts"]))

        # The lead (2026-12-15): a validate that checked no file never answers as if the files had passed.
        with it("should refuse to check once no file of the areas is there, naming the fidelity and what to name instead"):
            expect(self.refused[0]).to(contain("the session's areas hold no file of clean-engineering-code"))
            expect(self.refused[0]).to(contain("whole: true"))

        with it("should refuse it when it names the session's graph too"):
            expect(self.refused[1]).to(equal(self.refused[0]))

        with it("should save no report of the validate it refused"):
            expect(self.saved_by_refused).to(equal([]))

        with it("should name the area's files the graph read nothing of the fidelity from, and not say the rules passed"):
            expect(self.unread_report).to(contain("**No graph rule ran on:** `.context/orders-model.md`"))
            expect(self.unread_report).not_to(contain("All scanned graph rules passed"))

        with it("should name a fidelity the areas hold no file of beside one they do"):
            expect(self.partly_held).to(contain("**Not checked:** `stories-story-map`"))
            expect(self.partly_held).to(contain("[src/orders/order.ts]("))

        with it("should log no validate of the fidelity it did not check, which would read as a pass"):
            expect([line for line in self.log.splitlines() if "Stories" in line and " validate " in line]).to(equal([]))

    # Exploratory testing, r3-rivet-02 and r3-widget-08: a file the graph read no node from validated as "All scanned
    # graph rules passed", the same words a file with 26 checked nodes gets.
    with context("with an edited file the graph reads no node from"):
        with before.all:
            self.unread_project = ThrowawayProject()
            self.unread = Path(SPEC_FOLDERS.made(prefix="validate-"))
            _write(self.unread, "specs/bookshop-sketch.md", _BDD_SKETCH)
            _write(self.unread, "src/orders/order.ts", OVER_LIMIT.format(name="Order"))
            action = Validate(session=working_in(self.unread_project, self.unread, self.unread))
            self.unread_report = action.validate(guidance=["clean-engineering-code"], paths=["specs/bookshop-sketch.md"])
            action = Validate(session=working_in(self.unread_project, self.unread, self.unread))
            self.partly_read_report = action.validate(guidance=["clean-engineering-code"], paths=["specs/bookshop-sketch.md", "src/orders/order.ts"])

        with after.all:
            self.unread_project.close()
            shutil.rmtree(self.unread, ignore_errors=True)

        with it("should name the file and say no graph rule ran on it"):
            expect(self.unread_report).to(contain("**No graph rule ran on:** `specs/bookshop-sketch.md`"))

        with it("should not say the graph rules passed"):
            expect(self.unread_report).not_to(contain("All scanned graph rules passed"))

        with context("that is named beside a file the graph reads"):
            with it("should still name the file no graph rule ran on"):
                expect(self.partly_read_report).to(contain("**No graph rule ran on:** `specs/bookshop-sketch.md`"))

            with it("should report the violations of the file it read"):
                expect(self.partly_read_report).to(contain("[src/orders/order.ts]("))

    # Each story map folder below builds its own graph, so the contexts that only validate the plain story map again
    # share this one: a validate of files the graph already holds as they are builds nothing. A context that writes a file
    # into it takes the file away after, and one that reads its validate lines reads the lines its own call wrote.
    with context("with an edited story map markdown file"):
        with before.all:
            self.map = _StoryMapFolder()
            self.map_report = self.map.validate()

        with after.all:
            self.map.close()

        with it("should report the story map's rule violations at the story map's path"):
            expect(self.map_report).to(contain("[board/.context/story-map.md]("))

        with it("should report the verb-noun-format violation on the story that breaks it"):
            expect(self.map_report).to(contain("Boarding Stuff"))

        # The session board lists the agent's judgment beside the graph's hits only when it is written in this shape.
        with it("should tell the agent to write its judgment under the judged file, one heading per failed rule"):
            expect(self.map_report).to(contain("## Judgment — `.context/story-map.md`\n\n   ### `rule-slug` — Fail\n   - story-map.md:86"))

        # The board opens a finding's file in this project, so a path anywhere else cannot be opened.
        with it("should tell the agent to name the judged file by its path from the project's root"):
            expect(self.map_report).to(contain("as a path from the project's root"))

        # The board opens each finding at one line, so a range or a second place would be lost.
        with it("should tell the agent to give each finding one file and one line"):
            expect(self.map_report).to(contain("a finding at two places is two bullets"))

        # A pattern can reach validate from the folder's patterns file with no overlay on the session, and the agent must
        # be told which: a report that says the session overlays it when it does not misleads the person reading it.
        with context("whose folder records a pattern its session does not overlay"):
            with before.all:
                import cdd_guidance.patterns  # noqa: F401 - registers the patterns a folder can record

                self.recorded_patterns = self.map.folder / "board/.context/patterns.md"
                _write(self.map.folder, "board/.context/patterns.md", "# Patterns\n\n- lern_domain_driven\n")
                self.recorded_report = self.map.validate()

            with after.all:
                self.recorded_patterns.unlink()

            with it("should say the content was generated with that pattern, as its patterns file records"):
                expect(self.recorded_report).to(contain("This content was generated with the lern_domain_driven pattern, as `.context/patterns.md` records"))

            with it("should not say the session overlays it"):
                expect(self.recorded_report).not_to(contain("This session overlays the lern_domain_driven pattern"))

        # The session board reads a fidelity's latest validate line, so a second, clean line would hide the violations.
        with context("that has been validated"):
            with before.all:
                earlier_lines = len(self.map.validate_lines())
                self.map.validate()
                self.validate_lines = self.map.validate_lines()[earlier_lines:]

            with it("should write one validate line"):
                expect(len(self.validate_lines)).to(equal(1))

            with it("should name its violations on that line"):
                expect(self.validate_lines[-1]).to(contain(" graph-rule "))

        # A candidate is a place for the judge to read, so it does not mark the fidelity's validate as failed.
        with context("that has been validated with only a candidate of a rule that requires a judge"):
            with before.all:
                self.listed = _StoryMapFolder(story_map=_MAP_WITH_A_CANDIDATE)
                self.listed_report = self.listed.validate()
                self.listed_lines = self.listed.validate_lines()

            with after.all:
                self.listed.close()

            with it("should list the candidate in its report"):
                expect(self.listed_report).to(contain("**CANDIDATE** **[graph rule]**"))

            with it("should name no violation on its validate line"):
                expect(self.listed_lines[-1]).not_to(contain(" graph-rule "))

        # Windows can mark a folder read-only, and the whole graph an earlier report was checked against is dropped
        # when the next report is saved; reported 2026-11-18: validate failed with "PermissionError: [WinError 5]
        # Access is denied" on an earlier checked graph.
        with context("whose earlier checked graph is marked read-only"):
            with before.all:
                self.map.validate()
                checked_graphs = next(self.map.session.rglob("checked-graphs"))
                earlier = checked_graphs / "stories-story-map-20000101T000000"
                earlier.mkdir()
                (earlier / "graph.json").write_text("{}", encoding="utf-8")
                for path in (earlier / "graph.json", earlier):
                    os.chmod(path, stat.S_IREAD)
                self.earlier = earlier
                try:
                    self.map.validate()
                    self.refused = ""
                except PermissionError as refused:
                    self.refused = str(refused)

            with after.all:
                for path in (self.earlier, self.earlier / "graph.json"):
                    if path.exists():
                        os.chmod(path, stat.S_IWRITE | stat.S_IREAD)

            with it("should save the report"):
                expect(self.refused).to(equal(""))

            with it("should drop that earlier graph"):
                expect(self.earlier.exists()).to(equal(False))

        # The line names the fidelity worked at, which the log reads from that fidelity's own session output.
        with context("that has been validated at a fidelity after the first"):
            with before.all:
                self.map.validate("stories-scenarios")
                self.later_lines = self.map.validate_lines()

            with it("should name that fidelity on its validate line"):
                expect(self.later_lines[-1]).to(contain(" validate Stories scenarios"))

        # A board command names its ticket's session, which need not be the session open in the chat that runs it.
        with context("in a session the command names that is not the open one"):
            with before.all:
                self.named = _StoryMapFolder()
                folder = self.named.folder
                self.other = folder / ".sessions" / "pet-visits"
                self.other.mkdir(parents=True)
                (self.other / "session.json").write_text(f'{{"workpath": "{(folder / "board").as_posix()}"}}', encoding="utf-8")
                guidance = f"stories-story-map session={(self.other / 'session.json').as_posix()}"
                action = Validate().for_call(ToolCall({"guidance": guidance}, folder))
                self.named_report = action.validate(guidance=guidance, paths=[(folder / "board/.context/story-map.md").as_posix()])

            with after.all:
                self.named.close()

            with it("should check the named session's files"):
                expect(self.named_report).to(contain("Epic `Move Work On Board`"))

            with it("should save the report in the named session"):
                expect([path.suffix for path in (self.other / "validation-reports").iterdir()]).to(contain(".md"))

        # The session board validates with no paths, and a report saved without its graph lists no violations to fix.
        with context("that the story map fidelity declares as its output"):
            # The contexts here that check the markdown in its default format share one declared story map; those with
            # its drawio beside it each have their own, since a call naming a format leaves it as the fidelity's last used.
            with before.all:
                self.declared = _StoryMapFolder(declared=True)

            with after.all:
                self.declared.close()

            # graph: true names the session's graph, "created for the session and loaded when it is missing": with
            # nothing saved yet, the call builds it from what the fidelity has written instead of checking nothing.
            with context("that is validated with the session's graph before one is saved"):
                with before.all:
                    self.unsaved_report = self.declared.action.validate(guidance=["stories-story-map"], graph=True)

                with it("should check the graph built from the files the fidelity has written"):
                    expect(self.unsaved_report).not_to(contain("No saved graph found"))
                    expect(self.unsaved_report).to(contain("Boarding Stuff"))

            with context("that is validated with no paths named"):
                with before.all:
                    self.declared_report = self.declared.action.validate(guidance=["stories-story-map"])

                with it("should report the violations in the declared output"):
                    expect(self.declared_report).to(contain("Boarding Stuff"))

                with it("should save the graph it checked beside the report"):
                    expect([path.suffix for path in (self.declared.session / "validation-reports").iterdir()]).to(contain(".json"))

            # The drawio mirrors the markdown, so judging both reports every finding twice. A call naming a format leaves
            # it as the fidelity's last used, so each call below checks a story map of its own.
            with context("with its drawio beside it"):
                with context("that is validated on both its files"):
                    with before.all:
                        self.both = _StoryMapFolder(declared=True, drawio=True)
                        self.both_report = self.both.validate(paths=["board/.context/story-map.md", "board/.context/story-map.drawio"])

                    with after.all:
                        self.both.close()

                    with it("should judge only the markdown the fidelity writes by default"):
                        expect(self.both_report).to(contain("Judge only the checked format's files (markdown: "))

                # A call that names only files of the format the fidelity does not check, with the session's graph,
                # still checks the session's graph; reported 2026-11-18: a domain model validated on its markdown, with
                # drawio checked, answered "No saved graph found" and ran no graph rule.
                with context("that is validated on only its drawio with the session's graph"):
                    with before.all:
                        self.drawio_only = _StoryMapFolder(declared=True, drawio=True)
                        self.drawio_only_report = self.drawio_only.action.validate(
                            guidance=["stories-story-map"], paths=["board/.context/story-map.drawio"], graph=True)

                    with after.all:
                        self.drawio_only.close()

                    with it("should check the graph built from the files the fidelity has written"):
                        expect(self.drawio_only_report).not_to(contain("No saved graph found"))
                        expect(self.drawio_only_report).to(contain("Boarding Stuff"))

                with context("that is validated on a markdown file the call names"):
                    with before.all:
                        self.elsewhere = _StoryMapFolder(declared=True, drawio=True)
                        _write(self.elsewhere.folder, "elsewhere/story-map.md", "# (E) Board Elsewhere\n")
                        self.elsewhere_report = self.elsewhere.validate(paths=["elsewhere/story-map.md"])

                    with after.all:
                        self.elsewhere.close()

                    with it("should judge the markdown file the call names, not the fidelity's declared one"):
                        expect(self.elsewhere_report).to(contain("Judge only the checked format's files (markdown: elsewhere/story-map.md)"))

                with context("that is validated in the format the guidance names"):
                    with before.all:
                        self.named_format = _StoryMapFolder(declared=True, drawio=True)
                        self.named_format_report = self.named_format.action.validate(guidance="stories-story-map format=drawio")

                    with after.all:
                        self.named_format.close()

                    with it("should judge only the format the guidance names"):
                        expect(self.named_format_report).to(contain("Judge only the checked format's files (drawio: "))

                    # The graph reads the story map from its markdown only, so a finding there is no second copy of one
                    # in the drawio; reported 2026-11-18: a domain model checked in drawio dropped all 93 of its graph's
                    # findings, which sat in domain-model.md.
                    with it("should keep the findings the graph found in the format it reads"):
                        expect(self.named_format_report).to(contain("Boarding Stuff"))

                with context("that the latest generate wrote"):
                    with before.all:
                        from harness.guidance_actions import GuidanceAction

                        self.generated = _StoryMapFolder(declared=True, drawio=True)
                        action = GuidanceAction(session=self.generated.action.session)
                        action._work_on("stories-story-map format=drawio")
                        action.run(lambda item: None, action="generate")
                        self.generated_report = self.generated.action.validate(guidance=["stories-story-map"])

                    with after.all:
                        self.generated.close()

                    with it("should judge only the drawio"):
                        expect(self.generated_report).to(contain("Judge only the checked format's files (drawio: "))

                # Each call has an action of its own, so a call checking the drawio must not change which files a call
                # checking the markdown, in the same session, leaves out of its report.
                with context("while another call checks the drawio"):
                    with before.all:
                        self.racing = _StoryMapFolder(declared=True, drawio=True)
                        validate = self.racing.action
                        resolve = ReportFiles.graph_file
                        markdown_call_waiting = threading.Event()
                        drawio_call_done = threading.Event()

                        def resolve_after_the_drawio_call(reports):
                            if threading.current_thread() is markdown_call:
                                markdown_call_waiting.set()
                                drawio_call_done.wait(60)
                            return resolve(reports)

                        def check_the_markdown():
                            self.racing_report = validate.validate(guidance=["stories-story-map"], paths=["board/.context/story-map.md"])

                        ReportFiles.graph_file = resolve_after_the_drawio_call
                        try:
                            markdown_call = threading.Thread(target=check_the_markdown)
                            markdown_call.start()
                            markdown_call_waiting.wait(60)
                            validate._made_for(validate.session).validate(guidance="stories-story-map format=drawio")
                            drawio_call_done.set()
                            markdown_call.join()
                        finally:
                            ReportFiles.graph_file = resolve

                    with after.all:
                        self.racing.close()

                    with it("should report the violations in the markdown it checks"):
                        expect(self.racing_report).to(contain("Boarding Stuff"))

            # A story's scenarios sit in files beside the story map, and a story read without them has none.
            with context("with the scenario file of its story beside it"):
                with before.all:
                    self.scenario_file = self.declared.folder / "board/.context/display-board/open-board/open_board_story.test.py"
                    _write(self.declared.folder, "board/.context/display-board/open-board/open_board_story.test.py", _OPEN_BOARD_SCENARIOS)
                    self.with_scenarios_report = self.declared.action.validate(guidance=["stories-story-map"])

                with after.all:
                    self.scenario_file.unlink()

                with it("should read the story's scenarios from the file beside the declared output"):
                    expect(self.with_scenarios_report).not_to(contain("'Open Board': 0 scenarios"))

        # An agent works from the project's checkout, so every path it sees starts there, not at the session's root.
        with context("in a session whose root is a folder of the project"):
            with before.all:
                self.rooted = _StoryMapFolder(root="board")
                self.rooted_report = self.rooted.validate()
                self.rooted_absolute_report = self.rooted.validate(paths=[str(self.rooted.folder / "board/.context/story-map.md")])

            with after.all:
                self.rooted.close()

            with it("should read a path named from the project's root"):
                expect(self.rooted_report).to(contain("Boarding Stuff"))

            with it("should report the violation at its path from the session's root"):
                expect(self.rooted_report).to(contain("[.context/story-map.md]("))

            with it("should read an absolute path"):
                expect(self.rooted_absolute_report).to(contain("Boarding Stuff"))

            # The graph reads only under the session's root, so a file of the project outside it would be checked as
            # nothing.
            with context("that is named a file of the project outside the session's root"):
                with before.all:
                    (self.rooted.folder / "outside.md").write_text("# Outside\n", encoding="utf-8")

                with it("should refuse it, naming the session's root"):
                    expect(lambda: self.rooted.validate(paths=["outside.md"])).to(
                        raise_error(NamedPathNotFoundError, contain(f"under the session's root {(self.rooted.folder / 'board').resolve()} at outside.md"))
                    )

        # A graph built from nothing reports no violations, which reads as a clean validate.
        with context("that is named by a path that is not there"):
            with before.all:
                self.missing = _StoryMapFolder()

            with after.all:
                self.missing.close()

            with it("should refuse, naming the path and the root it was read from"):
                expect(lambda: self.missing.validate(paths=["board/.context/missing.md"])).to(
                    raise_error(NamedPathNotFoundError, contain(f"board/.context/missing.md, read from {self.missing.folder}"))
                )

            with it("should save no report"):
                try:
                    self.missing.validate(paths=["board/.context/missing.md"])
                except NamedPathNotFoundError:
                    pass
                expect((self.missing.session / "validation-reports").exists()).to(equal(False))

        # An empty name would be read as the project's root, so the call would check the whole project unasked.
        with context("that is named by an empty path"):
            with before.all:
                self.empty = _StoryMapFolder()

            with after.all:
                self.empty.close()

            with it("should refuse it, saying the path is empty"):
                expect(lambda: self.empty.validate(paths=[""])).to(raise_error(EmptyPathNamedError, contain("an empty path names no file or folder")))

            with it("should refuse a path of only spaces the same way"):
                expect(lambda: self.empty.validate(paths=["board/.context/story-map.md", "  "])).to(raise_error(EmptyPathNamedError, contain("an empty path names no file or folder")))

            with it("should save no report"):
                try:
                    self.empty.validate(paths=[""])
                except EmptyPathNamedError:
                    pass
                expect((self.empty.session / "validation-reports").exists()).to(equal(False))

    # Exploratory testing, widget-10: the code fidelity declares its output as a folder named by a part, {module}/, which
    # names no one folder, so a validate naming no paths found nothing written and answered "No graph checked".
    with context("with code written under the practice's root and no paths named"):
        with before.all:
            self.written_project = ThrowawayProject()
            self.written = Path(SPEC_FOLDERS.made(prefix="validate-"))
            _write(self.written, "src/orders/order.ts", OVER_LIMIT.format(name="Order"))
            session = working_in(self.written_project, self.written, self.written)
            self.session_graph_report = Validate(session=session).validate(guidance=["clean-engineering-code"], graph=True)
            self.no_argument_report = Validate(session=session).validate(guidance=["clean-engineering-code"])
            self.one_rule_report = Validate(session=session).validate(guidance=["clean-engineering-code"], rule="limit-comments")

        with after.all:
            self.written_project.close()
            shutil.rmtree(self.written, ignore_errors=True)

        with it("should check the session's graph, built from what the fidelity has written, when graph is true"):
            expect(self.session_graph_report).to(contain("limit-operation-parameters"))

        with it("should check the folders holding the fidelity's written output when no graph is named either"):
            expect(self.no_argument_report).to(contain("limit-operation-parameters"))

        with it("should hand the judge the one rule the call names"):
            expect(self.one_rule_report).to(contain("Evaluate the current context against this rule (limit-comments)"))

        with it("should leave the other rules out when the call names one"):
            expect(self.one_rule_report).not_to(contain("Evaluate the current context against this rule (hide-inner-details)"))

    # The sample's graph takes seconds to build, so one working copy is validated in before.all, once for each call the
    # examples read, and each example reads the report, and the report files, its own call left.
    with context("with edited files of a working copy that every graph practice reads"):
        with before.all:
            self.sample_project = ThrowawayProject()
            sample = SampleWorkingCopy(self.sample_project)
            self.sample_session = sample.session
            reports = self.sample_session / "validation-reports"
            reports.mkdir(parents=True)
            self.earlier = reports / "ddd-tactics-20200101T000000.json"
            self.earlier.write_text("[]", encoding="utf-8")

            def validated(guidance: list[str], paths: list[str]) -> tuple[str, list[Path]]:
                """The report of one validate of the working copy, and the report files that validate saved."""
                before_call = set(reports.iterdir())
                report = sample.action.validate(guidance=guidance, paths=paths)
                return report, sorted(set(reports.iterdir()) - before_call)

            self.sample_validated = validated
            # The calls naming the same files follow one another: a refresh of files the graph holds as they are reads
            # nothing, and a refresh of each other file reads the sample's code again.
            self.entity_root_report, saved = validated(["ddd-tactics"], [ENTITY_ROOT_FILE])
            self.entity_root_saved = next(path for path in saved if path.suffix == ".md")
            self.code_report, _ = validated(["clean-engineering-code"], [ENTITY_ROOT_FILE])
            _, self.two_guidance_saved = validated(["ddd-tactics", "stories-scenarios"], [ENTITY_ROOT_FILE])
            self.story_report, _ = validated(["stories-scenarios"], [STORY_FILE])
            self.spec_report, _ = validated(["bdd-development"], [SPEC_FILE])
            self.spec_and_story_report, _ = validated(["bdd-development"], [SPEC_FILE, STORY_FILE])

        with after.all:
            self.sample_project.close()

        with it("should report the private-method-naming violation on the edited entity root"):
            expect(self.entity_root_report).to(contain("private-method-naming"))
            expect(self.entity_root_report).to(contain(f"[{ENTITY_ROOT_FILE}]("))

        # Handle Request opens with a generic verb, which the judged rule lists for a reading.
        with it("should list the story-name-captures-system-mechanic candidate on the edited story"):
            expect(self.story_report).to(contain("story-name-captures-system-mechanic"))
            expect(self.story_report).to(contain(f"**CANDIDATE** **[graph rule]** - [{STORY_FILE}]("))

        with it("should report the observable-behavior violation on the edited spec"):
            expect(self.spec_report).to(contain("observable-behavior"))
            expect(self.spec_report).to(contain(f"[{SPEC_FILE}]("))

        with it("should report only the violations of the guidance's own practice"):
            expect(self.spec_and_story_report).not_to(contain("verb-noun-format"))

        # Calls running at once would each read the graph the last one wrote.
        with it("should write no graph that every call in the session shares"):
            expect((self.sample_session / "edited-graph.json").exists()).to(equal(False))

        # The judge reads the classes and operations of the whole graph built, which the report's saved graph leaves out.
        with it("should name the whole graph it built for the judge in the report"):
            built = self.sample_session / ".context" / "checked-graphs" / self.entity_root_saved.stem / "graph.json"
            expect(self.entity_root_report).to(contain(str(built)))

        # At the code and model fidelities the rules are about the object model the code holds, which validate builds as a graph.
        with it("should tell the judge to judge the graph it built at a code fidelity"):
            expect(self.code_report).to(contain("Judge the graph validate built from the checked format's files"))

        with it("should name what the judge reads in the graph"):
            expect(self.code_report).to(contain("its classes, operations, parameters, properties, relationships, and dependencies"))

        with it("should save the report in the session's reports folder, named after the fidelity and date"):
            expect(self.entity_root_saved.name).to(start_with("ddd-tactics-"))
            expect(self.entity_root_saved.read_text(encoding="utf-8")).to(contain("private-method-naming"))

        with it("should save a report for each listed guidance"):
            saved = [path for path in self.two_guidance_saved if path.name.startswith("stories-scenarios-") and path.suffix == ".md"]
            expect(len(saved)).to(equal(1))

        with it("should save the graph it checked beside the report, under the same name"):
            expect(self.entity_root_saved.with_suffix(".json").is_file()).to(equal(True))

        with it("should keep the rule hits on the nodes of the saved graph"):
            slugs = [violation.rule for violation in SavedGraph.from_file(self.entity_root_saved.with_suffix(".json")).violations(["ddd"])]
            expect(slugs).to(contain("private-method-naming"))

        # A report's saved graph of a whole repository ran to a hundred megabytes, of which the board reads only the hits.
        with it("should keep in the graph beside the report only the violations and the nodes they were found on"):
            saved = SavedGraph.from_file(self.entity_root_saved.with_suffix(".json"))
            hit = {violation.node_id for violation in saved.violations()}
            expect({node.node_id for practice in saved.practices.values() for node in practice.nodes}).to(equal(hit))
            expect([edge for practice in saved.practices.values() for edge in practice.edges]).to(equal([]))

        # Every saved report copied the full text of every rule; the practice's document already keeps it.
        with it("should point at where each rule's text is kept instead of copying it into the saved report"):
            saved = self.entity_root_saved.read_text(encoding="utf-8")
            expect(saved).to(contain("### `private-method-naming`\n\nRule text: [ddd/ddd.md:"))
            expect(saved).not_to(contain("Public `+name`; private `- _name`."))

        with it("should leave how to judge out of the saved report"):
            expect(self.entity_root_saved.read_text(encoding="utf-8")).not_to(contain("Take the persona of a **critical judge**"))

        with it("should record each graph hit it found in the session's violation history"):
            history = [json.loads(line) for line in (self.sample_session / "violation-history.jsonl").read_text(encoding="utf-8").splitlines()]
            found = [(event["rule"], event["file"]) for event in history if event["event"] == "found" and event["run"] == self.entity_root_saved.name]
            expect(found).to(contain(("private-method-naming", ENTITY_ROOT_FILE)))

        with it("should leave an earlier report's saved graph as it was"):
            expect(self.earlier.read_text(encoding="utf-8")).to(equal("[]"))

        with it("should say where the report is saved"):
            expect(self.entity_root_report).to(contain(str(self.entity_root_saved)))

        # A rule over a whole practice compares the files a validate names with every file the session's graph holds, so
        # two validates of one file found other hits as other chats loaded other files; the report names those files.
        with context("after another validate refreshed other files into the session's graph"):
            with before.all:
                self.sample_validated(["bdd-development"], [SPEC_FILE])
                self.held_report, _ = self.sample_validated(["ddd-tactics"], [ENTITY_ROOT_FILE])

            with it("should name the folders of the files the graph held beside those it checked"):
                expect(self.held_report).to(contain("The session's graph also held"))
                expect(self.held_report).to(contain(f"- `{'/'.join(Path(SPEC_FILE).parent.parts[:2])}`"))

        # Every validate saved a report and nothing removed one, so a session's folder grew past two gigabytes.
        with context("that has validated one fidelity more than twice"):
            with before.all:
                self.sample_validated(["ddd-tactics"], [ENTITY_ROOT_FILE])

            with it("should keep only that fidelity's latest report and the one before it"):
                expect(len(list((self.sample_session / "validation-reports").glob("ddd-tactics-*.md")))).to(equal(2))

        # A report's name is dated to the second, so a second call in that second would write over the first's report.
        with context("that is validated twice in the same second"):
            with before.all:
                clock = validation_report_module.datetime
                validation_report_module.datetime = _ClockAtOneSecond
                try:
                    _, first = self.sample_validated(["ddd-tactics"], [ENTITY_ROOT_FILE])
                    _, second = self.sample_validated(["ddd-tactics"], [ENTITY_ROOT_FILE])
                finally:
                    validation_report_module.datetime = clock
                self.same_second_reports = sorted(path for path in first + second if path.suffix == ".md")

            with it("should save a report for each call"):
                expect(len(self.same_second_reports)).to(equal(2))

            with it("should save each call's graph beside its own report"):
                expect([report.with_suffix(".json").is_file() for report in self.same_second_reports]).to(equal([True, True]))

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()


with description("two validate calls running at once on one cdd server") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()
        # Actions log to the open session, so the calls work on a project of their own rather than this repository's.
        project = ThrowawayProject().root
        served = Validate()
        self.wrong = []

        def validate_repeatedly(slug, own_rule, other_rule):
            for _ in range(4):
                report = served.for_call(ToolCall({"guidance": slug}, project)).validate(slug)
                if own_rule not in report or other_rule in report:
                    self.wrong.append(slug)

        calls = [
            threading.Thread(target=validate_repeatedly, args=("stories-story-map", "verb-noun-format", "hide-inner-details")),
            threading.Thread(target=validate_repeatedly, args=("clean-engineering-model", "hide-inner-details", "verb-noun-format")),
        ]
        for call in calls:
            call.start()
        for call in calls:
            call.join()

    with after.all:
        OPEN_PROJECTS.close_all()
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()

    with it("should check each call against the rules of its own guidance"):
        expect(self.wrong).to(equal([]))
