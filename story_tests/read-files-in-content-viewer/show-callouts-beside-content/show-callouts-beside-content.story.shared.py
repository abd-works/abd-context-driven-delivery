"""Show Callouts Beside Content: the shared scenarios the Python tiers replay.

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
    STEP_LISTED,
    STEP_STORY,
    STEP_STORY_WHEN_LINE,
    TICKET_EXAMPLES,
    seed_checkout_flow_with_graph_files,
    session_of,
)

shared_stories = SharedStories("Show Callouts Beside Content")

STEP_STORY_THEN_LINE = 17


def reached_by_steps(world, paths: list[str] | None = STEP_LISTED, node_filter: dict | None = None) -> dict[int, list[str]]:
    """What each step of Delete Ticket's shared story test carries, by the step's line, as session.file answers it for
    the files at paths and node_filter: the names it invokes, then those it observes."""
    steps = world.data_of(session_of(world).file(path=STEP_STORY, rules=True, paths=paths, node_filter=node_filter))["steps"]
    return {step["line"]: [callout["target"]["node"]["name"] for callout in step["callouts"]] for step in steps}


def seed_step_story_graph(world) -> None:
    """Seed: checkout-flow's files, and its graph read from Delete Ticket's shared story test and the code it reaches."""
    seed_checkout_flow_with_graph_files(world)
    session_of(world).graph_trees(paths=STEP_LISTED)


@shared_stories.scenario("Filter Step Callouts By Node Filter", "A connector left out of the node filter leaves out what a step reaches by it")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose When invokes Ticket.delete and whose Then observes CHECKOUT_TICKET")
    def _(world):
        seed_step_story_graph(world)

    @s.when("the Person views the shared story test with observes left out of the Knowledge Graph app's connectors, then with invokes left out instead")
    def _(world):
        world.without_observes = reached_by_steps(world, node_filter={"relationships": ["invokes"]})
        world.without_invokes = reached_by_steps(world, node_filter={"relationships": ["observes"]})

    @s.then("with observes left out, the When's line carries delete, and the Then's line carries nothing")
    def _(world):
        expect(world.without_observes).to(equal({STEP_STORY_WHEN_LINE: ["delete"]}))

    @s.then("with invokes left out, the Then's line carries CHECKOUT_TICKET, and the When's line carries nothing")
    def _(world):
        expect(world.without_invokes).to(equal({STEP_STORY_THEN_LINE: ["CHECKOUT_TICKET"]}))


@shared_stories.scenario("Filter Step Callouts By Node Filter", "A node type left out of the node filter leaves out the nodes of that type a step reaches")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose When invokes Ticket.delete, an operation, and whose Then observes CHECKOUT_TICKET, an example")
    def _(world):
        seed_step_story_graph(world)

    @s.when("the Person views the shared story test with the node filter narrowed to operations")
    def _(world):
        world.reached = reached_by_steps(world, node_filter={"types": ["Operation"]})

    @s.then("the When's line carries delete, and the Then's line carries nothing")
    def _(world):
        expect(world.reached).to(equal({STEP_STORY_WHEN_LINE: ["delete"]}))


@shared_stories.scenario("Filter Step Callouts By Node Filter", "A step keeps what it reaches in the files listed with it")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph of Delete Ticket's Python shared story test, whose Then observes CHECKOUT_TICKET in ticket_story_examples.py, the examples file Stories declares")
    def _(world):
        seed_step_story_graph(world)

    @s.when("the Person views the shared story test with the story test and its examples file listed")
    def _(world):
        world.reached = reached_by_steps(world, paths=[STEP_STORY, TICKET_EXAMPLES])

    @s.then("the Then's line carries CHECKOUT_TICKET, and the When's line carries nothing, since ticket.py is Clean Engineering's and is not listed")
    def _(world):
        expect(world.reached).to(equal({STEP_STORY_THEN_LINE: ["CHECKOUT_TICKET"]}))
