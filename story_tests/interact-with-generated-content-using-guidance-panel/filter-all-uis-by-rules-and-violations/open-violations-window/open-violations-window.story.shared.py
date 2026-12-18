"""Open Violations Window: the shared scenarios the Python tiers replay.

Scenarios: open_violations_window_story.test.md beside this file.

The validate scenarios run in a real browser (open-violations-window.story.ui_e2e_spec.py). The right panel a count opens
is drawn by the page (*RightPanel*, *RightPanelView*), and its spec checks where it opens and that closing it gives the
panes the whole width (`panel/apps/guidance_panel/right-panel.spec.ts`); the steps below check the report the session
answers the panel (`session.open_report`), which reads each file the session lists for each fidelity in turn, and that it
lists what the count counted.
"""

from __future__ import annotations

from unittest.mock import patch

from expects import equal, expect
from space.kanban.story_test import SharedStories
from space.kanban.graph_view_examples import LISTED, OLD_MAP, SCENARIOS, SCENARIOS_TEXT, STORY_MAP, seed_checkout_flow_with_graph_files, session_of
from space.kanban.session_board_examples import CHECKOUT_CHAT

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


# The files checkout-flow's Stories fidelities are read from: its story map and its scenarios.
STORIES_LISTED = [STORY_MAP, SCENARIOS]
# Seed: checkout-flow's scenarios with a When after the Then that no Then answers, the one violation of the scenarios'
# rules (and-chaining).
SCENARIOS_ENDING_AT_WHEN = SCENARIOS_TEXT + "*When* the Person restores the ticket's card  \n"


def seed_stories_chosen(world) -> None:
    """Seed: checkout-flow with the Discovery and Specification stages and the Stories practice chosen, its one story map
    and its scenarios, which end at a When no Then answers, read with their rules, as the Files app reads an open file:
    the live graph then holds the story map's violations and the scenarios', with no validate run."""
    seed_checkout_flow_with_graph_files(world)
    world.project.seed_file(SCENARIOS, SCENARIOS_ENDING_AT_WHEN)
    # Without the older story map, whose Run Old Layout holds a single child, so the Stories violations are the story
    # map's 2 and the scenarios' 1.
    (world.project.root / OLD_MAP).unlink()
    session = session_of(world)
    for stage in ("implementation", "hardening"):
        session.toggle_guidance("stage", stage)
    session.toggle_guidance("practice", "clean_engineering")
    session.graph_trees(paths=STORIES_LISTED)
    for path in STORIES_LISTED:
        world.data_of(session.file(path=path, rules=True))


def collection_counts_of(world) -> dict[str, int]:
    """Each Stories collection of rules the guidance panel shows on the Stories chip, by its key, with its own count."""
    selection = world.data_of(session_of(world).guidance_selection())
    return {rules["key"]: rules["violation_count"] for rules in selection["rules"] if rules["key"].startswith("stories")}


def listed_of(reports: list[dict]) -> list[tuple[str, str, int]]:
    """The violations reports list, each by its rule, file and line, in order."""
    return sorted((each["rule"], each["location"], each["line"]) for report in reports for each in report["violations"])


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
        world.report = world.data_of(session_of(world).open_report(practice="stories", fidelities=["story_map"]))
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


@shared_stories.scenario("Open Violations Window", "The practice chip shows one count of the violations of every fidelity the Person chose")
def _(s):
    @s.given("the Person chose the Discovery and Specification stages and the Stories practice, and the live graph holds 2 violations of the story map's rules and 1 of the scenarios' rules")
    def _(world):
        seed_stories_chosen(world)

    @s.when("the guidance panel shows the session")
    def _(world):
        world.selection = world.data_of(session_of(world).guidance_selection())

    @s.then("the Stories chip shows one count, 3, the violations of the story map's and the scenarios' rules together, and no fidelity is drawn in the guidance panel with a chip or a count of its own")
    def _(world):
        expect([practice["violation_count"] for practice in world.selection["practices"] if practice["key"] == "stories"]).to(equal([3]))

    @s.and_("the count is inside the Stories chip, beside its name, in the look every count of violations wears")
    def _(world):
        # Where the count is drawn and how it looks is the page's alone; the page tier proves it.
        pass


@shared_stories.scenario("Open Violations Window", "A count in the Knowledge Graph opens its practice's violations in the right panel")
def _(s):
    @s.given("the Knowledge Graph app counts 3 violations on Stories, 2 of the story map's rules and 1 of the scenarios'")
    def _(world):
        seed_stories_chosen(world)
        trees = world.data_of(session_of(world).graph_trees(paths=STORIES_LISTED))["trees"]
        world.total = next(tree["violation_total"] for tree in trees if tree["node"]["practice"] == "stories")

    @s.when("the Person presses the count on Stories in the Knowledge Graph app")
    def _(world):
        fidelities = [key.partition("/")[2] for key in collection_counts_of(world)]
        world.reports = [world.data_of(session_of(world).open_report(practice="stories", fidelities=fidelities))]

    @s.then("the right panel opens listing the 3 violations of every Stories fidelity the Person chose, each with its rule, file and lines")
    def _(world):
        listed = listed_of(world.reports)
        expect((world.total, len(listed), {location for _, location, _ in listed})).to(equal((3, 3, {STORY_MAP, SCENARIOS})))


@shared_stories.scenario("Open Violations Window", "Fix on a violation in the right panel sends it to the chat as a comment")
def _(s):
    @s.given("the right panel lists the story map's violation of epic-has-more-than-one-child on Manage Tickets, and the guidance panel chose a chat for messages")
    def _(world):
        seed_stories_chosen(world)
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        report = world.data_of(session_of(world).open_report(practice="stories", fidelities=["story_map"]))
        world.violation = min(report["violations"], key=lambda each: each["line"])

    @s.when("the Person presses Fix on that violation")
    def _(world):
        session_of(world).file_comments.fix(path=world.violation["location"], chat=CHECKOUT_CHAT, rule=world.violation["rule"])

    @s.then("the fix goes to the chosen chat as the session's comments go, a comment on the story map's lines of that rule sent through file-comments.fix, as the Kanban board's violations report and the Content Viewer's Fix rule send theirs, and the button says Sent to chat")
    def _(world):
        fills = [message for message in world.data_of(world.Chat.load(CHECKOUT_CHAT).messages()) if message["kind"] == "fill"]
        states = {comment["state"] for comment in world.data_of(session_of(world).file_comments.on(path=STORY_MAP))}
        expect((len(fills), states)).to(equal((1, {"sent"})))


@shared_stories.scenario("Open Violations Window", "The right panel tells each file it reads while the report is read")
def _(s):
    @s.given("the session lists two files of the Stories story map, *.context/story-map.md* and an older map, *harness/.context/stories/story-map.md*")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        session_of(world).graph_trees(paths=LISTED)

    @s.when("the Person opens the story map's violations from its count")
    def _(world):
        world.told = []
        with patch("space.session.practices.guidance_selection.report_progress", world.told.append):
            world.report = world.data_of(session_of(world).open_report(practice="stories", fidelities=["story_map"]))

    @s.then("while the session reads the report, the right panel is headed *Violations report* and lists each step the session tells, *Reading 1 of 2 files: .context/story-map.md* then *Reading 2 of 2 files: harness/.context/stories/story-map.md*")
    def _(world):
        expect(world.told).to(equal([f"Reading 1 of 2 files: {STORY_MAP}", f"Reading 2 of 2 files: {OLD_MAP}"]))

    @s.and_("once the report is read, the right panel is headed with the title the session gives it, *stories story map*")
    def _(world):
        expect(world.report["title"]).to(equal("stories story map"))
