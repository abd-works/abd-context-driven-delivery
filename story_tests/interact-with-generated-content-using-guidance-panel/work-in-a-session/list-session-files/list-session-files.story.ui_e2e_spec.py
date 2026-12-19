"""List Session Files in a real browser, on the master app served for real, step for step as the walk of 2026-12-19 drove
it (.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/list-session-files/), with the same
checks: the panel's three files choices, All files, Session files and Changes, and what the File Explorer and the
Knowledge Graph show for each.

The walked scenarios run on checkout-flow (filter_page_browser.FilterPageStack), whose project also holds a note and a
class of no fidelity and a picture: Discovery alone chosen, Stories, DDD and Clean Engineering on. The scenarios the walk
could not make on the live checkout, a file renamed on disk, another project and a plain folder with no git, run on
projects of their own (files_app_browser.FilesStack), as the walk named. A scenario neither could make is pending, with the
walk's reason first.

Scenarios: list_session_files_story.test.md beside this file."""

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from mamba import _context, after, before, context, description, it

from files_app_browser import (
    DESIGN_REVIEW,
    DIAGRAM,
    PLAIN_MAP,
    PLAIN_NOTE,
    PLAIN_SKETCH,
    PLAIN_WORK,
    SHOWN_MILLISECONDS,
    WHITEBOARD,
    FilesStack,
    folders_opened_to,
)
from files_app_browser import settled as settled_within
from filter_page_browser import (
    SCENARIOS,
    STORY_MAP,
    FilterPageStack,
    choose_format,
    files_listed,
    format_said,
    open_every_entry,
    settled,
    show_files,
)

# Seed: beside checkout-flow's own files, a note and a class no fidelity declares, and a picture.
NOTE = "notes/plain.txt"
ORDER = "src/order.py"
PICTURE = "docs/first.png"
MORE_FILES = {NOTE: "a note\n", ORDER: "class Order:\n    def count(self) -> int:\n        return 0\n", PICTURE: "not a real picture\n"}
# Interaction: the name order.py is given on disk after the page listed it.
BASKET = "src/basket.py"


def files_shown_chosen(page) -> list[str]:
    """The names of the panel's files choices that are pressed: All files, Session files or Changes."""
    return page.locator('.files-shown-toggle[aria-pressed="true"]').evaluate_all("chips => chips.map(chip => chip.getAttribute('aria-label'))")


def choose_files(page, which: str) -> None:
    """Has which files the panes show chosen, pressing its chip only when another is chosen: a chip pressed while chosen
    goes back to Session files."""
    if files_shown_chosen(page) != [which]:
        show_files(page, which)
    settled(lambda: files_shown_chosen(page), lambda chosen: chosen == [which])


def listed_once(page, has, has_not=()) -> list[str]:
    """What the File Explorer lists once it holds every path of has and none of has_not, or after the panes' wait: a press
    is drawn once the session has saved it and the panes have read again."""
    return settled(lambda: files_listed(page), lambda shown: all(path in shown for path in has) and not any(path in shown for path in has_not))


def on_disk_once(page, expected: list[str]) -> list[str]:
    """The paths of the files on disk the File Explorer lists, in its list view, sorted, once they are expected or after the
    panes' wait; a file the session's fidelities declare and nobody wrote yet is marked not generated and left out."""
    files_listed(page)
    read = lambda: sorted(page.locator('section.pane[aria-label="File Explorer"] .file-entry:not(.is-missing)').evaluate_all("entries => entries.map(entry => entry.title.split(':')[0])"))
    return settled(read, lambda shown: shown == sorted(expected))


def names_drawn(page) -> list[str]:
    """The name of every entry the Knowledge Graph draws, every entry opened as a person opens each in turn."""
    return [name for _, name in open_every_entry(page)]


with description("Story: List Session Files") as self:
    with context("on checkout-flow, Discovery alone chosen, its project holding a note, a class and a picture of no fidelity"):
        with before.all:
            self.stack = FilterPageStack(more_files=MORE_FILES)

        with after.all:
            self.stack.close()

        # First, while nobody has chosen which files the panes show.
        with context("Scenario: Start on Session files in every pane"):
            with before.all:
                # Given nobody chose which files checkout-flow's panes show, and only Discovery is chosen
                # When the Person opens the guidance page
                self.page = self.stack.open()
                self.files = listed_once(self.page, has=[STORY_MAP])

            with after.all:
                self.page.close()

            with it("Then the guidance panel shows Session files chosen"):
                expect(files_shown_chosen(self.page)).to(equal(["Session files"]))

            with it("And the File Explorer lists the story map, which Discovery writes"):
                expect(self.files).to(contain(STORY_MAP))

            with it("But not src/order.py, which it does not"):
                expect(self.files).not_to(contain(ORDER))

            with it("And the Knowledge Graph app does not show the class Order"):
                expect(names_drawn(self.page)).not_to(contain("Order"))

        with context("Scenario: List all files, then the session's files"):
            with before.all:
                # Given the guidance panel has Discovery chosen, and the session's root holds the story map, the scenarios
                # file of Specification, and a note and a class of no fidelity
                self.page = self.stack.open()
                listed_once(self.page, has=[STORY_MAP])
                # When the Person presses All files in the guidance panel
                show_files(self.page, "All files")
                self.all_files = listed_once(self.page, has=[STORY_MAP, SCENARIOS, NOTE, ORDER])
                # When the Person presses Session files
                show_files(self.page, "Session files")
                self.session_files = listed_once(self.page, has=[STORY_MAP], has_not=[SCENARIOS, NOTE, ORDER])

            with after.all:
                self.page.close()

            with it("Then the File Explorer lists the story map, the scenarios file, the note and the class"):
                expect(self.all_files).to(contain(STORY_MAP, SCENARIOS, NOTE, ORDER))

            with it("And lists the scenarios file though its stage is not chosen"):
                expect(self.all_files).to(contain(SCENARIOS))

            with it("Then with Session files the File Explorer lists the story map"):
                expect(self.session_files).to(contain(STORY_MAP))

            with it("And leaves out the scenarios file, the note and the class, of no chosen stage"):
                expect([path for path in (SCENARIOS, NOTE, ORDER) if path in self.session_files]).to(equal([]))

        with context("Scenario: List every file whatever formats are chosen"):
            with before.all:
                # Given the guidance panel has Discovery chosen and the code format off: Discovery offers no code chip,
                # which the panel then says nothing of
                self.page = self.stack.open()
                listed_once(self.page, has=[STORY_MAP])
                if format_said(self.page, "code"):
                    choose_format(self.page, "code", False)
                self.code_said = format_said(self.page, "code")
                # When the Person presses All files
                show_files(self.page, "All files")
                self.files = listed_once(self.page, has=[STORY_MAP, ORDER, PICTURE])

            with after.all:
                self.page.close()

            with it("should have the code format off or not offered"):
                expect(self.code_said in ("", "Off")).to(equal(True))

            with it("Then the File Explorer lists every file of the session's folders, its code and pictures too"):
                expect([path for path in (STORY_MAP, SCENARIOS, NOTE, ORDER, PICTURE) if path not in self.files]).to(equal([]))

        with context("Scenario: Show all files in every pane"):
            with before.all:
                # Given only Discovery is chosen, so neither pane shows src/order.py
                self.page = self.stack.open()
                choose_files(self.page, "Session files")
                listed_once(self.page, has=[STORY_MAP], has_not=[ORDER])
                self.before_press = names_drawn(self.page)
                # When the Person presses All files in the guidance panel
                show_files(self.page, "All files")
                self.files = listed_once(self.page, has=[STORY_MAP, ORDER])
                self.drawn = settled(lambda: names_drawn(self.page), lambda names: "Order" in names)

            with after.all:
                self.page.close()

            with it("should show no class Order in the Knowledge Graph before the press"):
                expect(self.before_press).not_to(contain("Order"))

            with it("Then the File Explorer lists src/order.py and the story map"):
                expect(self.files).to(contain(ORDER, STORY_MAP))

            with it("And the Knowledge Graph app shows the class Order"):
                expect(self.drawn).to(contain("Order"))

        with context("Scenario: Keep the files chosen after a reload"):
            with before.all:
                # Given the Person chose All files in the guidance panel
                self.page = self.stack.open()
                choose_files(self.page, "All files")
                self.saved = settled(lambda: self.stack.session_record.get("guidance", {}).get("files_shown"), lambda chosen: chosen == "all")
                # When the Person loads the page again
                self.page.reload()
                self.page.locator(".practice-toggle").first.wait_for()
                self.chosen = settled(lambda: files_shown_chosen(self.page), lambda chosen: chosen == ["All files"])

            with after.all:
                self.page.close()

            with it("should have saved All files in checkout-flow's session before the reload"):
                expect(self.saved).to(equal("all"))

            with it("Then the guidance panel shows All files chosen"):
                expect(self.chosen).to(equal(["All files"]))

        # Last on this project, since it renames a file on disk. Not walked on the live checkout, where it would rename a
        # file others work on.
        with context("Scenario: List the files again on each press"):
            with before.all:
                # Given the File Explorer lists src/order.py with All files chosen, and order.py was renamed basket.py on
                # disk since the page opened
                self.page = self.stack.open()
                choose_files(self.page, "All files")
                listed_once(self.page, has=[ORDER])
                (self.stack.project / ORDER).rename(self.stack.project / BASKET)
                # When the Person presses Session files, then All files again
                show_files(self.page, "Session files")
                show_files(self.page, "All files")
                self.files = listed_once(self.page, has=[BASKET], has_not=[ORDER])

            with after.all:
                self.page.close()
                (self.stack.project / BASKET).rename(self.stack.project / ORDER)

            with it("Then the File Explorer lists src/basket.py"):
                expect(self.files).to(contain(BASKET))

            with it("And lists src/order.py no longer as a file to open"):
                expect(self.files).not_to(contain(ORDER))

    # Pending, not walked (walk of 2026-12-19): the session held no published canvas, and Changes listed none of its 14
    # changed files, all of no chosen fidelity. Proof today: panel/apps/guidance_panel/shared/files/file-bar.spec.ts,
    # 'should keep a published design canvas in This session, which opens at its link'.
    with _context("Scenario: Keep a published design canvas"):
        with it("Then the File Explorer lists the design canvas alone, which opens at its link"):
            pass

    # Not walked on the live checkout, which needs a second project and the draw.io viewer.
    with context("opened on another project"):
        with before.all:
            self.stack = FilesStack.on_another_project()

        with after.all:
            self.stack.close()

        with context("Scenario: List the story map files of another project"):
            with before.all:
                # Given the guidance page is opened on another project, its link naming design-review's stories-story-map
                self.page = self.stack.open(DESIGN_REVIEW)
                # When the Person presses Session files: All files lists only the files on disk, so a story map file not
                # generated yet is listed among the session's files alone
                self.page.get_by_role("button", name="Session files", exact=True).click()
                folders_opened_to(self.page, DIAGRAM)
                self.page.locator(f'button.file-entry[title^="{DIAGRAM}"]').wait_for(timeout=SHOWN_MILLISECONDS)

            with after.all:
                self.page.close()

            with it("Then the File Explorer lists that project's story-map.drawio and story-map.whiteboard as the story map files on disk, not a file of the CDD checkout"):
                # The page lists the files again as the session's guidance selection arrives, drawing no entry meanwhile.
                shown = settled_within(lambda: self.page.locator("button.file-entry:not(.is-missing)").evaluate_all("entries => entries.map(entry => entry.title)"), bool)
                expect(shown).to(equal([DIAGRAM, f"{WHITEBOARD}: opens its board in Claude"]))

            with it("And marks the story map files it does not hold, such as thin-slice.whiteboard, as not generated yet"):
                missing = self.page.locator('button.file-entry.is-missing[title="design/.context/thin-slice.whiteboard: not generated yet"]')
                expect(settled_within(missing.count, bool)).to(equal(1))

    # Not walked on the live checkout, which is a git repository.
    with context("opened on a plain folder, no git repository"):
        with before.all:
            self.stack = FilesStack.in_a_plain_folder()

        with after.all:
            self.stack.close()

        with context("Scenario: List this session's own files in a folder with no git"):
            with before.all:
                # Given the guidance page is opened on a project in a plain folder, with no git repository, holding its
                # story map, the session's sketch and a note of no fidelity
                self.page = self.stack.open(PLAIN_WORK)
                # When the Person presses Session files
                choose_files(self.page, "Session files")
                self.files = on_disk_once(self.page, [PLAIN_SKETCH, PLAIN_MAP])

            with after.all:
                self.page.close()

            with it("Then the File Explorer lists story-map.md, the file the session's story map fidelity declares, and the session's sketch"):
                expect(self.files).to(contain(PLAIN_MAP, PLAIN_SKETCH))

            with it("And leaves out plain.txt"):
                expect(self.files).not_to(contain(PLAIN_NOTE))

        with context("Scenario: List this session's files of the plain folder the page's link names"):
            with before.all:
                # Given the guidance page is opened on a plain folder, its link naming plain-work's stories-story-map
                self.page = self.stack.open(PLAIN_WORK)
                # When the Person presses Session files
                choose_files(self.page, "Session files")
                self.files = on_disk_once(self.page, [PLAIN_SKETCH, PLAIN_MAP])

            with after.all:
                self.page.close()

            with it("Then the File Explorer lists .context/plain-work-sketch.md and .context/story-map.md"):
                # Beside them it marks the story map fidelity's thin slice as not generated yet, a file not on disk.
                expect(self.files).to(equal([PLAIN_SKETCH, PLAIN_MAP]))
