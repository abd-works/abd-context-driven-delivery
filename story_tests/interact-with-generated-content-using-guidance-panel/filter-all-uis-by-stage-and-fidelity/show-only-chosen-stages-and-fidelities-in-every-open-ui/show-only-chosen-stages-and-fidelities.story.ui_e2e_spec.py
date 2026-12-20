"""Show Only Chosen Stages And Fidelities In Every Open UI in a real browser, on the master app served for real
(filter_page_browser.FilterPageStack): the scenarios walked by hand on 2026-12-19 (.sessions/graph-fixes/walks/
interact-with-generated-content-using-guidance-panel/show-only-chosen-stages-and-fidelities-in-every-open-ui/verdicts.md),
step for step with the walk's checks, on the scenarios' own example checkout-flow. The panel's switches are pressed as the
person presses them, and the Knowledge Graph pane and the File Explorer are read as the walk read them.

In the scenario that chooses the markdown and code formats together the File Explorer is made the parent first: with
another pane the parent, a format pressed is chosen alone (PaneLayout.chooses_one_format).

Scenarios: show_only_chosen_stages_and_fidelities_in_every_open_ui_story.test.md beside this file. The design canvas
listing is in show-only-chosen-stages-by-format.story.ui_e2e_spec.py beside this file."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from mamba import _it, after, before, context, description, it
from filter_page_browser import (
    BOUNDED_CONTEXT_MAP,
    CHECKOUT_FLOW,
    STORY_MAP,
    THIN_SLICE,
    FilterPageStack,
    choose_format,
    choose_stages,
    failures_shown,
    files_listed,
    format_said,
    graph_text,
    lead_with_files,
    nodes_drawn,
    open_every_entry,
    practices_on,
    settled,
    show_files,
    turn_practice,
)

NOTHING_CHOSEN = "Nothing is in the chosen stages, practices and formats."
NO_NODE = "The session's graph holds no node of the chosen stages, practices and formats"


def stories_and_scenarios(page) -> list[str]:
    return sorted(name for kind, name in open_every_entry(page) if kind in ("Story", "Scenario"))


def shows(page, wanted: list[str]) -> list[str]:
    """The stories and scenarios the Knowledge Graph draws, every entry opened, once they are wanted or the pane has had
    its time to follow the press."""
    return settled(lambda: stories_and_scenarios(page), lambda shown: shown == wanted)


def listed(page, is_wanted) -> list[str]:
    return settled(lambda: files_listed(page), is_wanted)


def colour_of(page, practice: str) -> tuple[str, str]:
    """The fill and the outline of the dot a practice's switch draws, in its colour."""
    return tuple(page.locator(".practice-toggle", has_text=practice).first.evaluate(
        "toggle => { const dot = getComputedStyle(toggle, '::before'); return [dot.backgroundColor, dot.borderColor] }"))


with description("Story: Show Only Chosen Stages And Fidelities In Every Open UI") as self:
    with before.all:
        self.stack = FilterPageStack()

    with after.all:
        if getattr(self, "stack", None) is not None:
            self.stack.close()

    with context("Scenario: Show only what the chosen stage writes in both panes"):
        with before.all:
            # Given checkout-flow's story Add Book is on the story map, with one scenario in its scenarios file
            # When the Person opens the guidance page with only Discovery chosen
            self.page = self.stack.open()
            choose_stages(self.page, "Discovery")
            show_files(self.page, "Session files")
            self.shown = settled(lambda: open_every_entry(self.page), lambda shown: ("Story", "Add Book") in shown)

        with after.all:
            self.page.close()

        with it("Then the Knowledge Graph app shows the story Add Book"):
            expect(self.shown).to(contain(("Story", "Add Book")))

        with it("But no scenario and no step"):
            expect([name for kind, name in self.shown if kind in ("Scenario", "Step")]).to(equal([]))

        with it("And the File Explorer lists the story map and no file of the story tests"):
            shown = listed(self.page, lambda files: STORY_MAP in files)
            expect([path for path in shown if path == STORY_MAP or path.startswith("story_tests")]).to(equal([STORY_MAP]))

    with context("Scenario: Turn Specification off while Implementation shows its story tests"):
        with before.all:
            # Given Discovery, Specification and Implementation are chosen, so the Knowledge Graph app shows the scenario
            # Add one book of Add Book's scenarios file and Remove the only book of Remove Book's story test
            self.page = self.stack.open()
            choose_stages(self.page, "Discovery", "Specification", "Implementation")
            self.before = shows(self.page, ["Add Book", "Add one book", "Remove Book", "Remove the only book"])
            # When the Person turns Specification off in the guidance panel
            choose_stages(self.page, "Discovery", "Implementation")

        with after.all:
            self.page.close()

        with it("Then the Knowledge Graph app no longer shows Add one book, and still shows Remove the only book under Remove Book"):
            expect((self.before, shows(self.page, ["Add Book", "Remove Book", "Remove the only book"]))).to(equal(
                (["Add Book", "Add one book", "Remove Book", "Remove the only book"], ["Add Book", "Remove Book", "Remove the only book"])))

    with context("Scenario: Turn Implementation off while Specification shows its scenarios"):
        with before.all:
            # Given Discovery, Specification and Implementation are chosen
            self.page = self.stack.open()
            choose_stages(self.page, "Discovery", "Specification", "Implementation")
            shows(self.page, ["Add Book", "Add one book", "Remove Book", "Remove the only book"])
            # When the Person turns Implementation off in the guidance panel
            choose_stages(self.page, "Discovery", "Specification")

        with after.all:
            self.page.close()

        with it("Then the Knowledge Graph app no longer shows Remove the only book, and still shows Add one book under Add Book"):
            expect(shows(self.page, ["Add Book", "Add one book", "Remove Book"])).to(equal(["Add Book", "Add one book", "Remove Book"]))

    with context("Scenario: Show only what a stage writes, under the stories it is of"):
        with before.all:
            # Given only Discovery is chosen, so the Knowledge Graph app shows the stories alone
            self.page = self.stack.open()
            choose_stages(self.page, "Discovery")
            self.before = shows(self.page, ["Add Book", "Remove Book"])
            # When the Person turns Implementation on and Discovery off in the guidance panel
            choose_stages(self.page, "Discovery", "Implementation")
            choose_stages(self.page, "Implementation")

        with after.all:
            self.page.close()

        with it("Then the Knowledge Graph app shows Remove the only book under its story Remove Book and its epics"):
            wanted = [("Epic", "Sell Books"), ("SubEpic", "Fill Cart"), ("Story", "Remove Book"), ("Scenario", "Remove the only book")]
            shown = settled(lambda: [each for each in open_every_entry(self.page) if each[0] in ("Epic", "SubEpic", "Story", "Scenario")], lambda now: now == wanted)
            expect((self.before, shown)).to(equal((["Add Book", "Remove Book"], wanted)))

    with context("Scenario: Show no node of a code file while markdown alone is chosen"):
        with before.all:
            # Given Discovery, Specification and Implementation are chosen, with the markdown and code formats on, which
            # the File Explorer as the parent allows
            self.page = self.stack.open()
            lead_with_files(self.page)
            choose_stages(self.page, "Discovery", "Specification", "Implementation")
            choose_format(self.page, "markdown", True)
            choose_format(self.page, "code", True)
            self.formats = (format_said(self.page, "markdown") != "Off", format_said(self.page, "code") != "Off")
            self.before = shows(self.page, ["Add Book", "Add one book", "Remove Book", "Remove the only book"])
            # When the Person turns the code format off in the guidance panel, leaving markdown alone
            choose_format(self.page, "code", False)

        with after.all:
            choose_format(self.page, "markdown", False)
            self.page.close()

        with it("Then the Knowledge Graph app shows Add one book and not Remove the only book"):
            expect((self.formats, self.before, shows(self.page, ["Add Book", "Add one book", "Remove Book"]))).to(equal(
                ((True, True), ["Add Book", "Add one book", "Remove Book", "Remove the only book"], ["Add Book", "Add one book", "Remove Book"])))

    with context("Scenario: A stage turned off hides its nodes and leaves the tree open as it was"):
        with before.all:
            # Given every file shows, Discovery and Specification are chosen, and the Person has opened the story Add
            # Book and its epics in the Knowledge Graph app, which shows the scenario Add one book under it
            self.page = self.stack.open()
            show_files(self.page, "All files")
            choose_stages(self.page, "Discovery", "Specification")
            self.before = shows(self.page, ["Add Book", "Add one book", "Remove Book"])
            # When the Person turns Specification off in the guidance panel
            choose_stages(self.page, "Discovery")

        with after.all:
            show_files(self.page, "Session files")
            self.page.close()

        with it("Then the Knowledge Graph app no longer shows Add one book, and Add Book and its epics stay open where they were"):
            shown = settled(lambda: nodes_drawn(self.page), lambda now: ("Scenario", "Add one book") not in now)
            still_open = self.page.locator('li[data-kind] > .tree-row button.tree-twist[aria-expanded="true"], li[data-kind] > section > .tree-row button.tree-twist[aria-expanded="true"]').evaluate_all(
                "twists => twists.map(twist => twist.closest('li').querySelector('.node-name').textContent)")
            expect((("Scenario", "Add one book") in shown, [name for name in ("Sell Books", "Fill Cart") if name in still_open])).to(equal((False, ["Sell Books", "Fill Cart"])))

        # Walked 2026-12-19: a whole read of the trees followed the press. The lead's card 9b39e3b56078 holds the cause.
        with _it("And the Knowledge Graph app reads none of its practice trees again, since the tree it holds already has every node left to show"):
            pass

    with context("Scenario: A stage turned on again shows the nodes the tree already holds"):
        # Walked 2026-12-19: the scenarios came back, after a whole read of the trees. The lead's card 9b39e3b56078.
        with _it("Then the Knowledge Graph app shows Add one book under Add Book again, without reading its practice trees"):
            pass

    with context("Scenario: A practice turned off leaves the Knowledge Graph app"):
        with before.all:
            # Given the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on
            self.page = self.stack.open()
            choose_stages(self.page, "Discovery")
            turn_practice(self.page, "DDD", False)
            self.roots = settled(lambda: graph_text(self.page), lambda said: "clean_engineering" in said and "stories" in said)
            # When the Person turns Clean Engineering off
            turn_practice(self.page, "CE", False)

        with after.all:
            turn_practice(self.page, "CE", True)
            turn_practice(self.page, "DDD", True)
            self.page.close()

        with it("Then the Knowledge Graph app holds only the Stories tree"):
            said = settled(lambda: graph_text(self.page), lambda now: "clean_engineering" not in now)
            expect(("clean_engineering" in self.roots, "clean_engineering" in said, "stories" in said)).to(equal((True, False, True)))

        with it("And the file list, switched back, lists only story-map.md"):
            # The story map fidelity writes the thin slice beside the story map, so the server may list it too.
            only_stories = lambda files: STORY_MAP in files and all(path in (STORY_MAP, THIN_SLICE) for path in files)
            expect(only_stories(listed(self.page, only_stories))).to(equal(True))

    with context("Scenario: Every practice turned off leaves the Knowledge Graph app with no tree"):
        with before.all:
            # Given the Knowledge Graph app shows checkout-flow's graph
            self.page = self.stack.open()
            choose_stages(self.page, "Discovery")
            self.before = settled(lambda: nodes_drawn(self.page), lambda shown: bool(shown))
            # When the Person turns every practice off
            for practice in ("Stories", "DDD", "CE"):
                turn_practice(self.page, practice, False)

        with after.all:
            for practice in ("Stories", "DDD", "CE"):
                turn_practice(self.page, practice, True)
            self.page.close()

        with it("Then the Knowledge Graph app holds no tree, since no practice reads the files listed"):
            said = settled(lambda: graph_text(self.page), lambda now: NO_NODE in now)
            expect((bool(self.before), practices_on(self.page), nodes_drawn(self.page), NO_NODE in said)).to(equal((True, [], [], True)))

        with it("But shows no failure"):
            expect(failures_shown(self.page)).to(equal([]))

    with context("Scenario: The Changed button keeps only the nodes of changed files, with nothing changed"):
        with before.all:
            # Given the Knowledge Graph app shows checkout-flow's graph, every file committed
            self.page = self.stack.open()
            choose_stages(self.page, "Discovery")
            self.before = settled(lambda: nodes_drawn(self.page), lambda shown: bool(shown))
            # When the Person narrows the files to those the branch changed
            show_files(self.page, "Changes")

        with after.all:
            show_files(self.page, "Session files")
            self.page.close()

        with it("Then the Knowledge Graph app says nothing is chosen, and draws no tree"):
            said = settled(lambda: graph_text(self.page), lambda now: NOTHING_CHOSEN in now)
            expect((bool(self.before), NOTHING_CHOSEN in said, nodes_drawn(self.page))).to(equal((True, True, [])))

    with context("Scenario: Show each practice as a toggle in its colour"):
        with before.all:
            # Given checkout-flow works on Stories and has DDD turned off
            self.page = self.stack.open()
            turn_practice(self.page, "DDD", False)
            # When the guidance page opens
            self.page.close()
            self.page = self.stack.open()

        with after.all:
            turn_practice(self.page, "DDD", True)
            self.page.close()

        with it("Then the top of the page shows a Stories toggle filled in Stories' colour, #6BCB77"):
            expect(colour_of(self.page, "Stories")).to(equal(("rgb(107, 203, 119)", "rgb(107, 203, 119)")))

        with it("And a DDD toggle drawn as an outline in DDD's colour, #6C5CE7"):
            expect(colour_of(self.page, "DDD")).to(equal(("rgba(0, 0, 0, 0)", "rgb(108, 92, 231)")))

    with context("Scenario: List only the files of the practices turned on"):
        with before.all:
            # Given the guidance page lists the files of Discovery, the stage of stories-story-map and ddd-bounded-context
            # But checkout-flow has DDD turned off
            self.page = self.stack.open()
            choose_stages(self.page, "Discovery")
            show_files(self.page, "Session files")
            turn_practice(self.page, "DDD", False)
            # When the guidance page opens
            self.page.close()
            self.page = self.stack.open()
            self.files = listed(self.page, lambda files: STORY_MAP in files and BOUNDED_CONTEXT_MAP not in files)

        with after.all:
            self.page.close()

        with it("Then it lists story-map.md"):
            expect(self.files).to(contain(STORY_MAP))

        with it("But not bounded-context-map.md"):
            expect(self.files).not_to(contain(BOUNDED_CONTEXT_MAP))

    with context("Scenario: Turn a practice on to show its files"):
        with before.all:
            # Given the guidance page shows the DDD toggle as an outline
            self.page = self.stack.open()
            self.was_on = "DDD" in practices_on(self.page)
            # When the Person turns DDD on
            turn_practice(self.page, "DDD", True)

        with after.all:
            self.page.close()

        with it("Then checkout-flow's session works on DDD, saved in its session.json"):
            saved = json.loads((self.stack.project / f".sessions/{CHECKOUT_FLOW}/session.json").read_text(encoding="utf-8"))
            expect((self.was_on, saved["practices"]["ddd"]["enabled"])).to(equal((False, True)))

        with it("And the DDD toggle fills in DDD's colour"):
            expect(colour_of(self.page, "DDD")).to(equal(("rgb(108, 92, 231)", "rgb(108, 92, 231)")))

        with it("And the File Explorer lists bounded-context-map.md beside story-map.md"):
            expect(listed(self.page, lambda files: BOUNDED_CONTEXT_MAP in files)).to(contain(BOUNDED_CONTEXT_MAP, STORY_MAP))

    with context("Scenario: Turn a practice off to hide its files"):
        with before.all:
            # Given the guidance page shows the Stories toggle filled
            self.page = self.stack.open()
            self.was_on = "Stories" in practices_on(self.page)
            # When the Person turns Stories off
            turn_practice(self.page, "Stories", False)

        with after.all:
            turn_practice(self.page, "Stories", True)
            self.page.close()

        with it("Then checkout-flow's session no longer works on Stories"):
            saved = json.loads((self.stack.project / f".sessions/{CHECKOUT_FLOW}/session.json").read_text(encoding="utf-8"))
            expect((self.was_on, saved["practices"]["stories"]["enabled"])).to(equal((True, False)))

        with it("And the Stories toggle shows as an outline"):
            expect(colour_of(self.page, "Stories")).to(equal(("rgba(0, 0, 0, 0)", "rgb(107, 203, 119)")))

        with it("And the File Explorer no longer lists story-map.md"):
            expect(listed(self.page, lambda files: STORY_MAP not in files)).not_to(contain(STORY_MAP))

    with context("Scenario: Turn a practice off before any stage is selected"):
        with before.all:
            # Given the guidance page lists the files of stories-story-map and ddd-bounded-context, and no stage is chosen
            self.page = self.stack.open()
            choose_stages(self.page)
            self.before = listed(self.page, lambda files: BOUNDED_CONTEXT_MAP in files)
            # When the Person turns DDD off
            turn_practice(self.page, "DDD", False)

        with after.all:
            turn_practice(self.page, "DDD", True)
            choose_stages(self.page, "Discovery")
            self.page.close()

        with it("Then the File Explorer lists story-map.md"):
            expect(listed(self.page, lambda files: BOUNDED_CONTEXT_MAP not in files)).to(contain(STORY_MAP))

        with it("But no longer bounded-context-map.md"):
            expect((BOUNDED_CONTEXT_MAP in self.before, BOUNDED_CONTEXT_MAP in files_listed(self.page))).to(equal((True, False)))

    with context("Scenario: Offer the design canvas under the diagram format while UX is on"):
        with before.all:
            # Given the session of ticket checkout-flow has UX on and its Specification stage selected
            self.page = self.stack.open()
            turn_practice(self.page, "UX", True)
            choose_stages(self.page, "Specification")
            # When the guidance panel shows its format chips
            self.said = settled(lambda: format_said(self.page, "diagram"), lambda said: bool(said))

        with after.all:
            turn_practice(self.page, "UX", False)
            choose_stages(self.page, "Discovery")
            self.page.close()

        with it("Then the diagram chip ◇ is among them, standing for drawio and claude_artifact"):
            # The chip names its group; the session's Format groups drawio and claude_artifact under it.
            chip = self.page.locator('.format-toggle[title^="diagram:"]')
            expect((chip.inner_text(), self.said)).to(equal(("◇", "Off")))
