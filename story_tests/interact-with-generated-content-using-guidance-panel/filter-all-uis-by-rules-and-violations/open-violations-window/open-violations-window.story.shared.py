"""Open Violations Window: the shared scenarios the Python tiers replay.

Scenarios: open_violations_window_story.test.md beside this file.

The validate scenarios run in a real browser (open-violations-window.story.ui_e2e_spec.py). The right panel a count opens
is drawn by the page (*RightPanel*, *RightPanelView*), and its spec checks where it opens and that closing it gives the
panes the whole width (`space/guidance_panel/app/right-panel.spec.ts`); the steps below check what the session answers
the panel for each file the page lists for the fidelity, which is what the panel lists, and that it is what the count
counted.
"""

from __future__ import annotations

from expects import equal, expect
from space.kanban.story_test import SharedStories
from space.kanban.graph_view_examples import LISTED, STORY_MAP, seed_checkout_flow_with_graph_files, session_of

shared_stories = SharedStories("Open Violations Window")

STORY_MAP_RULES = "stories/story_map"
# The story map's two violations in checkout-flow: its two epics that each hold a single child, on their heading lines.
STORY_MAP_LISTED = [("child-count-fits-layer", STORY_MAP, 3), ("child-count-fits-layer", STORY_MAP, 4)]


def story_map_rules(world) -> set[str]:
    """The rules of the collection the count counts, by slug, as the guidance panel shows them."""
    selection = world.data_of(session_of(world).guidance_selection())
    collection = next(rules for rules in selection["rules"] if rules["key"] == STORY_MAP_RULES)
    return {rule["slug"] for rule in collection["rules"]}, collection["violation_count"]


@shared_stories.scenario("Open Violations Window", "A fidelity's count opens its violations in the right panel")
def _(s):
    @s.given("the guidance panel shows a count of 2 on the Stories story map's rules, for Manage Tickets and Remove Tickets, each an epic with a single child")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session_of(world).graph_trees(paths=LISTED)
        for path in LISTED:
            world.data_of(session_of(world).file(path=path, rules=True))
        world.slugs, world.count = story_map_rules(world)

    @s.when("the Person opens the story map's violations from that count")
    def _(world):
        read = world.data_of(session_of(world).file(path=STORY_MAP, rules=True))
        world.listed = sorted((each["violation"]["rule"], STORY_MAP, each["range"]["start_line"]) for each in read["violations"] if each["violation"]["rule"] in world.slugs)

    @s.then("the right panel opens at the right of the panes, the whole height under the guidance panel, listing the story map's two violations with their rule, file and lines, and the panes share the width it leaves")
    def _(world):
        expect((world.count, world.listed)).to(equal((len(STORY_MAP_LISTED), STORY_MAP_LISTED)))

    @s.when("the Person closes the right panel")
    def _(world):
        world.closed_count = story_map_rules(world)[1]

    @s.then("the panes take the whole width again")
    def _(world):
        expect(world.closed_count).to(equal(world.count))
