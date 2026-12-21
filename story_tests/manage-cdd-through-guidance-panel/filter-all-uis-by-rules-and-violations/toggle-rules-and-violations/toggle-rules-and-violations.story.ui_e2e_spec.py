"""Toggle Rules And Violations in a real browser: a practice turned off leaving out the rendered page's callouts into its
files, on the Files app served for real (files_app_browser.FilesStack). Each read of a file follows the session's guidance
selection and the session answers the callouts it shows (session.file follows_selection); here the page, its server and
the cdd server do it for real. Rules turned off and on again is walked on the guidance page with the Knowledge Graph and
the File Explorer (filter_page_browser.FilterPageStack): the practice chips' counts go to 0 and back, and the tree is
neither read again nor closed, since a press of Rules reads only the counts.

The two scenarios that turn one fidelity's rules, or one rule, off are pending: the panel has no such switch since
19ef24eaa, on the person's word of 2026-12-17, and the scenarios still ask for it (card 1b25acf4f1a8).

Scenarios: toggle_rules_and_violations_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import _it, after, before, context, description, it

from files_app_browser import SHOWN_MILLISECONDS, FilesStack, listed_in_every_format, rendered_marks, settled
from filter_page_browser import GRAPH_READ_MILLISECONDS, FilterPageStack, nodes_drawn, open_every_entry
from space.kanban.graph_view_examples import CHECKOUT_FLOW, SCENARIOS

# Interaction: the words of Delete Ticket's link to ticket.py, which name its callout on the rendered page.
TICKET_LINK = "ticket"


def practice_toggle(page, short_name: str):
    return page.locator(".practice-toggle", has_text=short_name).first


def practice_counts(page) -> dict[str, int]:
    """Each practice chip's one count of violations, by the chip's short name, as its label says it."""
    labels = page.locator(".practice-violations").evaluate_all("chips => chips.map(chip => chip.getAttribute('aria-label'))")
    return {label.split(" of ")[1].split(":")[0]: int(label.split(" ")[0]) for label in labels}


def rules_toggle(page):
    return page.locator(".rules-counted-toggle")


with description("Story: Toggle Rules And Violations") as self:
    with before.all:
        self.stack = FilesStack()
        self.stack.with_story_files_written()

    with after.all:
        self.stack.close()

    with context("Scenario: A practice turned off leaves out the callouts into its files"):
        with before.all:
            self.page = self.stack.open(CHECKOUT_FLOW.name)
            listed_in_every_format(self.page, SCENARIOS).click()
            self.turned_on = settled(lambda: rendered_marks(self.page), lambda marks: TICKET_LINK in marks, SHOWN_MILLISECONDS / 1000)
            practice_toggle(self.page, "CE").click()
            self.turned_off = settled(lambda: rendered_marks(self.page), lambda marks: TICKET_LINK not in marks)
            practice_toggle(self.page, "CE").click()
            self.turned_on_again = settled(lambda: rendered_marks(self.page), lambda marks: TICKET_LINK in marks)

        with after.all:
            self.page.close()

        with it("Given the scenarios file carries its callout into ticket.py, a file of Clean Engineering"):
            expect(TICKET_LINK in self.turned_on).to(equal(True))

        with it("Then with Clean Engineering turned off the Given's line carries no callout into ticket.py"):
            expect(TICKET_LINK in self.turned_off).to(equal(False))

        with it("Then with Clean Engineering on again the Given's line carries its callout into ticket.py"):
            expect(TICKET_LINK in self.turned_on_again).to(equal(True))


with description("Story: Toggle Rules And Violations, Rules on the guidance page") as self:
    with before.all:
        self.stack = FilterPageStack()

    with after.all:
        self.stack.close()

    with context("Scenario: Turn Rules off so no rule is read or counted"):
        with before.all:
            self.page = self.stack.open()
            rules_toggle(self.page).click()
            self.counted = settled(lambda: practice_counts(self.page), lambda counts: counts.get("Stories", 0) > 0, GRAPH_READ_MILLISECONDS / 1000)
            self.opened = open_every_entry(self.page)
            self.trees_read = []
            self.page.on("request", lambda request: self.trees_read.append(request.url) if "graph-trees" in request.url else None)
            rules_toggle(self.page).click()
            self.turned_off = settled(lambda: practice_counts(self.page), lambda counts: not any(counts.values()))
            self.pressed_off = rules_toggle(self.page).get_attribute("aria-pressed")
            self.drawn_off = nodes_drawn(self.page)
            self.totals_off = self.page.locator('[data-testid="tree-violation-total"]').count()
            rules_toggle(self.page).click()
            self.turned_on_again = settled(lambda: practice_counts(self.page), lambda counts: counts == self.counted, GRAPH_READ_MILLISECONDS / 1000)
            self.drawn_on = nodes_drawn(self.page)

        with after.all:
            self.page.close()

        with it("Given the guidance panel shows Rules on and each practice's count of violations"):
            expect(self.counted["Stories"] > 0).to(equal(True))

        with it("Then the session keeps Rules off"):
            expect(self.pressed_off).to(equal("false"))

        with it("Then every practice's count shows 0"):
            expect(set(self.turned_off.values())).to(equal({0}))

        with it("Then no pane shows a broken rule on a node"):
            expect(self.totals_off).to(equal(0))

        with it("Then the Knowledge Graph's tree is neither read again nor closed by the press"):
            expect((self.trees_read, self.drawn_off)).to(equal(([], self.opened)))

        with it("Then with Rules on again the counts show as before, the tree still as it was"):
            expect((self.turned_on_again, self.drawn_on, self.trees_read)).to(equal((self.counted, self.opened, [])))

    with context("Scenario: Turning a fidelity's rules off and on again takes its violations out of every pane and back"):
        with _it("When the Person turns the Stories story map's rules off in the guidance panel: no switch since 19ef24eaa (card 1b25acf4f1a8)"):
            pass

    with context("Scenario: Turning one rule off leaves the other rules of its fidelity shown"):
        with _it("When the Person turns the rule story-name-captures-system-mechanic off: no switch since 19ef24eaa (card 1b25acf4f1a8)"):
            pass
