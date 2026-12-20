from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from guidance_page_project import GuidancePageProject, write_checkout_flow
from space.kanban.graph_view_rule_examples import (
    LERN,
    LERN_DOMAIN_TIER_RULES,
    TICKET_DOMAIN_TIER,
    TICKET_DOMAIN_TIER_TEXT,
    TICKET_ROOT_TEXT,
)
from space.kanban.graph_view_examples import TICKET_CODE
from space.kanban.story_test import refusal_of
from story_test import and_, but_, given, scenario, story, then, when

# Epic: Filter All UIs By Practice And Pattern
# The panel's pattern switches, Add folder and what each pane draws of a node's rules are proven in a real browser by
# toggle-practices-and-patterns.story.ui_e2e_spec.py beside this file, as the walk of 2026-12-19 did them; the steps here
# make the calls those pages make: the pattern switch and the chat bar's chip both call pattern-overlay.apply, and Add
# folder calls pattern-overlays.add_from_folder with the folder the person picked.

SESSION = "checkout-flow"


def open_with_both_tickets() -> GuidancePageProject:
    """checkout-flow with Ticket written twice: in Python as an aggregate root, and in TypeScript in the Domain tier of
    LERN's ticket aggregate, both committed, with no pattern on; Implementation, where code is written, chosen beside
    Discovery, Clean Engineering on beside Stories and DDD, since DDD finds the entity roots among the classes Clean
    Engineering reads from the code, and every file shown."""
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    page.write(TICKET_CODE, TICKET_ROOT_TEXT)
    page.write(TICKET_DOMAIN_TIER, TICKET_DOMAIN_TIER_TEXT)
    page.commit()
    page.press("practice", "clean_engineering")
    page.press("stage", "implementation")
    page.press("files", "all")
    return page


def overlays_of(page: GuidancePageProject) -> list[dict]:
    """Every pattern overlay of the session, as the guidance panel and the chat bar read them."""
    return page.ask(page.repository, "pattern-overlays.show", {"session": SESSION})["every"]


def choose_patterns(page: GuidancePageProject, *patterns: str) -> list[dict]:
    """What the session answers once the patterns named are the only ones on, each pressed on or off by its own chip."""
    for overlay in overlays_of(page):
        if overlay["applied"] != (overlay["name"] in patterns):
            page.ask(page.repository, "pattern-overlay.apply", {"session": SESSION, "name": overlay["name"], "is_applied": overlay["name"] in patterns})
    return overlays_of(page)


def toggle_pattern(page: GuidancePageProject, pattern: str) -> list[dict]:
    """The session's overlays after a press on the pattern's switch in the guidance panel or its chip on the chat bar,
    which lays it on when it is off and takes it off when it is on."""
    page.ask(page.repository, "pattern-overlay.apply", {"session": SESSION, "name": pattern, "is_applied": not is_on(overlays_of(page), pattern)})
    return overlays_of(page)


def is_on(overlays: list[dict], pattern: str) -> bool:
    return {overlay["name"]: overlay["applied"] for overlay in overlays}[pattern]


def rules_on_ticket(page: GuidancePageProject, path: str) -> set[str]:
    """The rules every pane shows on Ticket read from the file at path, by slug: the trees the session answers, each
    entry opened as a pane opens it, read a second time. The trees are read whole with no file read (card 9b39e3b56078),
    and DDD finds its entity roots among the classes Clean Engineering reads from the code, so the Ticket of each file
    shows under DDD once the Person has opened Clean Engineering's tree down to it, which reads its file."""
    _opened_whole(page)
    return _opened_whole(page, path)


def _opened_whole(page: GuidancePageProject, path: str = "") -> set[str]:
    """The rules on Ticket read from the file at path, by slug, in the trees the session answers, each entry opened."""
    arguments = {"session": SESSION}
    pending = list(page.ask(page.repository, "session.graph_trees", arguments)["trees"])
    slugs: set[str] = set()
    while pending:
        entry = pending.pop()
        if entry["children_left_out"]:
            entry = page.ask(page.repository, "session.graph_branch", {**arguments, "node_id": entry["node"]["node_id"]}) or entry
        if entry["node"]["name"] == "Ticket" and f":{path}:" in entry["node"]["node_id"]:
            slugs |= {rule["slug"] for rule in entry["rules"]}
        pending.extend(entry["children"])
    return slugs


def lern_folder() -> str:
    """The folder LERN is kept in, as the folder chooser answers a person who picks it."""
    from cdd_guidance.patterns import lern_domain_driven

    return str(next(iter(lern_domain_driven.__path__)))


# Story: Toggle Practices And Patterns
# Actor: Person
with story("Toggle Practices And Patterns"):
    with scenario("The Knowledge Graph app shows the overlays the session chose"):
        with given("checkout-flow's session has the LERN overlay chosen on the chat bar"):
            self.page = open_with_both_tickets()
            choose_patterns(self.page, LERN)
        with when("the Person opens the Knowledge Graph app"):
            self.on_typescript = rules_on_ticket(self.page, TICKET_DOMAIN_TIER)
            self.on_python = rules_on_ticket(self.page, TICKET_CODE)
        with then("Ticket in ticket.ts carries LERN's Domain tier rules among its rules"):
            expect(self.on_typescript).to(contain(*LERN_DOMAIN_TIER_RULES))
        with but_("Ticket in ticket.py carries none, since LERN applies only to TypeScript"):
            expect(self.on_python & set(LERN_DOMAIN_TIER_RULES)).to(equal(set()))

    with scenario("An overlay taken off leaves the Knowledge Graph app"):
        with given("the Knowledge Graph app shows checkout-flow's graph with LERN applied"):
            self.page = open_with_both_tickets()
            choose_patterns(self.page, LERN)
            self.before = rules_on_ticket(self.page, TICKET_DOMAIN_TIER)
        with when("the Person takes LERN off the session"):
            self.chips = toggle_pattern(self.page, LERN)
            self.after = rules_on_ticket(self.page, TICKET_DOMAIN_TIER)
        with then("the LERN rules on Ticket in ticket.ts leave the Knowledge Graph app"):
            expect((self.before.issuperset(LERN_DOMAIN_TIER_RULES), self.after & set(LERN_DOMAIN_TIER_RULES))).to(equal((True, set())))
        with and_("the chat bar's LERN chip shows off"):
            expect(is_on(self.chips, LERN)).to(equal(False))

    with scenario("A pattern turned on in the guidance panel shows in every pane"):
        with given("the guidance page is open on checkout-flow's session with no pattern on"):
            self.page = open_with_both_tickets()
        with when("the Person presses LERN beside the panes' buttons of the guidance panel"):
            self.chips = toggle_pattern(self.page, LERN)
            # Both panes draw the trees the session answers (FilesGraph and the Knowledge Graph pane read session.graph_trees).
            self.shown = rules_on_ticket(self.page, TICKET_DOMAIN_TIER)
        with then("Ticket in ticket.ts carries LERN's Domain tier rules in the Knowledge Graph app and in the File Explorer's graph"):
            expect(self.shown).to(contain(*LERN_DOMAIN_TIER_RULES))
        with and_("the chat bar's LERN chip shows on"):
            expect(is_on(self.chips, LERN)).to(equal(True))

    with scenario("A pattern is turned on by its folder"):
        with given("the guidance page is open on checkout-flow's session with no pattern on"):
            self.page = open_with_both_tickets()
        with when("the Person presses Add folder and picks the folder of LERN"):
            self.page.ask(self.page.repository, "pattern-overlays.add_from_folder", {"session": SESSION, "folder": lern_folder()})
            self.chips = overlays_of(self.page)
        with then("LERN shows as on in the guidance panel"):
            expect(is_on(self.chips, LERN)).to(equal(True))

    with scenario("A folder that is no pattern of the project is refused"):
        with given("the guidance page is open on checkout-flow's session with LERN on"):
            self.page = open_with_both_tickets()
            choose_patterns(self.page, LERN)
        with when("the Person presses Add folder and picks a folder that is no pattern of the project"):
            self.refused = refusal_of(lambda: self.page.ask(self.page.repository, "pattern-overlays.add_from_folder", {"session": SESSION, "folder": "harness/graph"}))
        with then("the guidance panel says the folder is not a pattern, and names the patterns the session can use"):
            said = str(self.refused)
            expect(("graph is no pattern" in said, LERN in said)).to(equal((True, True)))
        with and_("LERN stays on"):
            expect(is_on(overlays_of(self.page), LERN)).to(equal(True))
