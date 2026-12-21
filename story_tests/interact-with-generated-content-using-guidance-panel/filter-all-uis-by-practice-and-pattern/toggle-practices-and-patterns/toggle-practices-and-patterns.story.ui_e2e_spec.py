"""Toggle Practices And Patterns in a real browser, on the master app served for real (filter_page_browser.FilterPageStack):
the scenarios walked by hand on 2026-12-19 (.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/
toggle-practices-and-patterns/verdicts.md), step for step with the walk's checks, on the scenarios' own example
checkout-flow with Ticket written twice, in Python and in the Domain tier of LERN's ticket aggregate in TypeScript.

The walk on this repository could not show a node's rules, since Rules on starts a check of every file there; this project
is small enough to turn Rules on, so the rules each pane draws under Ticket are read here as a person reads them. The
session starts with LERN chosen, as the chat bar's chip chooses it, so the first scenario opens the page on it.

Add folder opens the folder chooser of the machine the server runs on, which no browser can press: its two scenarios are
pending here, proven by the story test beside this file (pattern-overlays.add_from_folder) and session-patterns.test.ts.

Scenarios: toggle_practices_and_patterns_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from mamba import _it, after, before, context, description, it
from filter_page_browser import FilterPageStack, choose_stages, settled, show_files
from space.kanban.graph_view_examples import TICKET_CODE
from space.kanban.graph_view_rule_examples import LERN, LERN_DOMAIN_TIER_RULES, TICKET_DOMAIN_TIER, TICKET_DOMAIN_TIER_TEXT, TICKET_ROOT_TEXT

LERN_SWITCH = '.pattern-toggle[title^="Lern domain driven"]'
OPENED_AT_MOST = 200


def pane(page, title: str):
    return page.locator(".pane").filter(has=page.locator(".pane-title", has_text=title))


def lern_is_on(page) -> bool:
    return page.locator(LERN_SWITCH).get_attribute("aria-pressed") == "true"


def turn_lern(page, is_on: bool) -> None:
    """Presses LERN beside the panes' buttons, if it is not already as is_on says, and waits for it to show."""
    if lern_is_on(page) != is_on:
        page.locator(LERN_SWITCH).click()
        settled(lambda: lern_is_on(page), lambda shown: shown == is_on)


def turn_rules_on(page) -> None:
    rules = page.locator(".rules-counted-toggle")
    if rules.get_attribute("aria-pressed") != "true":
        rules.click()
        settled(lambda: rules.get_attribute("aria-pressed"), lambda pressed: pressed == "true")


def open_everything(within) -> None:
    """Opens every closed entry of a pane's tree, its rules groups too, as a person opens each in turn."""
    for _ in range(OPENED_AT_MOST):
        closed = within.locator('button.tree-twist[aria-expanded="false"]')
        if not closed.count():
            return
        closed.first.click()
        within.page.wait_for_timeout(100)


def graph_rules_on_ticket(page, path: str) -> set[str]:
    """The rules the Knowledge Graph draws under Ticket read from the file at path, every entry opened."""
    graph = pane(page, "Knowledge Graph")
    open_everything(graph)
    return set(graph.locator("li[data-node-id]").evaluate_all(
        """(entries, path) => entries
            .filter(entry => entry.dataset.nodeId.includes(':' + path + ':') && entry.querySelector(':scope > .tree-row .node-name, :scope > section > .tree-row .node-name')?.textContent === 'Ticket')
            .flatMap(entry => [...entry.querySelectorAll(':scope > ul > li[data-kind="rules"] > ul > li[data-kind="Rule"] .node-name')].map(rule => rule.textContent))""",
        path))


def files_graph_rules_on_tickets(page) -> list[set[str]]:
    """The rules the File Explorer's graph draws under each entry named Ticket, every entry opened."""
    files = pane(page, "File Explorer")
    graph_view = files.locator('button.file-bar-view[title="Show the session\'s graph of these files"]')
    if graph_view.get_attribute("aria-pressed") != "true":
        graph_view.click()
    open_everything(files)
    return [set(rules) for rules in files.locator("li.graph-entry").evaluate_all(
        """entries => entries
            .filter(entry => entry.querySelector(':scope > .tree-row .node-name, :scope > section > .tree-row .node-name')?.textContent === 'Ticket')
            .map(entry => [...entry.querySelectorAll(':scope > ul > li[data-kind="Rules"] > ul > li[data-kind="Rule"] .node-name')].map(rule => rule.textContent))""")]


def shows_lern(rules: set[str]) -> bool:
    return set(LERN_DOMAIN_TIER_RULES) <= rules


def opened_with_rules(stack: FilterPageStack):
    """The guidance page on checkout-flow with Discovery and Implementation chosen, every file shown and Rules on, so each
    pane draws the code's classes with the rules they carry."""
    page = stack.open()
    choose_stages(page, "Discovery", "Implementation")
    show_files(page, "All files")
    turn_rules_on(page)
    return page


with description("Story: Toggle Practices And Patterns") as self:
    with before.all:
        self.stack = FilterPageStack(more_files={TICKET_CODE: TICKET_ROOT_TEXT, TICKET_DOMAIN_TIER: TICKET_DOMAIN_TIER_TEXT}, overlays=(LERN,))

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: The Knowledge Graph app shows the overlays the session chose"):
        with before.all:
            # Given checkout-flow's session has the LERN overlay chosen on the chat bar (the stack starts it so)
            # When the Person opens the Knowledge Graph app
            self.page = opened_with_rules(self.stack)
            self.on_typescript = settled(lambda: graph_rules_on_ticket(self.page, TICKET_DOMAIN_TIER), shows_lern)
            self.on_python = graph_rules_on_ticket(self.page, TICKET_CODE)

        with after.all:
            self.page.close()

        with it("Then Ticket in ticket.ts carries LERN's Domain tier rules among its rules"):
            expect(self.on_typescript).to(contain(*LERN_DOMAIN_TIER_RULES))

        with it("But Ticket in ticket.py carries none, since LERN applies only to TypeScript"):
            expect((bool(self.on_python), self.on_python & set(LERN_DOMAIN_TIER_RULES))).to(equal((True, set())))

    with context("Scenario: An overlay taken off leaves the Knowledge Graph app"):
        with before.all:
            # Given the Knowledge Graph app shows checkout-flow's graph with LERN applied
            self.page = opened_with_rules(self.stack)
            turn_lern(self.page, True)
            self.before = settled(lambda: graph_rules_on_ticket(self.page, TICKET_DOMAIN_TIER), shows_lern)
            # When the Person takes LERN off the session, with its switch in the guidance panel: a chip pressed on the
            # chat bar reaches an open page only when it is opened again (walk, 2026-12-19)
            turn_lern(self.page, False)

        with after.all:
            self.page.close()

        with it("Then the LERN rules on Ticket in ticket.ts leave the Knowledge Graph app"):
            after_off = settled(lambda: graph_rules_on_ticket(self.page, TICKET_DOMAIN_TIER), lambda rules: not rules & set(LERN_DOMAIN_TIER_RULES))
            expect((shows_lern(self.before), after_off & set(LERN_DOMAIN_TIER_RULES))).to(equal((True, set())))

        with it("And the chat bar's LERN chip shows off"):
            expect(LERN in self.stack.session_record.get("overlays", [])).to(equal(False))

    with context("Scenario: A pattern turned on in the guidance panel shows in every pane"):
        with before.all:
            # Given the guidance page is open on checkout-flow's session with no pattern on
            self.page = opened_with_rules(self.stack)
            turn_lern(self.page, False)
            # When the Person presses LERN beside the panes' buttons of the guidance panel
            turn_lern(self.page, True)

        with after.all:
            self.page.close()

        with it("Then Ticket in ticket.ts carries LERN's Domain tier rules in the Knowledge Graph app and in the File Explorer's graph"):
            in_graph = settled(lambda: graph_rules_on_ticket(self.page, TICKET_DOMAIN_TIER), shows_lern)
            in_files = settled(lambda: files_graph_rules_on_tickets(self.page), lambda tickets: any(shows_lern(rules) for rules in tickets))
            expect((shows_lern(in_graph), any(shows_lern(rules) for rules in in_files))).to(equal((True, True)))

        with it("And the chat bar's LERN chip shows on"):
            expect(self.stack.session_record.get("overlays", [])).to(contain(LERN))

    with context("Scenario: A pattern is turned on by its folder"):
        with _it("Then LERN shows as on in the guidance panel (Add folder opens the server machine's folder chooser; the story test and session-patterns.test.ts prove it)"):
            pass

    with context("Scenario: A folder that is no pattern of the project is refused"):
        with _it("Then the guidance panel says the folder is not a pattern, and names the patterns the session can use (folder chooser; the story test proves it)"):
            pass
