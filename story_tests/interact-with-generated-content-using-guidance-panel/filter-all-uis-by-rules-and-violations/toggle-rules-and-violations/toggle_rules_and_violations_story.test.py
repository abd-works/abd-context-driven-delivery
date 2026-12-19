from __future__ import annotations

import time

from expects import be_empty, contain, equal, expect

from space.kanban.board_project_examples import open_board_project
from space.kanban.graph_view_examples import (
    BOARD_CODE,
    BOARD_TEXT,
    KANBAN_MODEL,
    SCENARIOS,
    SCENARIOS_GIVEN_LINE,
    SCENARIOS_THEN_LINE,
    STEP_STORY,
    STEP_STORY_WHEN_LINE,
    STORY_MAP,
    STORY_MAP_DELETE_LINE,
    TICKET_CODE,
    seed_checkout_flow_with_graph_files,
    session_of,
)
from story_test import and_, but_, given, scenario, story, then, when

# Epic: Filter All UIs By Rules And Violations
# Every pane of the guidance page reads a file following the session's guidance selection (session.file
# follows_selection), and the session answers only the callouts and the broken rules it shows; the steps here make the
# calls those pages make. The panel's switches and what each pane draws of them are proven in a real browser by
# toggle-rules-and-violations.story.ui_e2e_spec.py beside this file, as the walk of 2026-12-19 did them.

READING_NOTE = "notes/reading.md"
READING_NOTE_TEXT = "See the [plain note](plain.md).\n"
PLAIN_NOTE = "notes/plain.md"
MISLINKED_NOTE = "notes/mislinked.md"
MISLINKED_NOTE_TEXT = "See the [swimlane](../space/kanban/.context/kanban-model.md#no-such-heading).\n"
# The one node checkout-flow's area of change holds, the kanban package of space/kanban, so neither the story map nor
# Delete Ticket's scenarios file is in the session's areas.
KANBAN_AREA = "kanban"
# A note at the project's top that links to a file not there.
GONE_LINK_NOTE = "gone-link.md"
GONE_LINK_NOTE_TEXT = "See [what was here](nowhere/gone.md).\n"
STEP_STORY_THEN_LINE = 17
# The rules of the Stories story map and of the Clean Engineering code, as the guidance panel names each collection.
STORY_MAP_RULES = "stories/story_map"
CODE_RULES = "clean_engineering/code"
# A rule only the rules that compare files find: Ticket.activate, which no test proves, breaks it.
CROSS_FILE_RULE = "operation-has-a-proving-test"
# How long a file read with Cross-file on may take to open: under a second, as a file read on its own does, since it
# reads the file and what is around it, never the whole working copy.
OPENS_WITHIN_SECONDS = 1.0
# What a file read with Cross-file on says while the read of every file it began is still running.
EVERY_FILE_UNDER_WAY = "A read of every file for the rules that compare files is under way"
# A rule of the story map the panel lists with a switch of its own.
NAMED_RULE = "story-name-captures-system-mechanic"


def callouts_of(world, path: str) -> list[dict]:
    """Each callout session.file answers for path as a page of the guidance page reads it, following the session's
    guidance selection."""
    return world.data_of(session_of(world).file(path=path, follows_selection=True))["callouts"]


def shown_callouts_of(world, path: str) -> list[tuple[int, str]]:
    """Each callout of path as a page reads it: its line and the file it opens."""
    return [(callout["line"], callout["section"]["path"]) for callout in callouts_of(world, path)]


def toggle_clean_engineering(world) -> None:
    """Turn Clean Engineering off, or on again, as a press on the guidance panel does."""
    session_of(world).toggle_guidance(part="practice", name="clean_engineering")


def reached_by_steps(world) -> dict[int, list[str]]:
    """What each step of Delete Ticket's shared story test carries, by the step's line, as an agent's read of it answers,
    following no guidance selection: the names it invokes, then those it observes."""
    steps = world.data_of(session_of(world).file(path=STEP_STORY, rules=True))["steps"]
    return {step["line"]: [callout["target"]["node"]["name"] for callout in step["callouts"]] for step in steps}


def toggle_rules(world, collection: str) -> dict:
    """Turn the collection of rules on, or off again, as its switch in the guidance panel does; the selection after."""
    return world.data_of(session_of(world).toggle_guidance(part="rules", name=collection))


def toggle_rule(world, slug: str) -> dict:
    """Turn the story map's rule slug off, or on again, as its own switch in the guidance panel does."""
    return world.data_of(session_of(world).toggle_guidance(part="rule", name=f"{STORY_MAP_RULES}/{slug}"))


def toggle_rules_counted(world) -> dict:
    """Turn Rules off, or on again, as the guidance panel's Rules switch does; the selection after."""
    return world.data_of(session_of(world).toggle_guidance(part="rules_counted", name=""))


def rules_checked(world) -> None:
    """Wait for the check of every file that turning Rules on begins in the background to end."""
    session_of(world).session_graph.count_rules_over_every_file()
    counting = session_of(world).session_graph.rules_counting
    if counting is not None:
        counting.join()


def practice_counts(selection: dict) -> dict[str, int]:
    """Each practice's count of violations, as the guidance panel's practice chips show it."""
    return {practice["key"]: practice["violation_count"] for practice in selection["practices"]}


def rule_switches_of(selection: dict, collection: str) -> list[str]:
    """The rules of collection the guidance panel shows on, as the selection answers them."""
    held = next(rules for rules in selection["rules"] if rules["key"] == collection)
    return [rule["slug"] for rule in held["rules"] if rule["is_on"]]


def broken_rules_of(world, path: str, cross_file: bool = False) -> list[str]:
    """The rules path breaks as every pane shows them, following the guidance panel's choice of rules, each once."""
    read = world.data_of(session_of(world).file(path=path, rules=True, cross_file=cross_file, follows_selection=True))
    return sorted({violation["violation"]["rule"] for violation in read["violations"]})


def checkout_flow(world) -> None:
    """checkout-flow's files, as Delete Ticket's scenarios, its story test and the kanban's code and model hold them."""
    open_board_project(world)
    seed_checkout_flow_with_graph_files(world)


# Story: Toggle Rules And Violations
# Actor: Person
with story("Toggle Rules And Violations"):
    with scenario("A practice turned off leaves out the callouts into its files"):
        with given("Delete Ticket's Given links the ticket to space/kanban/ticket.py and its Then links the board to the kanban's class model, both files of Clean Engineering"):
            checkout_flow(self)
        with when("the Person views the scenarios file with Clean Engineering turned off"):
            toggle_clean_engineering(self)
            self.turned_off = shown_callouts_of(self, SCENARIOS)
        with then("the scenarios file carries no callout, in the rendered view and the source view alike"):
            expect(self.turned_off).to(equal([]))
        with when("the Person turns Clean Engineering on again"):
            toggle_clean_engineering(self)
            self.turned_on = shown_callouts_of(self, SCENARIOS)
        with then("line 7 carries its callout into ticket.py and line 9 its callout into the class model"):
            expect(self.turned_on).to(equal([(SCENARIOS_GIVEN_LINE, TICKET_CODE), (SCENARIOS_THEN_LINE, KANBAN_MODEL)]))

    with scenario("A callout into a file no practice declares shows whatever is turned off"):
        with given("a note, notes/reading.md, links to notes/plain.md, and no fidelity declares either"):
            checkout_flow(self)
            self.project.seed_file(READING_NOTE, READING_NOTE_TEXT)
            self.project.seed_file(PLAIN_NOTE, "# Plain\n")
        with when("the Person views notes/reading.md with Clean Engineering turned off"):
            toggle_clean_engineering(self)
            self.callouts = shown_callouts_of(self, READING_NOTE)
        with then("line 1 carries its callout into notes/plain.md"):
            expect(self.callouts).to(equal([(1, PLAIN_NOTE)]))

    with scenario("A link to a heading not there, in a file left out, says nothing"):
        with given("a markdown file of no practice links to a heading the kanban's class model does not have"):
            checkout_flow(self)
            self.project.seed_file(MISLINKED_NOTE, MISLINKED_NOTE_TEXT)
        with when("the Person views it with Clean Engineering turned off, then on again"):
            toggle_clean_engineering(self)
            self.turned_off = callouts_of(self, MISLINKED_NOTE)
            toggle_clean_engineering(self)
            self.listed = callouts_of(self, MISLINKED_NOTE)
        with then("the line carries no callout"):
            expect(self.turned_off).to(equal([]))
        with but_("with the class model listed, the line's callout says the model has no heading no-such-heading"):
            expect([callout["missing"] for callout in self.listed]).to(equal([f"{KANBAN_MODEL} has no heading #no-such-heading"]))

    with scenario("A link to a file not there says so whatever is turned off"):
        with given("a markdown file links to nowhere/gone.md, a file not there"):
            checkout_flow(self)
            self.project.seed_file(GONE_LINK_NOTE, GONE_LINK_NOTE_TEXT)
        with when("the Person views it with Clean Engineering turned off"):
            toggle_clean_engineering(self)
            self.callouts = callouts_of(self, GONE_LINK_NOTE)
        with then("the line's callout says nowhere/gone.md is not there"):
            expect([callout["missing"] for callout in self.callouts]).to(equal(["nowhere/gone.md is not there"]))

    with scenario("A read that sends no filter holds every callout"):
        with given("the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test"):
            checkout_flow(self)
            session_of(self).graph_trees()
        with when("an agent reads the shared story test, following no guidance selection"):
            self.reached = reached_by_steps(self)
        with then("the When's line carries delete and the Then's line carries CHECKOUT_TICKET"):
            expect(self.reached).to(equal({STEP_STORY_WHEN_LINE: ["delete"], STEP_STORY_THEN_LINE: ["CHECKOUT_TICKET"]}))

    with scenario("A callout into a file outside the session's areas shows while its practice is on"):
        with given("the story map links Delete Ticket to its scenarios file, and checkout-flow's areas hold only the kanban package"):
            checkout_flow(self)
            session_of(self).set_area(area="primary_area_of_change", practice="clean_engineering", paths=[KANBAN_AREA])
        with when("the Person views the story map with Stories on"):
            self.callouts = shown_callouts_of(self, STORY_MAP)
        with then("line 5 carries its callout into Delete Ticket's scenarios file, though the session's areas do not hold that file"):
            expect(self.callouts).to(equal([(STORY_MAP_DELETE_LINE, SCENARIOS)]))

    with scenario("Turning a fidelity's rules off and on again takes its violations out of every pane and back"):
        with given("the guidance panel shows the rules of the Stories story map and of the Clean Engineering code on, and the Knowledge Graph app marks Delete Ticket with the rules it breaks"):
            checkout_flow(self)
            toggle_rules(self, STORY_MAP_RULES)
            toggle_rules(self, CODE_RULES)
            self.story_map_shown = broken_rules_of(self, STORY_MAP)
            self.code_shown = broken_rules_of(self, TICKET_CODE)
            expect(self.story_map_shown).not_to(be_empty)
        with when("the Person turns the Stories story map's rules off in the guidance panel"):
            toggle_rules(self, STORY_MAP_RULES)
            self.story_map_off = broken_rules_of(self, STORY_MAP)
            self.code_while_off = broken_rules_of(self, TICKET_CODE)
        with then("neither the Knowledge Graph app's tree nor the File Explorer's graph list shows a rule of the story map on Delete Ticket, and the Content Viewer shows none on story map"):
            expect(self.story_map_off).to(equal([]))
        with when("the Person turns the Stories story map's rules on again"):
            toggle_rules(self, STORY_MAP_RULES)
            self.story_map_on = broken_rules_of(self, STORY_MAP)
            self.code_on = broken_rules_of(self, TICKET_CODE)
        with then("every pane shows the story map's rules on Delete Ticket again, and the rules of ticket code stayed shown throughout"):
            expect(self.story_map_on).to(equal(self.story_map_shown))
            expect([self.code_while_off, self.code_on]).to(equal([self.code_shown, self.code_shown]))

    with scenario("Turning one rule off leaves the other rules of its fidelity shown"):
        with given("the guidance panel shows the Stories story map's rules on, listing each of them with a switch of its own"):
            checkout_flow(self)
            selection = toggle_rules(self, STORY_MAP_RULES)
            self.listed = rule_switches_of(selection, STORY_MAP_RULES)
            self.shown = broken_rules_of(self, STORY_MAP)
            self.turned = self.shown[0] if self.shown else NAMED_RULE
            expect(self.listed).to(contain(NAMED_RULE))
        with when("the Person turns the rule story-name-captures-system-mechanic off"):
            self.selection_off = toggle_rule(self, self.turned)
            self.shown_off = broken_rules_of(self, STORY_MAP)
        with then("no pane shows story-name-captures-system-mechanic on Delete Ticket, while the story map's other rules still show"):
            expect(rule_switches_of(self.selection_off, STORY_MAP_RULES)).not_to(contain(self.turned))
            expect(self.shown_off).to(equal([rule for rule in self.shown if rule != self.turned]))
        with when("the Person turns story-name-captures-system-mechanic on again"):
            toggle_rule(self, self.turned)
            self.shown_on = broken_rules_of(self, STORY_MAP)
        with then("every pane shows it on Delete Ticket again"):
            expect(self.shown_on).to(equal(self.shown))

    with scenario("Cross-file adds the rules that compare files, and a file opens with them at once"):
        with given("the guidance panel shows the Clean Engineering code's rules on and Cross-file off, so ticket code shows only the rules its own read finds"):
            checkout_flow(self)
            toggle_rules(self, CODE_RULES)
            self.own = broken_rules_of(self, TICKET_CODE)
        with when("the Person turns Cross-file on in the guidance panel"):
            self.selection = self.data_of(session_of(self).toggle_guidance(part="cross_file", name=""))
            self.with_cross_file = broken_rules_of(self, TICKET_CODE, cross_file=True)
        with then("ticket code shows, beside its own broken rules, those only the rules that compare files find, such as operation-has-a-proving-test on Ticket.activate"):
            expect([self.selection["is_cross_file"], self.with_cross_file]).to(equal([True, sorted({*self.own, CROSS_FILE_RULE})]))
        with when("the Person opens board code with Cross-file on while the read of every file it begins is still under way"):
            # The graph's reads held while board code opens, so the read of every file its Cross-file starts waits under
            # way, as it does on a working copy far larger than this one, whatever the read the ticket code began has
            # done by now.
            reads = session_of(self).graph.reads
            with reads.taken():
                started = time.perf_counter()
                self.board = self.data_of(session_of(self).file(path=BOARD_CODE, rules=True, cross_file=True, follows_selection=True))
                self.board_seconds = time.perf_counter() - started
            reads.every_file_read.wait()
            self.board_own = broken_rules_of(self, BOARD_CODE)
        with then("board code shows its text and its broken rules in one read, under a second, without waiting for that read of every file, and says the read is under way"):
            shown = sorted({violation["violation"]["rule"] for violation in self.board["violations"]})
            under_way = EVERY_FILE_UNDER_WAY in self.board["files_left"]
            expect([self.board["text"], shown, self.board_seconds < OPENS_WITHIN_SECONDS, under_way]).to(equal([BOARD_TEXT, self.board_own, True, True]))

    with scenario("Turn Rules off so no rule is read or counted"):
        with given("the guidance panel shows Rules on and each practice's count of violations"):
            checkout_flow(self)
            toggle_rules(self, STORY_MAP_RULES)
            selection = toggle_rules(self, CODE_RULES)
            rules_checked(self)
            self.counts = practice_counts(self.data_of(session_of(self).guidance_selection()))
            self.story_map_shown = broken_rules_of(self, STORY_MAP)
            expect([selection["are_rules_counted"], self.counts["stories"] > 0, self.story_map_shown != []]).to(equal([True, True, True]))
        with when("the Person turns Rules off in the guidance panel"):
            self.off = toggle_rules_counted(self)
            self.story_map_off = broken_rules_of(self, STORY_MAP)
        with then("the session keeps Rules off, every practice's count shows 0, and no pane reads a file with its rules or shows a broken rule on a node"):
            expect([self.off["are_rules_counted"], set(practice_counts(self.off).values()), self.story_map_off]).to(equal([False, {0}, []]))
        with when("the Person turns Rules on again"):
            self.on = toggle_rules_counted(self)
            rules_checked(self)
            self.counts_on = practice_counts(self.data_of(session_of(self).guidance_selection()))
            self.story_map_on = broken_rules_of(self, STORY_MAP)
        with then("the counts and the broken rules show as before"):
            expect([self.on["are_rules_counted"], self.counts_on, self.story_map_on]).to(equal([True, self.counts, self.story_map_shown]))
