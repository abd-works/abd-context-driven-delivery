"""Show Only Chosen Stages And Fidelities In Every Open UI: the shared scenarios the Python tiers replay.

Scenarios: show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/explore-graph-in-files-app/explore-graph-in-files-app.story.shared.py, whose notes follow.

Explore Graph In Files App: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/
explore_graph_in_files_app_story.test.md. Map: .context/story-map.md, (E) Explore Graph In Files App.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd
tools spec replay the same steps. Only the scenarios built so far are here: Expand Practice Tree In Files App, Follow
Relationships Under Node In Files App, Filter Graph By Node Type And Connector In Files App, Apply Pattern Overlays In
Files App and Open Calls Across Files In Files App. Covered by the Files app's own specs (`harness/files_app/app/files/files-graph.spec.ts`),
not here, because only the page shows them: each node's kind mark, the load steps while the graph reads, and a call
opened in place in the source view. The Thens below check what the session answers the page for each.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/review-files-in-files-app/review-files-in-files-app.story.shared.py, whose notes follow.

Review Files In Files App: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md.
Realizations: .context/review-work-in-board-files-scenario-realization.md, written for the board's files
panel when these scenarios lived there; the session operations they name are the ones the Files app calls.
Map: .context/story-map.md, (E) Review Generated Work In File Viewer. Moved here from
space/kanban/review-files-in-viewer.story.shared.py on 2026-11-14, when the Files app became the one place files are viewed.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`, `world.Chat`), so the domain spec
and the cdd tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the Files app's own specs (`harness/files_app/app/files/*.spec.ts`), not here, because only the page shows them: the source
view drawing Python, a comment marker beside a line, opening a comment from its marker, a toast, the practice toggles,
and the page showing a file again once its comment is processed. The Thens below check what the session answers for
each: the file's text and language, the comments and their state, and the chat's queue.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/switch-files-app-between-files-and-graph/switch-files-app-between-files-and-graph.story.shared.py, whose notes follow.

Switch Files App Between Files And Graph: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/
switch_files_app_between_files_and_graph_story.test.md and, for what a selected node opens, story_tests/
review-generated-work-in-file-viewer/open-graph-nodes-in-files-app/open_graph_nodes_in_files_app_story.test.md.
Map: .context/story-map.md, (E) Switch Files App Between Files And Graph and (E) Open Graph Nodes In Files App.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd
tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the Files app's own specs (`harness/files_app/app/files/files-graph.spec.ts`), not here, because only the page
shows them: the file bar's Graph button, each tree drawn collapsed, the open file kept open, switching back to the files,
the practice toggles and the chat bar's dots narrowing the graph, files opening below the first, folds opening around the
selected nodes, and the page scrolling to them. The Thens below check what the session answers the page for each: the
practice trees of the files listed, and the lines a selected node covers in each file.
"""

from __future__ import annotations

from expects import equal, expect, contain
from space.kanban.story_test import SharedStories
from space.kanban.graph_view_examples import (
    LISTED,
    STORY_MAP,
    TICKET_CODE,
    seed_checkout_flow_with_graph_files,
    session_of,
    opened_entries,
)
from space.kanban.graph_view_rule_examples import NO_NODE_FILTER, OPERATIONS, OPERATIONS_ON_INVOKES, names_read_from
from space.kanban.session_board_examples import (
    CHECKOUT_CHAT,
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    CHECKOUT_FLOW_WITHOUT_DDD,
    seed_connected_chat,
)
from harness.graph.spec_support import node_sent

shared_stories = SharedStories("Show Only Chosen Stages And Fidelities In Every Open UI")


# --- Moved from explore-graph-in-files-app.story.shared.py --------------------------------------------------------


TICKET_LISTED = [STORY_MAP, TICKET_CODE]


# Seed: the Files app listing ticket.py but not board.py.
@shared_stories.scenario("Show Only Chosen Stages And Fidelities In Every Open UI", "Choosing a node type keeps only those nodes")
def _(s):
    @s.given("the Files app shows checkout-flow's graph with Clean Engineering on")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person filters the graph to operations")
    def _(world):
        world.operations = names_read_from(world, "Operation", LISTED, OPERATIONS)
        world.parameters = names_read_from(world, "Parameter", LISTED, OPERATIONS)
        world.choices = world.data_of(session_of(world).graph_filter_choices(practices=[], node_types=OPERATIONS["types"]))

    @s.then("the Clean Engineering tree holds Ticket.activate, Ticket.close, Ticket.delete and Board.reread")
    def _(world):
        expect((world.operations, world.parameters)).to(equal(({"activate", "close", "delete", "reread"}, set())))

    # The session's graph holds the whole working copy, so the steps of checkout-flow's story tests invoke Ticket.delete
    # even though the page lists none of them: operations carry invokedBy, and a step's invokes edge reaches them.
    @s.then("the connectors and rules offered narrow to the ones operations carry")
    def _(world):
        operation_rules = [rule for rule in world.choices["rules"] if rule.split(".")[-2] == "Operation"]
        expect((world.choices["relationships"], operation_rules == world.choices["rules"])).to(equal((["invokes", "owns", "hasParameter", "invokedBy", "returns"], True)))


@shared_stories.scenario("Show Only Chosen Stages And Fidelities In Every Open UI", "Choosing a connector keeps the nodes on that edge")
def _(s):
    @s.given("the Files app shows checkout-flow's graph filtered to operations")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person filters the graph to the invokes connector")
    def _(world):
        world.operations = names_read_from(world, "Operation", LISTED, OPERATIONS_ON_INVOKES)

    @s.then("the tree holds Ticket.delete and Board.reread, but not Ticket.activate or Ticket.close")
    def _(world):
        expect(world.operations).to(equal({"delete", "reread"}))


@shared_stories.scenario("Show Only Chosen Stages And Fidelities In Every Open UI", "A node filter narrows only the files listed")
def _(s):
    @s.given("the Files app lists ticket.py but not board.py")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person filters the graph to operations")
    def _(world):
        world.operations = names_read_from(world, "Operation", TICKET_LISTED, OPERATIONS)

    @s.then("the Clean Engineering tree holds Ticket.activate, Ticket.close and Ticket.delete, but not Board.reread")
    def _(world):
        expect(world.operations).to(equal({"activate", "close", "delete"}))


@shared_stories.scenario("Show Only Chosen Stages And Fidelities In Every Open UI", "Changing the file list keeps the node filter")
def _(s):
    @s.given("the graph is filtered to operations and the Files app lists ticket.py alone")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        names_read_from(world, "Operation", TICKET_LISTED, OPERATIONS)

    @s.when("the Person lists board.py too")
    def _(world):
        world.operations = names_read_from(world, "Operation", LISTED, OPERATIONS)
        world.parameters = names_read_from(world, "Parameter", LISTED, OPERATIONS)

    @s.then("Board.reread joins the Clean Engineering tree, and the graph stays filtered to operations")
    def _(world):
        expect((world.operations, world.parameters)).to(equal(({"activate", "close", "delete", "reread"}, set())))


@shared_stories.scenario("Show Only Chosen Stages And Fidelities In Every Open UI", "None clears a filter list")
def _(s):
    @s.given("the graph is filtered to operations")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        names_read_from(world, "Operation", LISTED, OPERATIONS)

    @s.when("the Person clears the node types with None")
    def _(world):
        world.classes = names_read_from(world, "OoadClass", LISTED, NO_NODE_FILTER)
        world.parameters = names_read_from(world, "Parameter", LISTED, NO_NODE_FILTER)

    @s.then("the graph view holds every node of the files listed again")
    def _(world):
        expect((world.classes, world.parameters)).to(equal(({"Ticket", "Board"}, {"board"})))


# --- Moved from review-files-in-files-app.story.shared.py ---------------------------------------------------------


CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT


# Interaction: the words a person changes a comment to.
@shared_stories.scenario("Show Only Chosen Stages And Fidelities In Every Open UI", "Turn a practice on to show its files")
def _(s):
    @s.given("the Files app shows the DDD toggle as an outline")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW_WITHOUT_DDD)
        world.selection = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())

    @s.when("the Person turns DDD on")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.toggle_guidance(part="practice", name="ddd")

    @s.then("checkout-flow's session works on DDD, saved in its session.json")
    def _(world):
        saved = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())
        expect([practice["key"] for practice in saved["practices"] if practice["is_selected"]]).to(contain("stories", "ddd"))


@shared_stories.scenario("Show Only Chosen Stages And Fidelities In Every Open UI", "Turn a practice off to hide its files")
def _(s):
    @s.given("the Files app shows the Stories toggle filled")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW_WITHOUT_DDD)
        world.selection = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())

    @s.when("the Person turns Stories off")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.toggle_guidance(part="practice", name="stories")

    @s.then("checkout-flow's session no longer works on Stories")
    def _(world):
        saved = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())
        expect([practice["key"] for practice in saved["practices"] if practice["is_selected"]]).not_to(contain("stories"))


@shared_stories.scenario("Show Only Chosen Stages And Fidelities In Every Open UI", "Show a practice turned on in the Files app on the chat bar")
def _(s):
    @s.given("the Files app was opened from checkout-chat, which has checked in")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW_WITHOUT_DDD)
        seed_connected_chat(world)
        world.drawn = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection())

    @s.when("the Person turns DDD on in the Files app")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.toggle_guidance(part="practice", name="ddd")

    @s.then("checkout-chat's chat bar, waiting on session.guidance_selection_after, shows ddd-bounded-context's dot")
    def _(world):
        heard = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.guidance_selection_after(version=world.drawn["version"]))
        expect(("ddd-bounded-context" in world.drawn["fidelities"], "ddd-bounded-context" in heard["fidelities"])).to(equal((False, True)))

    @s.then("no refresh message is sent to checkout-chat")
    def _(world):
        sent = world.data_of(world.Chat.load(CHECKOUT_CHAT).messages())
        expect([message["kind"] for message in sent]).not_to(contain("refresh"))


# --- Moved from switch-files-app-between-files-and-graph.story.shared.py ------------------------------------------


def names_in(world, paths: list[str]) -> list[str]:
    """Every node's name in the trees answered for paths, each branch opened as the page opens it."""
    return [node_sent(entry)["name"] for entry, _above in opened_entries(world, paths)]


@shared_stories.scenario("Show Only Chosen Stages And Fidelities In Every Open UI", "The Changed button keeps only the nodes of changed files")
def _(s):
    @s.given("the Files app shows checkout-flow's graph with Clean Engineering on")
    def _(world):
        seed_checkout_flow_with_graph_files(world)

    @s.when("the Person narrows the files to those the branch changed, so the file bar lists only ticket.py of the code")
    def _(world):
        world.names = names_in(world, [TICKET_CODE])

    @s.then("the Clean Engineering tree holds Ticket and its operations, but not Board")
    def _(world):
        expect(("Ticket" in world.names, "activate" in world.names, "Board" in world.names)).to(equal((True, True, False)))
