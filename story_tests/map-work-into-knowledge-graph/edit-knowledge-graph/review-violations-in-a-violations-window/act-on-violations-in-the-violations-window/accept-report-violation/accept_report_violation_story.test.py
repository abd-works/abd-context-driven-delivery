from __future__ import annotations

import json
from expects import contain, equal, expect, raise_error
from space.kanban.session_board_examples import (
    CHECKOUT_CHAT,
    CHECKOUT_FLOW,
    ENTITY_ROOT_FILE,
    STORY_MAP,
    STORY_MAP_FILE,
    STORY_MAP_REPORT,
    STORY_MAP_TEXT,
    ReportSeed,
    saved_graph,
    saved_practice,
    seed_checkout_flow_held_on_violations,
    seed_checkout_flow_open,
)

from space.kanban.board_project_examples import open_board_project
from space.kanban.story_test import expect_held_on_violations, progress_in
from story_test import and_, background, but_, given, pending, scenario, story, then, when


REPORTS = f".sessions/{CHECKOUT_FLOW.name}/validation-reports"


ACCEPTED_FILE = ".context/violations-accepted.json"


# The one hit of checkout-flow's story map report, as the report panel shows it and sends it back to accept it.
STORY_MAP_HIT = {"rule": "verb-noun-format", "message": "Name the story with a verb", "location": STORY_MAP_FILE, "line": 6, "node_id": "node-1"}


# A later validate of the story map that finds the same rule on the same node, saying something else.
REWORDED_REPORT = ReportSeed(
    "stories-story-map-20261101T120000",
    graph=saved_graph(saved_practice("stories", "node-1", STORY_MAP_FILE, 6, ("verb-noun-format", "Name the story with a verb and a noun"))),
)


# The story map's report with no graph hit and the judgment the validating agent adds: one rule failed on line 7.
JUDGED_FINDING = {"rule": "do-not-invent-requirements", "message": "`Confirm Order`: no source names this story.", "location": STORY_MAP_FILE, "line": 7, "node_id": ""}


JUDGED_REPORT = ReportSeed(
    STORY_MAP_REPORT,
    text="# Graph rule validation\n\n## Judgment — `.context/story-map.md`\n\n### `do-not-invent-requirements` — Fail\n- story-map.md:7 `Confirm Order`: no source names this story.\n",
    graph=saved_graph(saved_practice("stories", "node-1", STORY_MAP_FILE, 6)),
)


UNREADABLE_ACCEPTED = "{ accepted: ["


def accepted_in(project) -> list[dict]:
    """Each acceptance the project's violations-accepted.json keeps."""
    return json.loads((project.root / ACCEPTED_FILE).read_text(encoding="utf-8"))["accepted"]


def story_map_report(world) -> dict:
    """checkout-flow's story_map report as the report panel reads it."""
    return world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())


def listed_in(report: dict, kind: str = "rules") -> list[tuple[str, int]]:
    """Each rule of report's open rules, or of its accepted ones, with how many violations it lists."""
    return [(rule["rule"]["slug"], len(rule["violations"])) for rule in report[kind]]


def seed_story_map_hit_accepted(world) -> None:
    """checkout-flow held on its story map's one violation, which the Person accepted on the report."""
    seed_checkout_flow_held_on_violations(world.project)
    world.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).accept_violation(**STORY_MAP_HIT)


RENAME_COMMENT = "Rename it to Place Order"


SUBMIT_COMMENT = "Call it Submit Order"


def story_map_hit_subject(world) -> dict:
    """What a comment on the story map's one violation is on, as the report the board opens names it."""
    rule = story_map_report(world)["rules"][0]
    return rule["violations"][0]["comment_subject"]


def comment_on_story_map_hit(world, text: str) -> dict:
    """The Person's comment on the story map's one violation, kept in checkout-flow's session, as the board adds it."""
    subject = story_map_hit_subject(world)
    world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.add_about(subject=subject["anchor"], about=subject["about"], text=text)
    return subject


def comments_on(world, anchor: str) -> list[dict]:
    return world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.about(subject=anchor))


def fills_to(world, chat: str) -> list[str]:
    """The fills sent to chat, oldest first."""
    newest_first = world.data_of(world.Chat.load(chat).messages())
    return [message["text"] for message in reversed(newest_first) if message["kind"] == "fill"]


# Epic: Move Work Forward On Session Board
# Sub-epic: Validate Fidelity Outputs
# Map: ../../../.context/story-map.md#s-person----accept-report-violation
# Model: ../../../.context/kanban-model.md
# Realizations: ../../../.context/session-board-scenario-realization.md

# Story: Accept Report Violation
# Actor: Person
with story("Accept Report Violation"):
    with scenario("Accept a violation as it is"):
        # Evidence: observed: validate-fidelity-outputs.story.shared.py (domain and server tiers) and validate-fidelity-outputs.story.ui.spec.ts 'Accept a violation as it is'; side-panel-client.spec 'with Accept pressed on one violation'.
        with given("checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6, on the story node-1, saying Name the story with a verb"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
        with when("the Person accepts that violation"):
            # Board page -> FidelityProgress.accept_violation(rule, message, location, line, node_id)
            # FidelityProgress -> ReportFile.accept(the violation as the report showed it)
            # ReportFile -> AcceptedViolations.accept(the violation as the saved graph names it)
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).accept_violation(**STORY_MAP_HIT))
        with then(".context/violations-accepted.json keeps verb-noun-format on node-1 with the message Name the story with a verb"):
            kept = [(entry["rule"], entry["node_id"], entry["message"]) for entry in accepted_in(self.project)]
            expect(kept).to(equal([("verb-noun-format", "node-1", "Name the story with a verb")]))
        with and_("the story_map report lists no rules and says it leaves out 1 accepted violation"):
            # FidelityProgress.report() -> ReportFile.report() -> AcceptedViolations.accepted_among(the report's violations)
            report = story_map_report(self)
            expect((self.report["rules"], report["rules"], report["violation_count"], report["accepted_count"], listed_in(report, "accepted"))).to(
                equal(([], [], 0, 1, [("verb-noun-format", 1)]))
            )
        with and_("the story_map tile marks Validate ✓ with no violations"):
            # Ticket.load() -> FidelityProgress.from_log() -> FidelityProgress._with_accepted_left_out()
            progress = progress_in(self.data_of(self.Ticket.load(CHECKOUT_FLOW.name)), STORY_MAP)
            expect((progress["actions"]["validate"], progress["state"], progress["has_violations"], progress["violation_count"])).to(equal(("done", "done", False, 0)))
    with scenario("Leave an accepted violation out of the next validation"):
        # Evidence: observed: validate-fidelity-outputs.story.shared.py (domain tier); checked_graph_spec 'that checks a graph one of whose violations a person accepted'; validation_report_spec 'should say how many accepted violations it leaves out and the file that keeps them'.
        with given("the session checkout-flow has an entity root with a private-method-naming violation"):
            open_board_project(self)
            self.project.seed_graph_example(ENTITY_ROOT_FILE)
            seed_checkout_flow_open(self.project)
        with and_("Claude Code validated ddd-tactics on that file"):
            self.first = str(self.Validate().validate(guidance=["ddd-tactics"], paths=[ENTITY_ROOT_FILE]))
        with and_("the Person accepted every private-method-naming violation of the ddd-tactics report"):
            progress = self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of("ddd-tactics")
            rule = next(rule for rule in self.data_of(progress.report())["rules"] if rule["rule"]["slug"] == "private-method-naming")
            self.accepted = [listed["violation"] for listed in rule["violations"]]
            for violation in self.accepted:
                progress.accept_violation(**{name: violation[name] for name in ("rule", "message", "location", "line", "node_id")})
        with when("Claude Code validates ddd-tactics on that file again"):
            # Validate.validate() -> CheckedGraph.violations() -> AcceptedViolations.open_among(the graph's violations)
            # ReportText -> CheckedGraph.accepted()
            self.again = str(self.Validate().validate(guidance=["ddd-tactics"], paths=[ENTITY_ROOT_FILE]))
            self.saved = sorted((self.project.root / REPORTS).glob("ddd-tactics-*.md"))[-1].read_text(encoding="utf-8")
        with then("the validation report names no private-method-naming violation"):
            named = [any(violation["message"] in text for violation in self.accepted) for text in (self.first, self.again, self.saved)]
            expect(named).to(equal([True, False, False]))
        with and_("it says how many accepted violations it leaves out, kept in .context/violations-accepted.json"):
            expect(self.saved).to(contain(f"**Accepted violations left out:** {len(self.accepted)}"))
            expect(self.saved).to(contain(ACCEPTED_FILE))
        with and_("the session log's validate line names no private-method-naming violation"):
            last = [line for line in (self.project.sessions / CHECKOUT_FLOW.name / "session.log").read_text(encoding="utf-8").splitlines() if " validate " in line][-1]
            expect("graph-rule private-method-naming" in last).to(equal(False))
    with scenario("Show an accepted violation again once its finding changes"):
        # Evidence: observed: validate-fidelity-outputs.story.shared.py (domain tier) and validate-fidelity-outputs.story.ui.spec.ts; accepted_violations_spec 'should show it again when the finding's message changes', 'should show it again when the node's id changes'.
        with given("the Person accepted verb-noun-format on node-1 saying Name the story with a verb"):
            open_board_project(self)
            seed_story_map_hit_accepted(self)
        with when("Claude Code validates the story map again and finds verb-noun-format on node-1 saying Name the story with a verb and a noun"):
            self.project.seed_report(CHECKOUT_FLOW, REWORDED_REPORT)
        with then("the story_map report lists verb-noun-format with one violation again"):
            report = story_map_report(self)
            expect((listed_in(report), report["accepted_count"])).to(equal(([("verb-noun-format", 1)], 0)))
        with and_("the story_map tile marks Validate as violations"):
            expect_held_on_violations(self.data_of(self.Ticket.load(CHECKOUT_FLOW.name)), STORY_MAP)
    with scenario("Accept a judged finding on a line of a file"):
        # Evidence: observed: validate-fidelity-outputs.story.shared.py (domain tier); accepted_violations_spec 'with a judged finding on a line of a file accepted'.
        with given("checkout-flow's story_map report's judgment fails do-not-invent-requirements at story-map.md line 7, which reads - Confirm Order"):
            open_board_project(self)
            self.project.seed_file(STORY_MAP_FILE, STORY_MAP_TEXT)
            self.project.seed_session(CHECKOUT_FLOW)
            self.project.seed_report(CHECKOUT_FLOW, JUDGED_REPORT)
        with when("the Person accepts that finding"):
            self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).accept_violation(**JUDGED_FINDING)
        with then(".context/violations-accepted.json keeps do-not-invent-requirements on .context/story-map.md with the judged content - Confirm Order and no line number"):
            kept = [(entry["rule"], entry["file"], entry["content"], "line" in entry) for entry in accepted_in(self.project)]
            expect(kept).to(equal([("do-not-invent-requirements", STORY_MAP_FILE, "- Confirm Order", False)]))
        with and_("the story_map report lists no rules"):
            report = story_map_report(self)
            expect((report["rules"], report["accepted_count"])).to(equal(([], 1)))
    with scenario("Take an acceptance back"):
        # Evidence: observed: validate-fidelity-outputs.story.shared.py (domain and server tiers) and validate-fidelity-outputs.story.ui.spec.ts 'Take an acceptance back'.
        with given("the Person accepted verb-noun-format on node-1 saying Name the story with a verb"):
            open_board_project(self)
            seed_story_map_hit_accepted(self)
        with and_("the story_map report lists that violation among the accepted ones"):
            self.accepted = story_map_report(self)["accepted"][0]["violations"][0]["violation"]
        with when("the Person takes that acceptance back"):
            # Board page -> FidelityProgress.reopen_violation(rule, message, location, line, node_id)
            # FidelityProgress -> ReportFile.reopen() -> AcceptedViolations.reopen()
            asked = {name: self.accepted[name] for name in ("rule", "message", "location", "line", "node_id")}
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).reopen_violation(**asked))
        with then("the story_map report lists verb-noun-format with one violation again"):
            expect((listed_in(self.report), listed_in(story_map_report(self)), self.report["accepted_count"])).to(
                equal(([("verb-noun-format", 1)], [("verb-noun-format", 1)], 0))
            )
        with and_(".context/violations-accepted.json keeps no acceptance"):
            expect(accepted_in(self.project)).to(equal([]))
    with scenario("Refuse accepted violations that are not readable JSON"):
        # Evidence: observed: validate-fidelity-outputs.story.shared.py (domain tier); accepted_violations_spec 'whose file is not readable JSON'.
        with given("checkout-flow's story map has violations"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
        with and_(".context/violations-accepted.json is not readable JSON"):
            self.project.seed_file(ACCEPTED_FILE, UNREADABLE_ACCEPTED)
        with when("the Person opens checkout-flow's story_map report"):
            self.opening = lambda: self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report()
        with then("the report is refused, naming .context/violations-accepted.json and how to repair it"):
            # AcceptedViolations -> AcceptedViolationsUnreadable(the file, what is wrong in it)
            expect(self.opening).to(raise_error(Exception, contain("violations-accepted.json", "Repair it")))
        with and_("the file is left as it was"):
            expect((self.project.root / ACCEPTED_FILE).read_text(encoding="utf-8")).to(equal(UNREADABLE_ACCEPTED))
