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
from space.kanban.graph_view_examples import LISTED, TICKET_CODE, TICKET_TEXT, seed_checkout_flow_with_graph_files, session_of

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


@shared_stories.scenario("Count Violations", "The guidance panel counts each fidelity's violations from the live graph")
def _(s):
    @s.given("checkout-flow's live graph holds 2 violations of the Stories story map's rules and 1 of the Clean Engineering code's, an unnamed number in Ticket.activate, and no validate has run on it")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(TICKET_CODE, TICKET_WITH_UNNAMED_NUMBER)
        session_of(world).graph_trees(paths=LISTED)
        for path in LISTED:
            world.data_of(session_of(world).file(path=path, rules=True))

    @s.when("the Person opens checkout-flow in the guidance panel")
    def _(world):
        world.selection = world.data_of(session_of(world).guidance_selection())

    @s.then("the Stories story map's rules show a count of 2 and the Clean Engineering code's a count of 1, the same counts as the chat bar's dots")
    def _(world):
        counts = counts_of(world.selection)
        expect({key: counts.get(key) for key in COUNTS_NAMED}).to(equal(COUNTS_NAMED))
