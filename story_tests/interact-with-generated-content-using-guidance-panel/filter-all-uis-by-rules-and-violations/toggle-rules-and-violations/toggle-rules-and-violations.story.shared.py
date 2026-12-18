"""Toggle Rules And Violations: the shared scenarios the Python tiers replay.

Scenarios: toggle_rules_and_violations_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/switch-files-app-between-files-and-graph/switch-files-app-between-files-and-graph.story.shared.py, whose notes follow.

Switch Files App Between Files And Graph: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/
switch_files_app_between_files_and_graph_story.test.md and, for what a selected node opens, story_tests/
review-generated-work-in-file-viewer/open-graph-nodes-in-files-app/open_graph_nodes_in_files_app_story.test.md.
Map: .context/story-map.md, (E) Switch Files App Between Files And Graph and (E) Open Graph Nodes In Files App.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd
tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the Files app's own specs (`panel/apps/guidance_panel/shared/files/files-graph.spec.ts`), not here, because only the page
shows them: the file bar's Graph button, each tree drawn collapsed, the open file kept open, switching back to the files,
the practice toggles and the chat bar's dots narrowing the graph, files opening below the first, folds opening around the
selected nodes, and the page scrolling to them. The Thens below check what the session answers the page for each: the
practice trees of the files listed, and the lines a selected node covers in each file.
"""

from __future__ import annotations

import time

from expects import be_empty, contain, equal, expect
from space.kanban.story_test import SharedStories
from space.kanban.graph_view_examples import (
    STORY_MAP,
    STORY_MAP_DELETE_LINE,
    SCENARIOS,
    SCENARIOS_GIVEN_LINE,
    SCENARIOS_THEN_LINE,
    BOARD_CODE,
    BOARD_TEXT,
    KANBAN_MODEL,
    STEP_LISTED,
    STEP_STORY,
    STEP_STORY_WHEN_LINE,
    TICKET_CODE,
    seed_checkout_flow_with_graph_files,
    session_of,
)

shared_stories = SharedStories("Toggle Rules And Violations")


READING_NOTE = "notes/reading.md"


READING_NOTE_TEXT = "See the [plain note](plain.md).\n"


PLAIN_NOTE = "notes/plain.md"


MISLINKED_NOTE = "notes/mislinked.md"


MISLINKED_NOTE_TEXT = "See the [swimlane](../space/kanban/.context/kanban-model.md#no-such-heading).\n"


# Seed: the one node checkout-flow's area of change holds, the kanban package of space/kanban, so neither the story map
# nor Delete Ticket's scenarios file is in the session's areas.
KANBAN_AREA = "kanban"


# Seed: a note at the project's top that links to a file not there.
GONE_LINK_NOTE = "gone-link.md"


GONE_LINK_NOTE_TEXT = "See [what was here](nowhere/gone.md).\n"


STEP_STORY_THEN_LINE = 17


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


# The rules of the Stories story map and of the Clean Engineering code, as the guidance panel names each collection.
STORY_MAP_RULES = "stories/story_map"


CODE_RULES = "clean_engineering/code"


# A rule only the rules that compare files find: Ticket.activate, which no test proves, breaks it.
CROSS_FILE_RULE = "operation-has-a-proving-test"


# How long a file read with Cross-file on may take to open: under a second, as a file read on its own does, since
# it reads the file and what is around it, never the whole working copy.
OPENS_WITHIN_SECONDS = 1.0


# What a file read with Cross-file on says while the read of every file it began is still running.
EVERY_FILE_UNDER_WAY = "A read of every file for the rules that compare files is under way"


# A rule of the story map the panel lists with a switch of its own.
NAMED_RULE = "story-name-captures-system-mechanic"


def toggle_rules(world, collection: str) -> dict:
    """Turn the collection of rules on, or off again, as its switch in the guidance panel does; the selection after."""
    return world.data_of(session_of(world).toggle_guidance(part="rules", name=collection))


def toggle_rule(world, slug: str) -> dict:
    """Turn the story map's rule slug off, or on again, as its own switch in the guidance panel does."""
    return world.data_of(session_of(world).toggle_guidance(part="rule", name=f"{STORY_MAP_RULES}/{slug}"))


def rule_switches_of(selection: dict, collection: str) -> list[str]:
    """The rules of collection the guidance panel shows on, as the selection answers them."""
    held = next(rules for rules in selection["rules"] if rules["key"] == collection)
    return [rule["slug"] for rule in held["rules"] if rule["is_on"]]


def broken_rules_of(world, path: str, cross_file: bool = False) -> list[str]:
    """The rules path breaks as every pane shows them, following the guidance panel's choice of rules, each once."""
    read = world.data_of(session_of(world).file(path=path, rules=True, cross_file=cross_file, follows_selection=True))
    return sorted({violation["violation"]["rule"] for violation in read["violations"]})


def seed_step_story_graph(world) -> None:
    """Seed: checkout-flow's files, and its graph read from Delete Ticket's shared story test and the code it reaches."""
    seed_checkout_flow_with_graph_files(world)
    session_of(world).graph_trees(paths=STEP_LISTED)


@shared_stories.scenario("Toggle Rules And Violations", "A practice turned off leaves out the callouts into its files")
def _(s):
    @s.given("Delete Ticket's Given links the ticket to space/kanban/ticket.py and its Then links the board to the kanban's class model, both files of Clean Engineering")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person views the scenarios file with Clean Engineering turned off, then on again")
    def _(world):
        toggle_clean_engineering(world)
        world.turned_off = shown_callouts_of(world, SCENARIOS)
        toggle_clean_engineering(world)
        world.turned_on = shown_callouts_of(world, SCENARIOS)

    @s.then("with it off, the scenarios file carries no callout")
    def _(world):
        expect(world.turned_off).to(equal([]))

    @s.then("with it on again, line 7 carries its callout into ticket.py and line 9 its callout into the class model")
    def _(world):
        expect(world.turned_on).to(equal([(SCENARIOS_GIVEN_LINE, TICKET_CODE), (SCENARIOS_THEN_LINE, KANBAN_MODEL)]))


@shared_stories.scenario("Toggle Rules And Violations", "A callout into a file no practice declares shows whatever is turned off")
def _(s):
    @s.given("a note, notes/reading.md, links to notes/plain.md, and no fidelity declares either")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(READING_NOTE, READING_NOTE_TEXT)
        world.project.seed_file(PLAIN_NOTE, "# Plain\n")

    @s.when("the Person views notes/reading.md with Clean Engineering turned off")
    def _(world):
        toggle_clean_engineering(world)
        world.callouts = shown_callouts_of(world, READING_NOTE)

    @s.then("line 1 carries its callout into notes/plain.md")
    def _(world):
        expect(world.callouts).to(equal([(1, PLAIN_NOTE)]))


@shared_stories.scenario("Toggle Rules And Violations", "A link to a heading not there, in a file left out, says nothing")
def _(s):
    @s.given("a markdown file of no practice links to a heading the kanban's class model does not have")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(MISLINKED_NOTE, MISLINKED_NOTE_TEXT)

    @s.when("the Person views it with Clean Engineering turned off, then on again")
    def _(world):
        toggle_clean_engineering(world)
        world.turned_off = callouts_of(world, MISLINKED_NOTE)
        toggle_clean_engineering(world)
        world.listed = callouts_of(world, MISLINKED_NOTE)

    @s.then("with Clean Engineering off, the line carries no callout")
    def _(world):
        expect(world.turned_off).to(equal([]))

    @s.then("with the class model listed, the line's callout says the model has no heading no-such-heading")
    def _(world):
        expect([callout["missing"] for callout in world.listed]).to(equal([f"{KANBAN_MODEL} has no heading #no-such-heading"]))


@shared_stories.scenario("Toggle Rules And Violations", "A link to a file not there says so whatever is turned off")
def _(s):
    @s.given("a markdown file links to nowhere/gone.md, a file not there")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(GONE_LINK_NOTE, GONE_LINK_NOTE_TEXT)

    @s.when("the Person views it with Clean Engineering turned off")
    def _(world):
        toggle_clean_engineering(world)
        world.callouts = callouts_of(world, GONE_LINK_NOTE)

    @s.then("the line's callout says nowhere/gone.md is not there")
    def _(world):
        expect([callout["missing"] for callout in world.callouts]).to(equal(["nowhere/gone.md is not there"]))


@shared_stories.scenario("Toggle Rules And Violations", "A read that sends no filter holds every callout")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test")
    def _(world):
        seed_step_story_graph(world)

    @s.when("an agent reads the shared story test, following no guidance selection")
    def _(world):
        world.reached = reached_by_steps(world)

    @s.then("the When's line carries delete and the Then's line carries CHECKOUT_TICKET")
    def _(world):
        expect(world.reached).to(equal({STEP_STORY_WHEN_LINE: ["delete"], STEP_STORY_THEN_LINE: ["CHECKOUT_TICKET"]}))


@shared_stories.scenario("Toggle Rules And Violations", "A callout into a file outside the session's areas shows while its practice is on")
def _(s):
    @s.given("the story map links Delete Ticket to its scenarios file, and checkout-flow's areas hold only the kanban package")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session_of(world).set_area(area="primary_area_of_change", practice="clean_engineering", paths=[KANBAN_AREA])

    @s.when("the Person views the story map with Stories on")
    def _(world):
        world.callouts = shown_callouts_of(world, STORY_MAP)

    @s.then("line 5 carries its callout into Delete Ticket's scenarios file, though the session's areas do not hold that file")
    def _(world):
        expect(world.callouts).to(equal([(STORY_MAP_DELETE_LINE, SCENARIOS)]))


@shared_stories.scenario("Toggle Rules And Violations", "Turning a fidelity's rules off and on again takes its violations out of every pane and back")
def _(s):
    @s.given("the guidance panel shows the rules of the Stories story map and of the Clean Engineering code on, and the Knowledge Graph app marks Delete Ticket with the rules it breaks")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        toggle_rules(world, STORY_MAP_RULES)
        toggle_rules(world, CODE_RULES)
        world.story_map_shown = broken_rules_of(world, STORY_MAP)
        world.code_shown = broken_rules_of(world, TICKET_CODE)

    @s.when("the Person turns the Stories story map's rules off in the guidance panel")
    def _(world):
        toggle_rules(world, STORY_MAP_RULES)
        world.story_map_off = broken_rules_of(world, STORY_MAP)
        world.code_while_off = broken_rules_of(world, TICKET_CODE)

    @s.then("neither the Knowledge Graph app's tree nor the File Explorer's graph list shows a rule of the story map on Delete Ticket, and the Content Viewer shows none on story map")
    def _(world):
        expect(world.story_map_shown).not_to(be_empty)
        expect(world.story_map_off).to(equal([]))

    @s.when("the Person turns the Stories story map's rules on again")
    def _(world):
        toggle_rules(world, STORY_MAP_RULES)
        world.story_map_on = broken_rules_of(world, STORY_MAP)
        world.code_on = broken_rules_of(world, TICKET_CODE)

    @s.then("every pane shows the story map's rules on Delete Ticket again, and the rules of ticket code stayed shown throughout")
    def _(world):
        expect(world.story_map_on).to(equal(world.story_map_shown))
        expect([world.code_while_off, world.code_on]).to(equal([world.code_shown, world.code_shown]))


@shared_stories.scenario("Toggle Rules And Violations", "Turning one rule off leaves the other rules of its fidelity shown")
def _(s):
    @s.given("the guidance panel shows the Stories story map's rules on, listing each of them with a switch of its own")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        selection = toggle_rules(world, STORY_MAP_RULES)
        world.listed = rule_switches_of(selection, STORY_MAP_RULES)
        world.shown = broken_rules_of(world, STORY_MAP)
        world.turned = world.shown[0] if world.shown else NAMED_RULE

    @s.when("the Person turns the rule story-name-captures-system-mechanic off")
    def _(world):
        world.selection_off = toggle_rule(world, world.turned)
        world.shown_off = broken_rules_of(world, STORY_MAP)

    @s.then("no pane shows story-name-captures-system-mechanic on Delete Ticket, while the story map's other rules still show")
    def _(world):
        expect(world.listed).to(contain(NAMED_RULE))
        expect(rule_switches_of(world.selection_off, STORY_MAP_RULES)).not_to(contain(world.turned))
        expect(world.shown_off).to(equal([rule for rule in world.shown if rule != world.turned]))

    @s.when("the Person turns story-name-captures-system-mechanic on again")
    def _(world):
        toggle_rule(world, world.turned)
        world.shown_on = broken_rules_of(world, STORY_MAP)

    @s.then("every pane shows it on Delete Ticket again")
    def _(world):
        expect(world.shown_on).to(equal(world.shown))


@shared_stories.scenario("Toggle Rules And Violations", "Cross-file adds the rules that compare files, and a file opens with them at once")
def _(s):
    @s.given("the guidance panel shows the Clean Engineering code's rules on and Cross-file off, so ticket code shows only the rules its own read finds")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        toggle_rules(world, CODE_RULES)
        world.own = broken_rules_of(world, TICKET_CODE)

    @s.when("the Person turns Cross-file on in the guidance panel")
    def _(world):
        world.selection = session_of(world).toggle_guidance(part="cross_file", name="")
        world.with_cross_file = broken_rules_of(world, TICKET_CODE, cross_file=True)

    @s.then("ticket code shows, beside its own broken rules, those only the rules that compare files find, such as operation-has-a-proving-test on Ticket.activate")
    def _(world):
        expect([world.data_of(world.selection)["is_cross_file"], world.with_cross_file]).to(equal([True, sorted({*world.own, CROSS_FILE_RULE})]))

    @s.when("the Person opens board code with Cross-file on while the read of every file it begins is still under way")
    def _(world):
        # The graph's reads held while board code opens, so the read of every file its Cross-file starts waits under way,
        # as it does on a working copy far larger than this one, whatever the read the ticket code began has done by now.
        reads = session_of(world).graph.reads
        with reads.taken():
            started = time.perf_counter()
            world.board = world.data_of(session_of(world).file(path=BOARD_CODE, rules=True, cross_file=True, follows_selection=True))
            world.board_seconds = time.perf_counter() - started
        reads.every_file_read.wait()
        world.board_own = broken_rules_of(world, BOARD_CODE)

    @s.then("board code shows its text and its broken rules in one read, under a second, without waiting for that read of every file, and says the read is under way")
    def _(world):
        shown = sorted({violation["violation"]["rule"] for violation in world.board["violations"]})
        under_way = EVERY_FILE_UNDER_WAY in world.board["files_left"]
        expect([world.board["text"], shown, world.board_seconds < OPENS_WITHIN_SECONDS, under_way]).to(equal([BOARD_TEXT, world.board_own, True, True]))


@shared_stories.scenario("Toggle Rules And Violations", "Turn Rules off so no rule is read or counted")
def _(s):
    @s.given("the guidance panel shows Rules on and each practice's count of violations")
    def _(world):
        raise NotImplementedError

    @s.when("the Person turns Rules off in the guidance panel")
    def _(world):
        raise NotImplementedError

    @s.then("the session keeps Rules off, every practice's count shows 0, and no pane reads a file with its rules or shows a broken rule on a node")
    def _(world):
        raise NotImplementedError

    @s.when("the Person turns Rules on again")
    def _(world):
        raise NotImplementedError

    @s.then("the counts and the broken rules show as before")
    def _(world):
        raise NotImplementedError
