"""Read Violations In The Violations Window: the shared scenarios the Python tiers replay.

Scenarios: story_tests/move-work-forward-on-session-board/work-fidelity-outputs-on-board/validate-fidelity-outputs-on-board/validate_fidelity_outputs_on_board_story.test.md.
Map: .context/story-map.md#e-validate-fidelity-outputs. Model: .context/kanban-model.md.

Steps reach the board, the session, and the Validate action only through the namespace a tier hands them
(`world.Ticket`, `world.Validate`, `world.sessions`), so the domain spec and the cdd tools spec replay the same steps.

Covered by the board app's TypeScript client specs in space/kanban/app, not here, because they have no Python
operation: Display Violations Band (both: board-page-view.tsx draws the band); Fix Report Violations (all four: the
board app writes the fix message, and reads an open report again after a tool call); Open Validation Report "Open a
violation's file at its line" (the Files app marks the line); Validate Fidelity "Send the fidelity to validate" (the
board app writes the command) and "Keep Validate off with nothing to check". Comment On Report Violation "Comment
on a violation of a folder" is covered by space/kanban/report_prompts_spec.py, which builds a violation on a folder
with no line, as no seeded report holds one; the board's comment box and its button are covered by the board's
story_tests/interact-with-knowledge-graph-using-ui-components/review-violations-in-a-violations-window/act-on-violations-in-the-violations-window/act-on-violations-in-the-violations-window.story.ui.spec.ts.
"""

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
from space.kanban.story_test import SharedStories, progress_in

shared_stories = SharedStories("Read Violations In The Violations Window")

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


@shared_stories.scenario("Open Validation Report", "Open a fidelity's latest report")  # id:st-opv2dr id:sc-4intbk
def _(s):
    @s.given("checkout-flow's story map has the validation report stories-story-map-20261101T100000.md with its saved graph")
    def _(world):
        seed_checkout_flow_held_on_violations(world.project)

    @s.and_("the graph names verb-noun-format on .context/story-map.md line 6")
    def _(world):
        # The graph saved with the report above, STORY_MAP_GRAPH, holds that one hit.
        pass

    @s.when("the Person opens checkout-flow's story_map report")
    def _(world):
        world.report = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())

    @s.then("the report panel shows .sessions/checkout-flow/validation-reports/stories-story-map-20261101T100000.md")
    def _(world):
        expect(world.report["path"]).to(equal(f"{REPORTS}/{STORY_MAP_REPORT}.md"))

    @s.and_("it lists verb-noun-format with one violation at .context/story-map.md line 6 and the source lines around it")
    def _(world):
        listed = [(rule["rule"]["slug"], [(listed["violation"]["location"], listed["violation"]["line"], {"number": 6, "text": "- Handle Payment"} in listed["violation"]["source"]) for listed in rule["violations"]]) for rule in world.report["rules"]]
        expect(listed).to(equal([("verb-noun-format", [(STORY_MAP_FILE, 6, True)])]))


@shared_stories.scenario("Open Validation Report", "Show every fidelity's violations at once")  # id:st-opv2dr id:sc-px9rnd
def _(s):
    @s.given("checkout-flow has violations")
    def _(world):
        seed_checkout_flow_held_on_violations(world.project)

    @s.when("the Person opens checkout-flow's violations from its card")
    def _(world):
        world.report = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).violations())

    @s.then("the report panel shows .sessions/checkout-flow/validation-reports with every rule broken, each naming its fidelity")
    def _(world):
        expect((world.report["path"], [(rule["fidelity"]["slug"], rule["rule"]["slug"]) for rule in world.report["rules"]])).to(equal((REPORTS, [(STORY_MAP, "verb-noun-format")])))


@shared_stories.scenario("Open Validation Report", "Say a report has no saved graph")  # id:st-opv2dr id:sc-nipkho
def _(s):
    @s.given("the ticket's latest story_map report has no graph saved beside it")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_report(CHECKOUT_FLOW, REPORT_WITHOUT_GRAPH)

    @s.when("the Person opens the story_map report")
    def _(world):
        world.report = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())

    @s.then("the report panel shows the report's text")
    def _(world):
        expect(world.report["text"]).to(equal(REPORT_WITHOUT_GRAPH.text))

    @s.and_("it says the report has no saved graph in place of saying it has no violations")
    def _(world):
        expect((world.report["has_saved_graph"], world.report["rules"])).to(equal((False, [])))


@shared_stories.scenario("Open Validation Report", "Say a report's saved graph is out of date")  # id:st-opv2dr id:sc-rrg2xn
def _(s):
    @s.given("checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes")
    def _(world):
        seed_checkout_flow_with_outdated_report(world.project)

    @s.when("the Person opens the story_map report")
    def _(world):
        world.report = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())

    @s.then("the report panel shows the report's text")
    def _(world):
        expect(world.report["text"]).to(equal(REPORT_WITH_OUTDATED_GRAPH.text))

    @s.and_("it says the report's saved graph is out of date in place of its graph's rules")
    def _(world):
        expect((world.report["is_out_of_date"], world.report["rules"])).to(equal((True, [])))


@shared_stories.scenario("Open Validation Report", "Say a validate did not finish")  # id:st-opv2dr id:sc-y5xhao
def _(s):
    @s.given("checkout-flow's latest story_map report was left by a validate cut off before it saved its result")
    def _(world):
        seed_checkout_flow_held_on_violations(world.project)
        world.project.seed_report(CHECKOUT_FLOW, CUT_OFF_REPORT)

    @s.when("the Person opens the story_map report")
    def _(world):
        world.progress = world.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP)
        world.report = world.data_of(world.progress.report())

    @s.then("the report panel says the validate did not finish, in place of counting violations")
    def _(world):
        expect((world.report["is_finished"], world.report["rules"])).to(equal((False, [])))

    @s.and_("it offers to validate the story_map again")
    def _(world):
        expect(world.progress.next_action).to(equal("validate"))


@shared_stories.scenario("Open Validation Report", "Read the board with an out-of-date report")  # id:st-opv2dr id:sc-mtfikw
def _(s):
    @s.given("checkout-flow's latest story_map report has a graph saved in a shape the graph no longer writes")
    def _(world):
        seed_checkout_flow_with_outdated_report(world.project)

    @s.when("the session board reads checkout-flow")
    def _(world):
        world.read = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name))

    @s.then("the story_map bar links that report")
    def _(world):
        expect(progress_in(world.read, STORY_MAP)["report_file"]).to(equal(f"{REPORTS}/{STORY_MAP_REPORT}.md"))


@shared_stories.scenario("Open Validation Report", "Say there is no report")  # id:st-opv2dr id:sc-2spnrg
def _(s):
    @s.given("billing-report has no validation report")
    def _(world):
        world.project.seed_session(BILLING_REPORT)

    @s.when("the session board reads billing-report")
    def _(world):
        world.read = world.data_of(world.Ticket.load(BILLING_REPORT.name))

    @s.then("the story_map bar shows no report link")
    def _(world):
        expect(progress_in(world.read, STORY_MAP)["report_file"]).to(equal(""))
