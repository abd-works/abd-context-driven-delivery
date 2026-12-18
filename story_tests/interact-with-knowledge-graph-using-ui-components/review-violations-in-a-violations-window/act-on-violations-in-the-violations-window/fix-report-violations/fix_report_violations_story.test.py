from __future__ import annotations

from expects import contain, equal, expect

from space.kanban.board_project_examples import open_board_project
from space.kanban.session_board_examples import (
    CHECKOUT_CHAT,
    CHECKOUT_FLOW,
    STORY_MAP,
    STORY_MAP_FILE,
    STORY_MAP_REPORT,
    STORY_MAP_TEXT,
    ReportSeed,
    saved_graph,
    saved_practice,
    seed_checkout_flow_held_on_violations,
)
from story_test import and_, background, but_, given, pending, scenario, story, then, when

# The story map's report with its graph hit, verb-noun-format on line 6, and the judgment the validating agent adds,
# do-not-invent-requirements failed on line 7: a report of two rules.
TWO_RULE_REPORT = ReportSeed(
    STORY_MAP_REPORT,
    text="# Graph rule validation\n\n## Judgment — `.context/story-map.md`\n\n### `do-not-invent-requirements` — Fail\n- story-map.md:7 `Confirm Order`: no source names this story.\n",
    graph=saved_graph(saved_practice("stories", "node-1", STORY_MAP_FILE, 6, ("verb-noun-format", "Name the story with a verb"))),
)
# The board re-reads an open report when the board refreshes; Python has no open report to read again.
REREAD_BY_THE_PAGE = (
    "The board page reads an open report again after a validate; act-on-violations-in-the-violations-window.story.ui.spec.ts "
    "'Read an open report again after the fix' runs it."
)


def fills_to(scenario, chat: str) -> list[str]:
    """The fills sent to chat, oldest first."""
    newest_first = scenario.data_of(scenario.Chat.load(chat).messages())
    return [message["text"] for message in reversed(newest_first) if message["kind"] == "fill"]


def connect_checkout_chat(scenario) -> None:
    """A live chat that checkout-flow's ticket is assigned to, as the board's chat bar checks in."""
    scenario.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
    scenario.Ticket.load(CHECKOUT_FLOW.name).assign_chat(chat=CHECKOUT_CHAT)


# Epic: Act On Violations In The Violations Window
# Orders: 0.10.1.1.1

# Story: Fix Report Violations
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("Fix Report Violations"):
    with scenario("Fix one violation at its line"):
        with given("checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())
        with and_("a chat is connected"):
            connect_checkout_chat(self)
        with when("the Person fixes that violation"):
            self.Chat.load(CHECKOUT_CHAT).send("fill", self.report["rules"][0]["violations"][0]["fix"])
        with then("the chat's prompt is filled with one message, for the person to edit and send, naming the verb-noun-format rule, the error at .context/story-map.md:6, and the content that failed, with instructions to fix it"):
            fills = fills_to(self, CHECKOUT_CHAT)
            expect(len(fills)).to(equal(1))
            expect(fills[0]).to(contain("Fix this violation", "verb-noun-format", f"{STORY_MAP_FILE}:6: Name the story with a verb", "> 6 |"))
    with scenario("Say a violation is false"):
        with given("checkout-flow's story_map report lists verb-noun-format at .context/story-map.md line 6"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())
        with and_("a chat is connected"):
            connect_checkout_chat(self)
        with when("the Person says that violation is false"):
            self.Chat.load(CHECKOUT_CHAT).send("fill", self.report["rules"][0]["violations"][0]["false"])
        with then("the chat's prompt is filled with one message, for the person to edit and send, saying the violation is false and asking to investigate the rule for errors, naming the verb-noun-format rule, the finding at .context/story-map.md:6, and the content it judged"):
            fills = fills_to(self, CHECKOUT_CHAT)
            expect(len(fills)).to(equal(1))
            expect(fills[0]).to(contain("is false. Investigate the rule for errors.", "verb-noun-format", f"{STORY_MAP_FILE}:6: Name the story with a verb", "> 6 |"))
        with and_("the message asks that none of the content the finding names be changed"):
            expect(fills_to(self, CHECKOUT_CHAT)[0]).to(contain("Change none of the content the finding names."))
    with scenario("Fix every violation of a rule"):
        with given("checkout-flow's story_map report lists verb-noun-format"):
            open_board_project(self)
            seed_checkout_flow_held_on_violations(self.project)
            connect_checkout_chat(self)
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())
        with when("the Person fixes every violation of verb-noun-format"):
            self.Chat.load(CHECKOUT_CHAT).send("fill", self.report["rules"][0]["fix_prompt"])
        with then("the chat's prompt is filled with one message, for the person to edit and send: Fix all violations of verb-noun-format found in this report, naming checkout-flow's story_map report"):
            fills = fills_to(self, CHECKOUT_CHAT)
            expect(len(fills)).to(equal(1))
            expect(fills[0]).to(contain(f"Fix all violations of verb-noun-format found in this report: .sessions/{CHECKOUT_FLOW.name}/validation-reports/{STORY_MAP_REPORT}.md"))
    with scenario("Fix every violation in the report"):
        with given("checkout-flow's report lists violations of verb-noun-format and do-not-invent-requirements"):
            open_board_project(self)
            self.project.seed_file(STORY_MAP_FILE, STORY_MAP_TEXT)
            self.project.seed_session(CHECKOUT_FLOW)
            self.project.seed_report(CHECKOUT_FLOW, TWO_RULE_REPORT)
            self.report = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).work.progress_of(STORY_MAP).report())
            expect(sorted(rule["rule"]["slug"] for rule in self.report["rules"])).to(equal(["do-not-invent-requirements", "verb-noun-format"]))
        with and_("a chat is connected"):
            connect_checkout_chat(self)
        with when("the Person fixes every violation in the report"):
            self.Chat.load(CHECKOUT_CHAT).send("fill", self.report["fix_prompt"])
        with then("the chat's prompt is filled with one message, for the person to edit and send: Fix all violations found in this report, naming checkout-flow's report"):
            fills = fills_to(self, CHECKOUT_CHAT)
            expect(len(fills)).to(equal(1))
            expect(fills[0]).to(contain(f"Fix all violations found in this report: .sessions/{CHECKOUT_FLOW.name}/validation-reports/{STORY_MAP_REPORT}.md"))
    with scenario("Read an open report again after the fix"):
        pending(REREAD_BY_THE_PAGE)
        with given("checkout-flow's story_map report is open with verb-noun-format listed"):
            raise NotImplementedError
        with when("Claude Code validates the story map again with no violations"):
            raise NotImplementedError
        with then("the open report lists no rules"):
            raise NotImplementedError
