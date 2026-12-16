"""Count Violations: the shared scenarios the Python tiers replay.

Scenarios: count_violations_story.test.md beside this file.

Steps reach the session only through the namespace a tier hands them, so the domain spec replays the same steps. The
chat bar's dots, the board's tiles and the right panel the count opens are drawn by the pages, and their own specs
check them (`space/guidance_panel/app`); the Then below checks what the session answers each of them: the count of
each fidelity's violations in its live graph, with no validate run.
"""

from __future__ import annotations

from expects import equal, expect
from space.kanban.story_test import SharedStories
from space.kanban.board_tools_examples import ticket_of, violation_counts_of
from space.kanban.graph_view_examples import CHECKOUT_FLOW, LISTED, STORY_MAP, STORY_MAP_TEXT, TICKET_CODE, TICKET_TEXT, seed_checkout_flow_with_graph_files, session_of
from space.kanban.session_board_examples import BILLING_REPORT

shared_stories = SharedStories("Count Violations")


def counts_of(selection: dict) -> dict[str, int]:
    """Each collection of rules the guidance panel shows, by its key, with the count of violations it shows."""
    return {rules["key"]: rules["violation_count"] for rules in selection["rules"]}


# The counts the scenario's Examples name, checkout-flow violation counts: each fidelity's collection of rules, by the
# key the guidance panel shows it under, with the violations of checkout-flow it counts.
COUNTS_NAMED = {"stories/story_map": 2, "clean_engineering/code": 1}


# Seed: ticket code whose Ticket.activate adds a number it does not name, the one violation of the Clean Engineering
# code's rules (provide-meaningful-context); the story map's two are its epics' single children (child-count-fits-layer).
TICKET_WITH_UNNAMED_NUMBER = TICKET_TEXT.replace("    def activate(self) -> None:\n        return None\n", "    def activate(self) -> int:\n        return self.opened_at + 86400\n")


def seed_counted(world) -> None:
    """Seed: checkout-flow with its graph files and the unnamed number in Ticket.activate, its graph read for the files
    the guidance page lists and each of them read with its own rules, as the Files app reads an open file: the live graph
    then holds the story map's 2 violations and the code's 1, with no validate run."""
    seed_checkout_flow_with_graph_files(world)
    world.project.seed_file(TICKET_CODE, TICKET_WITH_UNNAMED_NUMBER)
    session_of(world).graph_trees(paths=LISTED)
    for path in LISTED:
        world.data_of(session_of(world).file(path=path, rules=True))


def dots_of(world, ticket: str) -> dict[str, int]:
    """The red number on each fidelity dot the chat bar draws for ticket, by the fidelity's slug: each fidelity's
    progress with a violation count above none, as the chat bar reads it (*FidelityProgress.violation_count*)."""
    progress = world.Ticket.load(ticket).work.progress
    return {each.fidelity.slug: each.violation_count for each in progress if each.violation_count}


def named_of(counts: dict[str, int]) -> dict[str, int | None]:
    """counts kept to the fidelities checkout-flow violation counts names."""
    return {slug: counts.get(slug) for slug in DOTS_NAMED}


# The counts of checkout-flow violation counts as the chat bar's dots and the board's tiles name each fidelity, by slug.
DOTS_NAMED = {"stories-story-map": 2, "clean-engineering-code": 1}
STORY_MAP_DOT = "stories-story-map"


@shared_stories.scenario("Count Violations", "The guidance panel counts each fidelity's violations from the live graph")
def _(s):
    @s.given("checkout-flow's live graph holds 2 violations of the Stories story map's rules and 1 of the Clean Engineering code's, an unnamed number in Ticket.activate, and no validate has run on it")
    def _(world):
        seed_counted(world)

    @s.when("the Person opens checkout-flow in the guidance panel")
    def _(world):
        world.selection = world.data_of(session_of(world).guidance_selection())

    @s.then("the Stories story map's rules show a count of 2 and the Clean Engineering code's a count of 1, the same counts as the chat bar's dots")
    def _(world):
        counts = counts_of(world.selection)
        expect({key: counts.get(key) for key in COUNTS_NAMED}).to(equal(COUNTS_NAMED))


@shared_stories.scenario("Count Violations", "Each fidelity dot counts its violations from the live graph")
def _(s):
    @s.given("checkout-flow's live graph holds 3 violations")
    def _(world):
        seed_counted(world)

    @s.when("the chat bar reads checkout-flow's session")
    def _(world):
        world.dots = dots_of(world, CHECKOUT_FLOW.name)

    @s.then("the Stories story map dot shows 2 and the Clean Engineering code dot 1")
    def _(world):
        expect(named_of(world.dots)).to(equal(DOTS_NAMED))


@shared_stories.scenario("Count Violations", "A file read again updates the dots without a validate")
def _(s):
    @s.given("the Stories story map dot shows 2")
    def _(world):
        seed_counted(world)
        world.before = dots_of(world, CHECKOUT_FLOW.name).get(STORY_MAP_DOT)

    @s.but_("no validate has run since")
    def _(world):
        world.reports = list((world.project.root / ".sessions" / CHECKOUT_FLOW.name).glob("validation-reports/*.md"))

    @s.when("the Files app reads story-map.md again, after Remove Tickets gained a second story, so it no longer holds a single child")
    def _(world):
        world.project.seed_file(STORY_MAP, STORY_MAP_TEXT + "        (S) Person --> Restore Ticket\n")
        world.data_of(session_of(world).file(path=STORY_MAP, rules=True))

    @s.then("the Stories story map dot shows 1")
    def _(world):
        expect((world.before, world.reports, dots_of(world, CHECKOUT_FLOW.name).get(STORY_MAP_DOT))).to(equal((2, [], 1)))


@shared_stories.scenario("Count Violations", "A session not generated yet shows no counts")
def _(s):
    @s.given("billing-report is the active ticket")
    def _(world):
        seed_counted(world)
        world.project.seed_session(BILLING_REPORT)

    @s.but_("no change has been generated for billing-report")
    def _(world):
        pass

    @s.when("the chat bar reads billing-report's session")
    def _(world):
        world.dots = dots_of(world, BILLING_REPORT.name)

    @s.then("billing-report's dots show no counts")
    def _(world):
        expect(world.dots).to(equal({}))


@shared_stories.scenario("Count Violations", "Each tile counts its fidelity's violations from the live graph")
def _(s):
    # examples: example-1, example-2
    # outline-examples: {"example-1": {"fidelity": "Stories story map", "count": "2"}, "example-2": {"fidelity": "Clean Engineering code", "count": "1"}}
    @s.given("checkout-flow's live graph holds 3 violations")
    def _(world):
        seed_counted(world)

    @s.when("the board shows checkout-flow's ${fidelity} tile")
    def _(world):
        world.tiles = violation_counts_of(ticket_of(world.data_of(world.Board.load().show()), CHECKOUT_FLOW.name))

    @s.then("the tile shows ${count} violations")
    def _(world):
        expect(named_of(world.tiles)).to(equal(DOTS_NAMED))
