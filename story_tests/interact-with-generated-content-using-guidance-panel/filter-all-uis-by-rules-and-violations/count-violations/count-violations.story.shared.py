"""Count Violations: the shared scenarios the Python tiers replay.

Scenarios: count_violations_story.test.md beside this file.

Steps reach the session only through the namespace a tier hands them, so the domain spec replays the same steps. The
chat bar's dots, the board's tiles and the right panel the count opens are drawn by the pages, and their own specs
check them (`panel/apps/guidance_panel`); the Then below checks what the session answers each of them: the count of
each fidelity's violations in its live graph, with no validate run.
"""

from __future__ import annotations

from pathlib import Path

from expects import equal, expect
from space.kanban.story_test import SharedStories
from space.kanban.board_tools_examples import ticket_of, violation_counts_of
from space.kanban.graph_view_examples import BOARD_CODE, BOARD_TEXT, CHECKOUT_FLOW, LISTED, STORY_MAP, STORY_MAP_TEXT, TICKET_CODE, TICKET_TEXT, seed_checkout_flow_with_graph_files, session_of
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


def practice_totals_of(trees: list[dict]) -> dict[str, int]:
    """The count the Knowledge Graph app shows on each practice's root entry, by the practice's key."""
    return {tree["node"]["practice"]: tree["violation_total"] for tree in trees}


def practice_counts_of(selection: dict) -> dict[str, int]:
    """The count the session gives each practice, by the practice's key (*PracticeSelection.violation_count*): each
    violation of the practice's shared rules and of each fidelity's rules it covers, once, however many of those
    collections carry its rule. A practice whose chosen stages give it no rules has no count, so it is left out."""
    with_rules = {rules["key"].split("/")[0] for rules in selection["rules"]}
    return {practice["key"]: practice["violation_count"] for practice in selection["practices"] if practice["key"] in with_rules}


# Seed: ticket code whose Ticket.settings_of answers an empty dict for settings it cannot parse, the one violation of
# refuse-unreadable-input, a rule the Clean Engineering model's rules and the code's both carry.
TICKET_WITH_UNREADABLE_SETTINGS = "import json\n\n" + TICKET_TEXT + (
    "\n"
    "    def settings_of(self, text: str) -> dict:\n"
    "        try:\n"
    "            return json.loads(text)\n"
    "        except json.JSONDecodeError:\n"
    "            return {}\n"
)
SHARED_RULE = "refuse-unreadable-input"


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


@shared_stories.scenario("Count Violations", "The Knowledge Graph counts each practice's violations as the guidance panel does")
def _(s):
    @s.given("checkout-flow's live graph holds 2 violations of the Stories story map's rules and 1 of the Clean Engineering code's, and the Person chose the Discovery stage alone")
    def _(world):
        seed_counted(world)
        session_of(world).guidance.select(["discovery"], None, None)

    @s.when("the Person opens checkout-flow's practice trees in the Knowledge Graph app")
    def _(world):
        world.trees = world.data_of(session_of(world).graph_trees(paths=LISTED))["trees"]
        world.selection = world.data_of(session_of(world).guidance_selection())

    @s.then("the Stories practice counts 2 violations and Clean Engineering none, the same counts as the session gives each practice, since the code's rules belong to Implementation, a stage not chosen")
    def _(world):
        expect(practice_totals_of(world.trees)).to(equal({"stories": 2, "clean_engineering": 0}))
        expect(practice_counts_of(world.selection)).to(equal(practice_totals_of(world.trees)))

    @s.and_("the Story Map entry under Stories counts the same 2 as the epics it groups")
    def _(world):
        stories = next(tree for tree in world.trees if tree["node"]["practice"] == "stories")
        story_map = next(entry for entry in stories["children"] if entry["node"]["type"] == "Area" and entry["node"]["name"] == "Story Map")
        expect((story_map["violation_total"], sum(epic["violation_total"] for epic in story_map["children"]))).to(equal((2, 2)))


@shared_stories.scenario("Count Violations", "The Knowledge Graph counts again when the Person chooses another stage")
def _(s):
    @s.given("checkout-flow's live graph holds 2 violations of the Stories story map's rules and 1 of the Clean Engineering code's, every file shows, and the Knowledge Graph app counts 2 on Stories and none on Clean Engineering while the Person has the Discovery stage alone chosen")
    def _(world):
        seed_counted(world)
        session = session_of(world)
        session.guidance.toggle("files", "all")
        session.guidance.select(["discovery"], None, None)
        world.filter_before = session.graph_filter()
        trees = world.data_of(session.graph_trees(paths=LISTED))["trees"]
        world.totals_before = practice_totals_of(trees)
        # The roots the app holds, by practice: what it reads the counts of again, without its trees.
        world.roots = {tree["node"]["practice"]: tree["node"]["node_id"] for tree in trees}

    @s.when("the Person chooses the Implementation stage beside Discovery in the guidance panel")
    def _(world):
        session = session_of(world)
        session.toggle_guidance("stage", "implementation")
        world.filter_after = session.graph_filter()
        counted = session.graph_violation_totals(list(world.roots.values()))
        world.totals = {practice: counted[node_id] for practice, node_id in world.roots.items()}
        world.selection = world.data_of(session.guidance_selection())

    @s.then("the Knowledge Graph app reads its practice trees again for the node types Implementation adds, every branch it holds read in place, and reads the counts of its entries again, though every file still shows, and Clean Engineering counts 1, the same count as the session gives the practice")
    def _(world):
        # Every file still shows, so the graph filter the Knowledge Graph app reads its trees with names node types alone,
        # and Implementation adds the types of the code to Discovery's: the app reads its trees again for them, and the
        # counts of every entry it holds (session.graph_violation_totals); the page tier proves what it reads.
        expect((set(world.filter_before), set(world.filter_after), set(world.filter_before["types"]) < set(world.filter_after["types"]))).to(equal(({"types"}, {"types"}, True)))
        expect((world.totals_before, world.totals)).to(equal(({"stories": 2, "clean_engineering": 0}, {"stories": 2, "clean_engineering": 1})))
        expect(practice_counts_of(world.selection)).to(equal(world.totals))

    @s.and_("the practices count the 3 violations between them, each on the one practice whose node holds it, as the session's counts of the practices add up to")
    def _(world):
        expect((sum(world.totals.values()), sum(practice_counts_of(world.selection).values()))).to(equal((3, 3)))


@shared_stories.scenario("Count Violations", "A violation of a rule two chosen fidelities carry counts once on its practice")
def _(s):
    @s.given("checkout-flow's live graph holds 1 violation of refuse-unreadable-input, a rule the Clean Engineering model's rules and the code's both carry, in Ticket.settings_of, which answers an empty dict for settings it cannot parse, and the Person chose the Specification and Implementation stages")
    def _(world):
        seed_checkout_flow_with_graph_files(world)
        world.project.seed_file(TICKET_CODE, TICKET_WITH_UNREADABLE_SETTINGS)
        session = session_of(world)
        session.graph_trees(paths=LISTED)
        for path in LISTED:
            world.data_of(session.file(path=path, rules=True))
        session.guidance.select(["specification", "implementation"], None, None)

    @s.when("the Person opens checkout-flow's practice trees in the Knowledge Graph app")
    def _(world):
        world.trees = world.data_of(session_of(world).graph_trees(paths=LISTED))["trees"]
        world.selection = world.data_of(session_of(world).guidance_selection())

    @s.then("the Clean Engineering model's rules and the code's each count it, since it breaks a rule of each")
    def _(world):
        counted = {rules.key: [violation.rule for violation in rules.violations_counted] for rules in session_of(world).guidance.rules}
        expect((counted["clean_engineering/model"].count(SHARED_RULE), counted["clean_engineering/code"].count(SHARED_RULE))).to(equal((1, 1)))

    @s.and_("the Clean Engineering practice counts it once, the same count as the session gives the practice")
    def _(world):
        # The model's rules count other violations of the seeded code too; the practice counts each of them once.
        rules = [rules for rules in session_of(world).guidance.rules if rules.key.split("/")[0] == "clean_engineering"]
        distinct = {violation for collection in rules for violation in collection.violations_counted}
        practice_counted = [violation.rule for violation in session_of(world).guidance.violations_counted if violation.practice == "clean_engineering"]
        expect((practice_totals_of(world.trees).get("clean_engineering"), practice_counts_of(world.selection).get("clean_engineering"), practice_counted.count(SHARED_RULE))).to(
            equal((len(distinct), len(distinct), 1))
        )


@shared_stories.scenario("Count Violations", "Rules turned on or off reads only the counts of the Knowledge Graph")
def _(s):
    @s.given("the Person has a branch of checkout-flow's Clean Engineering tree open in the Knowledge Graph app, with Rules off")
    def _(world):
        raise NotImplementedError

    @s.when("the Person turns Rules on in the guidance panel, or a check of the rules ends and changes the counts")
    def _(world):
        raise NotImplementedError

    @s.then("the Knowledge Graph app reads each entry's count of violations again and draws it, and reads none of its practice trees again")
    def _(world):
        raise NotImplementedError

    @s.and_("every branch the Person had open stays open where it was")
    def _(world):
        raise NotImplementedError


# The person, 2026-12-17 (card f2646756f570): with Rules on, check only the files newer than the saved graph. A check of
# every file took this repository minutes, and its results were kept only in memory until the server ended, so a server
# that started again counted nothing, or read every file again.
UNNAMED_NUMBER = "provide-meaningful-context"
BOARD_WITH_UNNAMED_NUMBER = BOARD_TEXT.replace("    def reread(self) -> None:\n        return None\n", "    def reread(self) -> int:\n        return self.read_at + 3600\n")


def unnamed_numbers_in(world) -> list[str]:
    """The name of each code file the session counts a number it does not name in, from its live graph."""
    held = session_of(world).session_graph.violations_held("clean_engineering")
    return sorted(Path(violation.location).name for violation in held if violation.rule == UNNAMED_NUMBER)


def checked_with_rules_on(world) -> None:
    """Seed: checkout-flow with the unnamed number in Ticket.activate, Rules turned on, and the check of every file that
    began ended."""
    seed_checkout_flow_with_graph_files(world)
    world.project.seed_file(TICKET_CODE, TICKET_WITH_UNNAMED_NUMBER)
    session = session_of(world)
    session.graph_trees(paths=LISTED)
    session.rules_chosen.count(True)
    session.session_graph.rules_counting.join(60)


def lost_from_memory(world) -> None:
    """What a server stopped holds of checkout-flow's graph: nothing in memory and no change written on the way out,
    only what its graph file held already. The checkout's one graph is let go of with its session's hold on it."""
    graph = session_of(world).session_graph
    if graph.checkout_graph is not None:
        graph.checkout_graph.forget()
    graph.forget()


def started_again(world) -> None:
    """A server started again on checkout-flow: its graph lost from memory, then opened again as the session opens, as
    the server's warm read does."""
    lost_from_memory(world)
    graph = session_of(world).session_graph
    graph.warm()
    graph._warming.join(60)


@shared_stories.scenario("Count Violations", "The counts a check of the rules found show at once after a restart")
def _(s):
    @s.given("the Person turned Rules on for checkout-flow, and the check of every file it began has ended and found 1 violation of the Clean Engineering code's rules in Ticket.activate")
    def _(world):
        checked_with_rules_on(world)
        expect(unnamed_numbers_in(world)).to(equal(["ticket.py"]))

    @s.when("the cdd server starts again without being told to save, and checkout-flow's live graph is opened again")
    def _(world):
        lost_from_memory(world)
        session_of(world).session_graph.current()

    @s.then("the session counts the violation in Ticket.activate at once, from the saved graph, with no file read and no rule run again")
    def _(world):
        reads = session_of(world).graph.reads
        expect((unnamed_numbers_in(world), reads.every_file_read.is_running)).to(equal((["ticket.py"], False)))


@shared_stories.scenario("Count Violations", "With Rules on at a restart only the files changed since the save are checked")
def _(s):
    @s.given("Rules is on for checkout-flow, a check of every file ended and was saved, and the board code changed since, now adding a number it does not name in Board.reread")
    def _(world):
        checked_with_rules_on(world)
        world.project.seed_file(BOARD_CODE, BOARD_WITH_UNNAMED_NUMBER)
        world.version_before = session_of(world).guidance.version

    @s.when("the cdd server starts again and opens checkout-flow's session")
    def _(world):
        started_again(world)
        world.counting = session_of(world).session_graph.rules_counting

    @s.then("a check begins in the background with no one turning Rules on again, and reads the board code alone")
    def _(world):
        expect(world.counting).not_to(equal(None))
        world.counting.join(60)
        expect(session_of(world).graph.reads.every_file_read.files_found).to(equal(1))

    @s.and_("once it ends, the session counts the violation in Board.reread beside the one in Ticket.activate, and the guidance panel's version moves so each page reads the counts again")
    def _(world):
        expect((unnamed_numbers_in(world), session_of(world).guidance.version > world.version_before)).to(equal((["board.py", "ticket.py"], True)))


