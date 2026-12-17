"""Open Violations Window: the shared scenarios the Python tiers replay.

Scenarios: open_violations_window_story.test.md beside this file.

The validate scenarios run in a real browser (open-violations-window.story.ui_e2e_spec.py). The right panel a count opens
is drawn by the page (*RightPanel*, *RightPanelView*), and its spec checks where it opens and that closing it gives the
panes the whole width (`space/guidance_panel/app/right-panel.spec.ts`); the steps below check the report the session
answers the panel (`session.open_report`), which reads each file the session lists for the fidelity in turn, and that it
lists what the count counted.
"""

from __future__ import annotations

from expects import equal, expect
from space.kanban.story_test import SharedStories
from space.kanban.graph_view_examples import LISTED, OLD_MAP, STORY_MAP, seed_checkout_flow_with_graph_files, session_of

shared_stories = SharedStories("Open Violations Window")

STORY_MAP_RULES = "stories/story_map"
# The story map's two violations in checkout-flow: its two epics that each hold a single child, on their heading lines.
STORY_MAP_LISTED = [("child-count-fits-layer", STORY_MAP, 3), ("child-count-fits-layer", STORY_MAP, 4)]
# The older story map's one violation: Run Old Layout, an epic with a single child, on its heading line.
OLD_MAP_LISTED = [("child-count-fits-layer", OLD_MAP, 3)]


def story_map_rules(world) -> set[str]:
    """The rules of the collection the count counts, by slug, as the guidance panel shows them."""
    selection = world.data_of(session_of(world).guidance_selection())
    collection = next(rules for rules in selection["rules"] if rules["key"] == STORY_MAP_RULES)
    return {rule["slug"] for rule in collection["rules"]}, collection["violation_count"]


@shared_stories.scenario("Open Violations Window", "A fidelity's count opens its violations in the right panel")
def _(s):
    @s.given("the guidance panel shows a count of 2 on the Stories story map's rules, for Manage Tickets and Remove Tickets, each an epic with a single child, while an older story map the session also lists, whose Run Old Layout holds a single child, is not read yet")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session_of(world).graph_trees(paths=LISTED)
        for path in LISTED:
            world.data_of(session_of(world).file(path=path, rules=True))
        world.slugs, world.count = story_map_rules(world)

    @s.when("the Person opens the story map's violations from that count")
    def _(world):
        world.report = world.data_of(session_of(world).open_report(practice="stories", fidelity="story_map"))
        world.listed = sorted((each["rule"], each["location"], each["line"]) for each in world.report["violations"])

    @s.then("the right panel opens at the right of the panes, the whole height under the guidance panel, listing the three violations of the story map's rules with their rule, file and lines, the older map read in turn, and the panes share the width it leaves")
    def _(world):
        expect((world.count, world.listed, world.report["title"], world.report["files_read"], world.report["problems"])).to(
            equal((len(STORY_MAP_LISTED), sorted(STORY_MAP_LISTED + OLD_MAP_LISTED), "stories story map", world.report["files_listed"], []))
        )

    @s.when("the Person closes the right panel")
    def _(world):
        world.closed_count = story_map_rules(world)[1]

    @s.then("the panes take the whole width again, and the count says 3, the violations the right panel listed")
    def _(world):
        expect(world.closed_count).to(equal(len(world.listed)))


@shared_stories.scenario("Open Violations Window", "Each fidelity the Person chose shows its own count, with no list to open")
def _(s):
    @s.given("the Person chose the Discovery and Specification stages and the Stories practice, and the live graph holds 2 violations of the story map's rules and 1 of the scenarios' rules")
    def _(world):
        raise NotImplementedError

    @s.when("the guidance panel shows the session")
    def _(world):
        raise NotImplementedError

    @s.then("the Stories chip shows the story map's count of 2 and the scenarios' count of 1 beside it at once, with no list of stages or fidelities to open first")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Open Violations Window", "A count in the Knowledge Graph opens its practice's violations in the right panel")
def _(s):
    @s.given("the Knowledge Graph app counts 3 violations on Stories, 2 of the story map's rules and 1 of the scenarios'")
    def _(world):
        raise NotImplementedError

    @s.when("the Person presses the count on Stories in the Knowledge Graph app")
    def _(world):
        raise NotImplementedError

    @s.then("the right panel opens listing the 3 violations of every Stories fidelity the Person chose, each with its rule, file and lines")
    def _(world):
        raise NotImplementedError


@shared_stories.scenario("Open Violations Window", "Fix on a violation in the right panel sends it to the chat as a comment")
def _(s):
    @s.given("the right panel lists the story map's violation of epic-has-more-than-one-child on Manage Tickets, and the guidance panel chose a chat for messages")
    def _(world):
        raise NotImplementedError

    @s.when("the Person presses Fix on that violation")
    def _(world):
        raise NotImplementedError

    @s.then("the fix goes to the chosen chat as the session's comments go, a comment on the story map's lines of that rule sent through file-comments.fix, as the Kanban board's violations report and the Content Viewer's Fix rule send theirs, and the button says Sent to chat")
    def _(world):
        raise NotImplementedError
