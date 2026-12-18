"""Switch Format On And Synch It in a real browser, on a throwaway project: the guidance panel as the person meets it,
started from this checkout (guidance_page_browser.master_app), with the Story UI open as its pane beside a story map the
person also edits by hand. Each format's chip in the panel shows how far it has written (session.guidance_selection).
An edit made after a hand edit is made on top of it, both kept and the markdown chip showing no count. An edit of a story
the person renamed by hand conflicts with the hand edit: it waits in the change log, the markdown chip red with the
reason and the Story UI's status saying the edit waits, the file left as the person wrote it and nobody asked to keep or
overwrite it. Pressing the chip's count while the name is still changed keeps the chip red, its tooltip saying the file
no longer holds the story's name and that putting the name back writes the rename; once the person puts the name back,
pressing the count writes the edit (session.synch_format, graph.synch), keeping the later hand edit too.

Scenarios: switch_format_on_and_synch_it_story.test.md beside this file: the markdown examples of "Each format's chip
shows how far it has written", "An edit made after a hand edit keeps both and leaves the format's chip with no count",
"An edit that conflicts with a hand edit waits and turns the format's chip red", "Synching from a red chip while the
conflict is still there keeps it red and says how to clear it" and "Synching from a red chip writes the edit once the
conflict is gone". The diagram scenarios run in switch_format_on_and_synch_it_story.test.py.

This is the Flow A run of the change log's edit path from the Story UI pane, captured; story_map_edits_spec.py proves the
same log, hand edit and synch through the tools, and guidance-page.test.tsx the chips against a stubbed server."""
import shutil
import subprocess
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect
from guidance_page_browser import free_page_port, master_app, page_started
from mamba import after, before, context, description, it
from playwright.sync_api import sync_playwright

from harness.mcp.spec_support import SpecServer
from space.kanban.board_app import STORY_UI_FOLDER
from space.session.spec_support.spec_folders import SPEC_FOLDERS

MAP_FILE = ".context/story-map.md"
FIXTURE_MAP = STORY_UI_FOLDER.parent / "model" / "fixtures" / "repository-story-map" / "story-map.md"
HAND_NOTE = "<!-- a note the person wrote by hand -->"
SECOND_HAND_NOTE = "<!-- a second note the person wrote by hand -->"
NEW_STORY = "Retire Old Boards"
STORY = "Register Agent Operations"
STORY_RENAMED_BY_HAND = "Register Agent Operations By Hand"
STORY_RENAMED_IN_PAGE = "Register Operations Of An Agent"
SHOWN_MILLISECONDS = 60_000
# An edit answers at once; one unanswered after this is the "Saving forever" the change log ended.
ANSWERED_WITHIN_MILLISECONDS = 10_000
WAITS_SAID = "waits in the change log: press its format in the guidance panel to write it"


def _git(folder: Path, *arguments: str) -> None:
    subprocess.run(["git", "-c", "user.email=spec@example.test", "-c", "user.name=spec", *arguments], cwd=folder, check=True, capture_output=True)


def _chip(page, format: str):
    """The chip of format in the guidance panel."""
    return page.locator(".format-chip").filter(has=page.locator(f'.format-toggle[aria-label^="{format}:"]'))


def _count(page, format: str):
    """The count beside the chip of format: none while its format has written every change."""
    return _chip(page, format).locator(".format-standing")


def _chip_shown(page, format: str) -> tuple[str, str]:
    """How the chip of format stands, as the class that colours its count says, and the count it shows, or none."""
    count = _count(page, format)
    if not count.count():
        return "", ""
    return count.get_attribute("class").replace("format-standing", "").strip(), count.inner_text().strip()


def _note_added_by_hand(file: Path, note: str) -> None:
    """Add note at the end of file, as a person editing it in their editor does."""
    file.write_text(file.read_text(encoding="utf-8") + f"\n{note}\n", encoding="utf-8")


def _story_renamed_by_hand(file: Path, name: str, new_name: str) -> None:
    """Rename the story called name on its own heading line of file, as a person does in their editor."""
    lines = file.read_text(encoding="utf-8").split("\n")
    file.write_text("\n".join(line.replace(name, new_name) if line.startswith("### (S)") and line.rstrip().endswith(name) else line for line in lines), encoding="utf-8")


def _answered(page, operation: str):
    """The answer to the next call of operation the page makes, waited for no longer than an edit may take."""
    return page.expect_response(lambda response: response.url.endswith(f"/{operation}"), timeout=ANSWERED_WITHIN_MILLISECONDS)


def _shown_again(page) -> None:
    """Wait until the Story UI has read the story map again, so its cards show what the graph holds now."""
    for _ in range(2):
        page.wait_for_event("response", lambda response: response.url.endswith("/show"), timeout=SHOWN_MILLISECONDS)


def _status(story_ui) -> str:
    """What the Story UI's status says of the last edit."""
    return story_ui.locator(".status-rail").inner_text().strip()


def _story_card(story_ui, name: str):
    return story_ui.locator(".story-card-header").filter(has_text=name).first


with description("Story: Switch Format On And Synch It") as self:
    with before.all:
        self.top = Path(SPEC_FOLDERS.made(prefix="format-chips-e2e-")).resolve()
        self.project = self.top / "project"
        (self.project / ".context").mkdir(parents=True)
        shutil.copy(FIXTURE_MAP, self.project / MAP_FILE)
        _git(self.project, "init", "-q")
        _git(self.project, "add", "-A")
        _git(self.project, "commit", "-qm", "the story map")
        self.cdd = SpecServer()
        self.cdd.start()
        self.port = free_page_port()
        self.app = master_app(self.port)
        page_started(self.port)
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch()
        self.page = self.browser.new_page(viewport={"width": 1600, "height": 900})
        query = urllib.parse.urlencode({"project": str(self.project), "file": MAP_FILE})
        self.page.goto(f"http://localhost:{self.port}/?{query}")
        _chip(self.page, "markdown").wait_for(timeout=SHOWN_MILLISECONDS)
        # The Story UI is only ever shown as a pane of the guidance panel.
        story_ui_switch = self.page.get_by_role("group", name="Panes").get_by_role("button", name="Story UI")
        if story_ui_switch.get_attribute("aria-pressed") != "true":
            story_ui_switch.click()
        self.story_ui = self.page.frame_locator("iframe.story-ui-pane")
        _story_card(self.story_ui, STORY).wait_for(timeout=SHOWN_MILLISECONDS)

    with after.all:
        self.browser.close()
        self.playwright.stop()
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.app.pid)], capture_output=True) if sys.platform == "win32" else self.app.terminate()
        self.app.wait()
        self.cdd.stop()
        shutil.rmtree(self.top, ignore_errors=True)

    with it("Scenario Outline: Each format's chip shows how far it has written | markdown | active and caught up | no colour | no count"):
        expect(_chip_shown(self.page, "markdown")).to(equal(("", "")))

    with context("Scenario: An edit made after a hand edit keeps both and leaves the format's chip with no count"):
        with before.all:
            _note_added_by_hand(self.project / MAP_FILE, HAND_NOTE)
            self.story_ui.get_by_title("Add Story", exact=True).first.click()
            self.page.keyboard.type(NEW_STORY)
            with _answered(self.page, "new-story"):
                self.page.keyboard.press("Enter")
            _shown_again(self.page)

        with it("Then the file holds the new story"):
            expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(f"--> {NEW_STORY}"))

        with it("And the file still holds the hand edit"):
            expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(HAND_NOTE))

        with it("And the markdown format's chip shows no count"):
            expect(_chip_shown(self.page, "markdown")).to(equal(("", "")))

        with it("And nothing asks to keep or overwrite the hand edit"):
            expect(self.story_ui.get_by_role("alertdialog").count()).to(equal(0))

    with context("Scenario: An edit that conflicts with a hand edit waits and turns the format's chip red"):
        with before.all:
            _story_card(self.story_ui, STORY).locator(".type-label").dblclick()
            self.page.keyboard.type(STORY_RENAMED_IN_PAGE)
            # The page reads the map again every two seconds: the person saves the file just after one such read, so the
            # page still shows the story by the name it had.
            self.page.wait_for_event("response", lambda response: response.url.endswith("/show"), timeout=SHOWN_MILLISECONDS)
            _story_renamed_by_hand(self.project / MAP_FILE, STORY, STORY_RENAMED_BY_HAND)
            self.written_by_hand = (self.project / MAP_FILE).read_text(encoding="utf-8")
            with _answered(self.page, "rename") as self.renaming:
                self.page.keyboard.press("Enter")
            _chip(self.page, "markdown").locator(".format-standing.is-failed").wait_for(timeout=SHOWN_MILLISECONDS)

        with it("Then the edit answers at once, never saving on and on"):
            expect((self.renaming.value.status, "saving" in _status(self.story_ui))).to(equal((200, False)))

        with it("And the markdown format's chip is red and shows 1"):
            expect(_chip_shown(self.page, "markdown")).to(equal(("is-failed", "1")))

        with it("And its tooltip says the file was changed by hand"):
            expect(_count(self.page, "markdown").get_attribute("title")).to(contain("changed by hand"))

        with it("And the change log keeps the rename"):
            expect("".join(log.read_text(encoding="utf-8") for log in self.project.rglob("change-log.jsonl"))).to(contain(STORY_RENAMED_IN_PAGE))

        with it("And the file is left as the person changed it"):
            expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(equal(self.written_by_hand))

        with it("And nothing asks to keep or overwrite the hand edit"):
            expect(self.story_ui.get_by_role("alertdialog").count()).to(equal(0))

        with it("And the status says the edit waits in the change log and to press its format's count in the guidance panel to write it, never that it is saved"):
            expect(_status(self.story_ui)).to(equal(WAITS_SAID))

        with context("Scenario: Synching from a red chip while the conflict is still there keeps it red and says how to clear it"):
            with before.all:
                with _answered(self.page, "synch-format") as self.synching:
                    _count(self.page, "markdown").click()
                _chip(self.page, "markdown").locator(f'.format-standing.is-failed[title*="{STORY}"]').wait_for(timeout=SHOWN_MILLISECONDS)

            with it("Then the markdown format's chip is still red and shows 1"):
                expect(_chip_shown(self.page, "markdown")).to(equal(("is-failed", "1")))

            with it("And its tooltip says the file was changed by hand and no longer holds the story's name, and that putting that name back writes the rename"):
                expect(_count(self.page, "markdown").get_attribute("title")).to(contain("changed by hand", f"no longer holds {STORY}", f"put {STORY} back"))

            with it("And the status says the edit waits in the change log"):
                expect(_status(self.story_ui)).to(equal(WAITS_SAID))

        with context("Scenario: Synching from a red chip writes the edit once the conflict is gone"):
            with before.all:
                _story_renamed_by_hand(self.project / MAP_FILE, STORY_RENAMED_BY_HAND, STORY)
                _note_added_by_hand(self.project / MAP_FILE, SECOND_HAND_NOTE)
                _count(self.page, "markdown").click()
                _count(self.page, "markdown").wait_for(state="detached", timeout=SHOWN_MILLISECONDS)

            with it("Then the file holds the new name"):
                expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(f"--> {STORY_RENAMED_IN_PAGE}"))

            with it("And the file still holds both hand edits"):
                expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(HAND_NOTE, SECOND_HAND_NOTE))

            with it("And the markdown format's chip shows no count"):
                expect(_chip_shown(self.page, "markdown")).to(equal(("", "")))

            with it("And the page shows the story by its new name"):
                _story_card(self.story_ui, STORY_RENAMED_IN_PAGE).wait_for(timeout=SHOWN_MILLISECONDS)
