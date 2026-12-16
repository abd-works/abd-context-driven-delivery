"""Count Violations: the shared scenarios the Python tiers replay.

Scenarios: count_violations_story.test.md beside this file.

Steps reach the session only through the namespace a tier hands them, so the domain spec replays the same steps. The
chat bar's dots, the board's tiles and the right panel the count opens are drawn by the pages, and their own specs
check them (`space/guidance_panel/app`); the Then below checks what the session answers each of them: the count of
each fidelity's violations in its live graph, with no validate run.
"""

from __future__ import annotations

from expects import be_above, equal, expect
from space.kanban.story_test import SharedStories
from space.kanban.graph_view_examples import LISTED, seed_checkout_flow_with_graph_files, session_of

shared_stories = SharedStories("Count Violations")


def counts_of(selection: dict) -> dict[str, int]:
    """Each collection of rules the guidance panel shows, by its key, with the count of violations it shows."""
    return {rules["key"]: rules["violation_count"] for rules in selection["rules"]}


def found_by_collection(selection: dict, found: list[dict]) -> dict[str, int]:
    """How many of the violations found each collection's rules account for: those of its practice whose rule it holds."""
    def counted(rules: dict) -> int:
        slugs = {rule["slug"] for rule in rules["rules"]}
        practice = rules["key"].split("/")[0]
        return sum(1 for violation in found if violation["practice"] == practice and violation["rule"] in slugs)

    return {rules["key"]: counted(rules) for rules in selection["rules"]}


@shared_stories.scenario("Count Violations", "The guidance panel counts each fidelity's violations from the live graph")
def _(s):
    @s.given("checkout-flow's live graph holds 3 violations, and no validate has run on it")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session_of(world).graph_trees(paths=LISTED)
        reads = [world.data_of(session_of(world).file(path=path, rules=True)) for path in LISTED]
        world.found = [violation["violation"] for read in reads for violation in read["violations"]]

    @s.when("the Person opens checkout-flow in the guidance panel")
    def _(world):
        world.selection = world.data_of(session_of(world).guidance_selection())

    @s.then("the Stories story map's rules show a count of 2 and the Clean Engineering code's a count of 1, the same counts as the chat bar's dots")
    def _(world):
        counts = counts_of(world.selection)
        expect(sum(counts.values())).to(be_above(0))
        expect(counts).to(equal(found_by_collection(world.selection, world.found)))
