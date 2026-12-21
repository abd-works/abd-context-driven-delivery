from __future__ import annotations

from expects import equal, expect
from space.kanban.session_board_examples import (
    BILLING_REPORT,
    CHECKOUT_FLOW,
    STORY_MAP,
    STORY_MAP_FILE,
    STORY_MAP_GRAPH,
    STORY_MAP_REPORT,
    STORY_MAP_TEXT,
    ReportSeed,
    seed_checkout_flow_held_on_violations,
)

from space.kanban.board_project_examples import open_board_project
from space.kanban.story_test import progress_in
from story_test import and_, background, but_, given, pending, scenario, story, then, when


REPORTS = f".sessions/{CHECKOUT_FLOW.name}/validation-reports"


REPORT_WITHOUT_GRAPH = ReportSeed(STORY_MAP_REPORT, text="### verb-noun-format: 1 violation(s)\n")


# A graph saved before the saved graph's shape had a version, as every report saved before shape 2 holds it.
REPORT_WITH_OUTDATED_GRAPH = ReportSeed(STORY_MAP_REPORT, graph={key: value for key, value in STORY_MAP_GRAPH.items() if key != "version"})


# What a validate cut off before it saved its result leaves: the report it claimed, empty, newer than the one before it.
CUT_OFF_REPORT = ReportSeed("stories-story-map-20261101T110000", text="")


def seed_checkout_flow_with_outdated_report(project) -> None:
    """checkout-flow held on violations, its latest story map report saved with a graph from before shape 2."""
    project.seed_file(STORY_MAP_FILE, STORY_MAP_TEXT)
    project.seed_session(CHECKOUT_FLOW)
    project.seed_report(CHECKOUT_FLOW, REPORT_WITH_OUTDATED_GRAPH)


# Opening a violation's file at its line is the Files app's: read-violations-in-the-violations-window.story.ui.spec.ts
# 'Then the Files app opens .context/story-map.md at line 6' runs it.
OPENED_BY_THE_PAGE = "The Files app opens the file; the browser story test runs it."

# Epic: Move Work Forward On Session Board
# Sub-epic: Validate Fidelity Outputs
# Map: ../../../.context/story-map.md#s-person----open-validation-report
# Model: ../../../.context/kanban-model.md
# Realizations: ../../../.context/session-board-scenario-realization.md

# Story: Open Validation Report
# Actor: Person
with story("Open Validation Report"):
    with scenario("Open a fidelity's latest report"):
        # Evidence: observed: kanban_tools_spec 'with validation reports saved for a fidelity' — 'should show that fidelity's latest report', 'should list each rule the report names with its violations', 'should give a violation the line it failed on', 'should show the source lines around a violation'; side-panel-client.spec 'Open Validation Report'; story-actions.spec 'should show the rules with the failing line marked'.
        with given("checkout-flow's story map has the validation report stories-story-map-20261101T100000.md with its saved graph"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
        with and_("the graph names verb-noun-format on .context/story-map.md line 6"):
            # The graph saved with the report above, STORY_MAP_GRAPH, holds that one hit.
            pass
        with when("the Person opens checkout-flow's story_map report"):
            # Person -> Ticket.report('stories-story-map')
            # Ticket -> Ticket.reports <- .sessions/checkout-flow/validation-reports/stories-story-map-20261101T100000.md
            # Ticket <- path, text, rules from the saved graph, has_saved_graph: true
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())
        with then("the report panel shows .sessions/checkout-flow/validation-reports/stories-story-map-20261101T100000.md"):
            expect(self.report["path"]).to(equal(f"{REPORTS}/{STORY_MAP_REPORT}.md"))
        with and_("it lists verb-noun-format with one violation at .context/story-map.md line 6 and the source lines around it"):
            listed = [(rule["rule"]["slug"], [(listed["violation"]["location"], listed["violation"]["line"], {"number": 6, "text": "- Handle Payment"} in listed["violation"]["source"]) for listed in rule["violations"]]) for rule in self.report["rules"]]
            expect(listed).to(equal([("verb-noun-format", [(STORY_MAP_FILE, 6, True)])]))
    with scenario("Show every fidelity's violations at once"):
        # Evidence: observed: side-panel-client.spec 'should show every fidelity's violations with no fidelity named'; kanban_tools_spec 'with violations left on two fidelities', 'should list a rule two fidelities share once'.
        with given("checkout-flow has violations"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
        with when("the Person opens checkout-flow's violations from its card"):
            # Person -> Ticket.violations()
            # Ticket -> Ticket.report(each fidelity with violations)
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).violations())
        with then("the report panel shows .sessions/checkout-flow/validation-reports with every rule broken, each naming its fidelity"):
            expect((self.report["path"], [(rule["fidelity"]["slug"], rule["rule"]["slug"]) for rule in self.report["rules"]])).to(equal((REPORTS, [(STORY_MAP, "verb-noun-format")])))
    with scenario("Say a report has no saved graph"):
        # Evidence: observed: kanban_tools_spec 'with a validation report saved without its graph' — 'should say a report has no saved graph', 'should still return the report's text'.
        with given("the ticket's latest story_map report has no graph saved beside it"):
            open_board_project(self)
            self.project.seed_session(CHECKOUT_FLOW)
            self.project.seed_report(CHECKOUT_FLOW, REPORT_WITHOUT_GRAPH)
        with when("the Person opens the story_map report"):
            # Person -> Ticket.report('stories-story-map') <- rules: [], has_saved_graph: false
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())
        with then("the report panel shows the report's text"):
            expect(self.report["text"]).to(equal(REPORT_WITHOUT_GRAPH.text))
        with and_("it says the report has no saved graph in place of saying it has no violations"):
            expect((self.report["has_saved_graph"], self.report["rules"])).to(equal((False, [])))
    with scenario("Say a report's saved graph is out of date"):
        # Evidence: observed: board.show and the chat bar failed with SavedGraphOutdated on a report saved before the graph's shape 2 (chat-ui-defects backlog item).
        with given("checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes"):
            open_board_project(self)
            seed_checkout_flow_with_outdated_report(self.project)
        with when("the Person opens the story_map report"):
            # Person -> Ticket.report('stories-story-map') <- rules: [], is_out_of_date: true
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())
        with then("the report panel shows the report's text"):
            expect(self.report["text"]).to(equal(REPORT_WITH_OUTDATED_GRAPH.text))
        with and_("it says the report's saved graph is out of date in place of its graph's rules"):
            expect((self.report["is_out_of_date"], self.report["rules"])).to(equal((True, [])))
    with scenario("Say a validate did not finish"):
        # Evidence: observed: pml-web's board showed 0 violations for domain-objects-stop-calling-repositories after two validates ended with LaneRestarted while the dev lane was repinned, each leaving the empty report it had claimed.
        with given("checkout-flow's latest story_map report was left by a validate cut off before it saved its result"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
            self.project.seed_report(CHECKOUT_FLOW, CUT_OFF_REPORT)
        with when("the Person opens the story_map report"):
            # Person -> FidelityProgress.report() <- rules: [], is_finished: false
            self.progress = self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP)
            self.report = self.data_of(self.progress.report())
        with then("the report panel says the validate did not finish, in place of counting violations"):
            expect((self.report["is_finished"], self.report["rules"])).to(equal((False, [])))
        with and_("it offers to validate the story_map again"):
            # Ticket -> FidelityProgress.next_action <- validate
            expect(self.progress.next_action).to(equal("validate"))
    with scenario("Read the board with an out-of-date report"):
        # Evidence: observed: board.show raised SavedGraphOutdated for every ticket whose latest report predates shape 2.
        with given("checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes"):
            open_board_project(self)
            seed_checkout_flow_with_outdated_report(self.project)
        with when("the session board reads checkout-flow"):
            # Ticket -> FidelityProgress.violation_count <- the judged findings only
            self.read = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name))
        with then("the story_map bar links that report"):
            expect(progress_in(self.read, STORY_MAP)["report_file"]).to(equal(f"{REPORTS}/{STORY_MAP_REPORT}.md"))
    with scenario("Open a violation's file at its line"):
        pending(OPENED_BY_THE_PAGE)
        # Evidence: observed: story-actions.spec 'should open a violation's file at its line in the Files app'; side-panel-client.spec 'with a violation in a file its fidelity does not declare'.
        with given("checkout-flow's story_map report is open"):
            pass
        with when("the Person opens the verb-noun-format violation"):
            # Person -> Ticket.read_file('.context/story-map.md')
            pass
        with then("the Files app opens .context/story-map.md at line 6"):
            pass
    with scenario("Say there is no report"):
        # Evidence: observed: kanban_tools_spec 'should show no report for a fidelity that has none'.
        with given("billing-report has no validation report"):
            open_board_project(self)
            self.project.seed_session(BILLING_REPORT)
        with when("the session board reads billing-report"):
            # Ticket -> Ticket.reports <- none
            self.read = self.data_of(self.Ticket.load(BILLING_REPORT.name))
        with then("the story_map bar shows no report link"):
            expect(progress_in(self.read, STORY_MAP)["report_file"]).to(equal(""))
