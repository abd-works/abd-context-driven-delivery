"""View Changes In Panel in a real browser, on the master app served for real (checkout_flow_changes.CheckoutFlowChanges),
step for step as the walk of 2026-12-19 drove it
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/view-changes-in-panel/), with the same
checks: the Changes chip's count, Changes pressed and pressed again, and the count following a file written while the page
is open. The walk changed one line of a file of this checkout; here checkout-flow's src/order.py and its story map are
changed since its last commit, as the Background says, with Discovery, Specification and Implementation chosen so both are
among the files the stages choose. A Then the walk found not built is pending, with the walk's reason first.

Scenarios: track_changes_in_git_story.test.md in the folder above."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from checkout_flow_changes import CART, ORDER, PLACE_ORDER, STAGES, CheckoutFlowChanges, change_count_said
from expects import contain, equal, expect
from filter_page_browser import BOUNDED_CONTEXT_MAP, SCENARIOS, STORY_MAP, choose_stages, files_listed, open_every_entry, settled, show_files
from mamba import _it, after, before, context, description, it

# The nodes of files the change left as they were: the bounded context of the bounded context map, the module of the
# module card and the scenario of the scenarios file.
UNCHANGED_NODES = ["Shop", "shop", "Add one book"]


def chosen(page) -> list[str]:
    """The names of the panel's files choices that are pressed."""
    return page.locator('.files-shown-toggle[aria-pressed="true"]').evaluate_all("chips => chips.map(chip => chip.getAttribute('aria-label'))")


with description("Story: View Changes In Panel") as self:
    with before.all:
        # Background: Given the session checkout-flow changed src/order.py lines 12 to 14 and .context/story-map.md since
        # its last commit
        self.changes = CheckoutFlowChanges()

    with after.all:
        self.changes.close()

    with context("Scenario: The panel counts the session's changed files"):
        with before.all:
            # When the guidance panel shows the session checkout-flow
            self.page = self.changes.stack.open()
            self.said = settled(lambda: change_count_said(self.page), lambda said: said == "Changes, 2 changed")

        with after.all:
            self.page.close()

        with it("Then its Changes button shows 2, the number of files changed since the last commit"):
            expect(self.said).to(equal("Changes, 2 changed"))

    with context("Scenario: Show only the changes in every pane"):
        with before.all:
            self.page = self.changes.stack.open()
            choose_stages(self.page, *STAGES)
            # When the Person presses Changes on the guidance panel
            show_files(self.page, "Changes")
            self.files = settled(lambda: files_listed(self.page), lambda shown: shown == [STORY_MAP, ORDER])
            self.drawn = settled(lambda: [name for _, name in open_every_entry(self.page)], lambda names: PLACE_ORDER in names)

        with after.all:
            self.page.close()

        with it("Then the File Explorer lists only src/order.py and .context/story-map.md"):
            expect(self.files).to(equal([STORY_MAP, ORDER]))

        # Pending, not built (walk of 2026-12-19): the Story UI reads the stage's node types from the guidance page
        # (FramingPage) but not the files the panel chooses, so with Changes on it drew every story; the Story Explorer is
        # not in the app.
        with _it("And the Story UI and the Story Explorer show only the stories whose lines changed"):
            pass

        with it("And the Changes button shows it is on"):
            expect(chosen(self.page)).to(equal(["Changes, 2 changed"]))

        with it("And the Knowledge Graph app shows the nodes of the changed story map"):
            expect(self.drawn).to(contain(PLACE_ORDER))

        with it("And the Knowledge Graph app shows no node of a file left unchanged"):
            expect([name for name in UNCHANGED_NODES if name in self.drawn]).to(equal([]))

    with context("Scenario: Show everything again"):
        with before.all:
            # Given the Person turned Changes on
            self.page = self.changes.stack.open()
            choose_stages(self.page, *STAGES)
            if chosen(self.page) != ["Changes, 2 changed"]:
                show_files(self.page, "Changes")
            self.only_changes = settled(lambda: files_listed(self.page), lambda shown: shown == [STORY_MAP, ORDER])
            # When the Person presses Changes again
            self.page.get_by_role("button", name="Changes, 2 changed").click()
            self.chosen = settled(lambda: chosen(self.page), lambda now: now == ["Session files"])
            self.files = settled(lambda: files_listed(self.page), lambda shown: BOUNDED_CONTEXT_MAP in shown and SCENARIOS in shown)

        with after.all:
            self.page.close()

        with it("should list only the changed files while Changes is on"):
            expect(self.only_changes).to(equal([STORY_MAP, ORDER]))

        with it("Then every pane shows all its content again, the panel back on Session files"):
            expect(self.chosen).to(equal(["Session files"]))

        with it("And the File Explorer lists the unchanged files of the chosen stages again"):
            expect(self.files).to(contain(BOUNDED_CONTEXT_MAP, SCENARIOS, STORY_MAP, ORDER))

    # Last, since it changes another file.
    with context("Scenario: The count follows each new change"):
        with before.all:
            self.page = self.changes.stack.open()
            self.before = settled(lambda: change_count_said(self.page), lambda said: said == "Changes, 2 changed")
            # When the chat writes src/cart.py lines 3 to 8
            self.changes.write_cart()
            # The walk saw the count follow within 13 s of the write, with no reload.
            self.said = settled(lambda: change_count_said(self.page), lambda said: said == "Changes, 3 changed")
            # The walk then read the Changes list as well, which had followed the write too.
            show_files(self.page, "Changes")
            self.files = settled(lambda: files_listed(self.page), lambda shown: CART in shown)

        with after.all:
            self.page.close()

        with it("should show 2 before the write"):
            expect(self.before).to(equal("Changes, 2 changed"))

        with it("Then the Changes button shows 3"):
            expect(self.said).to(equal("Changes, 3 changed"))

        with it("should list src/cart.py among the changes"):
            expect(self.files).to(contain(CART))
