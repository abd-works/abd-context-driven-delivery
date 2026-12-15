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

Covered by the Files app's own specs (`space/guidance_panel/app/shared/files/files-graph.spec.ts`), not here, because only the page
shows them: the file bar's Graph button, each tree drawn collapsed, the open file kept open, switching back to the files,
the practice toggles and the chat bar's dots narrowing the graph, files opening below the first, folds opening around the
selected nodes, and the page scrolling to them. The Thens below check what the session answers the page for each: the
practice trees of the files listed, and the lines a selected node covers in each file.
"""

from __future__ import annotations

from expects import equal, expect
from space.kanban.story_test import SharedStories
from space.kanban.graph_view_examples import (
    STORY_MAP,
    SCENARIOS,
    SCENARIOS_GIVEN_LINE,
    SCENARIOS_THEN_LINE,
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


# Seed: a note at the project's top that links to a file not there.
GONE_LINK_NOTE = "gone-link.md"


GONE_LINK_NOTE_TEXT = "See [what was here](nowhere/gone.md).\n"


# Interaction: the files the page lists with Clean Engineering turned off, and with it on.
STORIES_LISTED = [STORY_MAP, SCENARIOS]


STORIES_AND_CODE_LISTED = [STORY_MAP, SCENARIOS, TICKET_CODE, KANBAN_MODEL]


STEP_STORY_THEN_LINE = 17


def shown_callouts_of(world, path: str, paths: list[str] | None) -> list[tuple[int, str]]:
    """Each callout session.file answers for path with the files at paths listed: its line and the file it opens."""
    found = world.data_of(session_of(world).file(path=path, paths=paths))["callouts"]
    return [(callout["line"], callout["section"]["path"]) for callout in found]


def reached_by_steps(world, paths: list[str] | None = STEP_LISTED, node_filter: dict | None = None) -> dict[int, list[str]]:
    """What each step of Delete Ticket's shared story test carries, by the step's line, as session.file answers it for
    the files at paths and node_filter: the names it invokes, then those it observes."""
    steps = world.data_of(session_of(world).file(path=STEP_STORY, rules=True, paths=paths, node_filter=node_filter))["steps"]
    return {step["line"]: [callout["target"]["node"]["name"] for callout in step["callouts"]] for step in steps}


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
        world.turned_off = shown_callouts_of(world, SCENARIOS, STORIES_LISTED)
        world.turned_on = shown_callouts_of(world, SCENARIOS, STORIES_AND_CODE_LISTED)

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

    @s.when("the Person views notes/reading.md with every practice turned off, so no file is listed")
    def _(world):
        world.callouts = shown_callouts_of(world, READING_NOTE, [])

    @s.then("line 1 carries its callout into notes/plain.md")
    def _(world):
        expect(world.callouts).to(equal([(1, PLAIN_NOTE)]))


@shared_stories.scenario("Toggle Rules And Violations", "A link to a heading not there, in a file left out, says nothing")
def _(s):
    @s.given("a markdown file of no practice links to a heading the kanban's class model does not have")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(MISLINKED_NOTE, MISLINKED_NOTE_TEXT)

    @s.when("the Person views it with Clean Engineering turned off, then with the class model listed")
    def _(world):
        session = session_of(world)
        world.turned_off = world.data_of(session.file(path=MISLINKED_NOTE, paths=STORIES_LISTED))["callouts"]
        world.listed = world.data_of(session.file(path=MISLINKED_NOTE, paths=STORIES_AND_CODE_LISTED))["callouts"]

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

    @s.when("the Person views it with every practice turned off, so no file is listed")
    def _(world):
        world.callouts = world.data_of(session_of(world).file(path=GONE_LINK_NOTE, paths=[]))["callouts"]

    @s.then("the line's callout says nowhere/gone.md is not there")
    def _(world):
        expect([callout["missing"] for callout in world.callouts]).to(equal(["nowhere/gone.md is not there"]))


@shared_stories.scenario("Toggle Rules And Violations", "A read that sends no filter holds every callout")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test")
    def _(world):
        seed_step_story_graph(world)

    @s.when("an agent reads the shared story test, sending no files listed and no node filter")
    def _(world):
        world.reached = reached_by_steps(world, paths=None)

    @s.then("the When's line carries delete and the Then's line carries CHECKOUT_TICKET")
    def _(world):
        expect(world.reached).to(equal({STEP_STORY_WHEN_LINE: ["delete"], STEP_STORY_THEN_LINE: ["CHECKOUT_TICKET"]}))
