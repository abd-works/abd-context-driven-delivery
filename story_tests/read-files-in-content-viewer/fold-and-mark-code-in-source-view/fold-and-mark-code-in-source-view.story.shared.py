"""Fold And Mark Code In Source View: the shared scenarios the Python tiers replay.

Scenarios: story_tests/review-generated-work-in-file-viewer/review-files-in-files-app/review_files_in_files_app_story.test.md.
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
"""

from __future__ import annotations

import json

from expects import equal, expect

from harness.graph.saved_graph import GRAPH_FILE_NAME
from space.kanban.session_board_examples import (
    ORDER_CLASS_LINES,
    ORDER_GRAPH,
    ORDER_RULE,
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    ORDER_FILE,
    ORDER_CLASS_TEXT,
    README_TEXT,
    seed_checkout_flow,
)
from space.kanban.story_test import SharedStories

shared_stories = SharedStories("Fold And Mark Code In Source View")

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Interaction: the words a person changes a comment to.
README = "README.md"
README_TEXT = "# Checkout\n\n## Place an order\nPick the books.\n\n## Pay\n\n```\n# not a heading\n```\nCard or invoice.\n"


@shared_stories.scenario("Fold Classes And Operations", "Fold the file's class, its operations and their blocks")  # id:st-xxle47 id:sc-fli8vc
def _(s):
    @s.given("checkout-flow's session holds order.py")
    def _(world):
        seed_checkout_flow(world)

    @s.and_("checkout-flow's graph places the class Order on lines 5 to 41 of order.py, and its operation place on lines 12 to 14")
    def _(world):
        world.project.seed_session_file(CHECKOUT_FLOW, GRAPH_FILE_NAME, json.dumps(ORDER_GRAPH))

    @s.when("the Person views order.py with Rules turned on")
    def _(world):
        world.opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE, rules=True))

    @s.then("the viewer offers a fold of Order over lines 5 to 41, and a fold of place over lines 12 to 14")
    def _(world):
        folds = [(fold["name"], fold["kind"], fold["range"]["start_line"], fold["range"]["end_line"]) for fold in world.opened["folds"]]
        expect(folds).to(equal([("Order", "class", *ORDER_CLASS_LINES), ("place", "block", 12, 14)]))


# Seed: a markdown file whose # Checkout, on line 1, holds ## Place an order on line 3 and ## Pay on line 6, and whose
# code block on lines 8 to 10 holds a line that reads as a heading.
@shared_stories.scenario("Fold Classes And Operations", "Fold a markdown file by its headings")  # id:st-xxle47 id:sc-i0ex9q
def _(s):
    @s.given("checkout-flow's session holds README.md, whose # Checkout holds ## Place an order and ## Pay")
    def _(world):
        seed_checkout_flow(world)
        world.project.seed_file(README, README_TEXT)

    @s.when("the Person views README.md")
    def _(world):
        opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file(path=README, folds=True))
        world.sections = [(fold["name"], fold["range"]["start_line"], fold["range"]["end_line"]) for fold in opened["folds"] if fold["kind"] == "section"]

    @s.then("the source view offers a fold of each heading over its section, # Checkout over both of the others")
    def _(world):
        expect(world.sections).to(equal([("checkout", 1, 11), ("place-an-order", 3, 4), ("pay", 6, 11)]))

    @s.but_("a heading inside a code block folds nothing")
    def _(world):
        expect([name for name, _start, _end in world.sections if name == "not-a-heading"]).to(equal([]))


@shared_stories.scenario("Fold Classes And Operations", "Fold the file with Folds on and Rules off")  # id:st-xxle47 id:sc-n1l149
def _(s):
    @s.given("checkout-flow's session holds order.py")
    def _(world):
        seed_checkout_flow(world)

    @s.and_("checkout-flow's graph places the class Order on lines 5 to 41 of order.py, and found vocabulary-traces-to-source broken on lines 12 to 14")
    def _(world):
        world.project.seed_file(ORDER_FILE, ORDER_CLASS_TEXT)
        world.project.seed_session_file(CHECKOUT_FLOW, GRAPH_FILE_NAME, json.dumps(ORDER_GRAPH))

    @s.when("the Person views order.py with Folds on and Rules off")
    def _(world):
        world.opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE, folds=True))

    @s.then("the viewer offers a fold of Order over lines 5 to 41, and a fold of place over lines 12 to 14")
    def _(world):
        folds = [(fold["name"], fold["kind"], fold["range"]["start_line"], fold["range"]["end_line"]) for fold in world.opened["folds"]]
        expect(folds).to(equal([("Order", "class", *ORDER_CLASS_LINES), ("place", "block", 12, 14)]))

    @s.and_("it marks no broken rule")
    def _(world):
        expect(world.opened["violations"]).to(equal([]))


@shared_stories.scenario("Mark Lines A Broken Rule Names", "Mark the lines a broken rule names")  # id:st-821nrl id:sc-7dgnzu
def _(s):
    @s.given("checkout-flow's session holds order.py")
    def _(world):
        seed_checkout_flow(world)

    @s.and_("checkout-flow's graph found vocabulary-traces-to-source broken on lines 12 to 14 of order.py")
    def _(world):
        world.project.seed_session_file(CHECKOUT_FLOW, GRAPH_FILE_NAME, json.dumps(ORDER_GRAPH))

    @s.when("the Person views order.py with Rules turned on")
    def _(world):
        world.opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE, rules=True))

    @s.then("the viewer marks lines 12 to 14 with vocabulary-traces-to-source: EmptyCartError should say which cart and why")
    def _(world):
        marked = [(found["violation"]["rule"], found["violation"]["message"], found["range"]["start_line"], found["range"]["end_line"]) for found in world.opened["violations"]]
        expect(marked).to(equal([(*ORDER_RULE, 12, 14)]))


# --- Save Edited File ---------------------------------------------------------------------------------------------


@shared_stories.scenario("Mark Lines A Broken Rule Names", "Browse a file with Rules off")  # id:st-821nrl id:sc-96be6b
def _(s):
    @s.given("checkout-flow's session holds order.py")
    def _(world):
        seed_checkout_flow(world)

    @s.and_("checkout-flow's graph found vocabulary-traces-to-source broken on lines 12 to 14 of order.py")
    def _(world):
        world.project.seed_session_file(CHECKOUT_FLOW, GRAPH_FILE_NAME, json.dumps(ORDER_GRAPH))

    @s.when("the Person views order.py with Rules off")
    def _(world):
        world.opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE))

    @s.then("the source view shows order.py with no folds and no broken rules")
    def _(world):
        expect([world.opened["folds"], world.opened["violations"]]).to(equal([[], []]))
