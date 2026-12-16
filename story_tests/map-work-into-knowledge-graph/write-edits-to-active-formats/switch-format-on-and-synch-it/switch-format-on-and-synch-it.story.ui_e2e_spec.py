"""Switch Format On And Synch It in a real browser, on the board's server and a cdd server of the spec's own, over a
throwaway project: the Story UI's format badges beside a story map a person also edits by hand. An edit made after a
hand edit is made on top of it, both kept and the badge green. An edit of a story the person renamed by hand conflicts
with the hand edit: it waits in the change log, the badge red with the reason and the status saying the edit waits, the
file left as the person wrote it and nobody asked to keep or overwrite it. Clicking the badge while the name is still
changed keeps it red, saying the file no longer holds the story and that putting its name back clears it. Once the person
puts the name back, clicking the badge writes the edit (story-map.activate_format, graph.synch), keeping the later hand
edit too.

Scenarios: switch_format_on_and_synch_it_story.test.md beside this file: the markdown examples of "Each format's badge
shows how far it has written", "An edit made after a hand edit keeps both and leaves the badge green", "An edit that
conflicts with a hand edit waits and turns the badge red", "Synching from a red badge while the conflict is still there
keeps it red and says how to clear it" and "Synching from a red badge writes the edit once the conflict is gone". The drawio and whiteboard scenarios run in switch_format_on_and_synch_it_story.test.py.

This is the Flow A run of the change log's Story UI edit path, captured; story_map_edits_spec.py proves the same log,
hand edit and synch through the tools, and story-map-client.spec.tsx the badges against a stubbed server."""

import os
import shutil
import subprocess
import sys
import time
import urllib.parse
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from playwright.sync_api import sync_playwright

from harness.apps.app import Npm
from harness.mcp.spec_support import SpecServer
from space.kanban.board_app import APP_FOLDER, BOARD_SERVER, STORY_UI_FOLDER
from space.kanban.editor_apps_examples import free_port
from space.session.spec_support.spec_folders import SPEC_FOLDERS

MAP_FILE = ".context/story-map.md"
FIXTURE_MAP = STORY_UI_FOLDER.parent / "model" / "fixtures" / "repository-story-map" / "story-map.md"
HAND_NOTE = "<!-- a note the person wrote by hand -->"
SECOND_HAND_NOTE = "<!-- a second note the person wrote by hand -->"
NEW_STORY = "Retire Old Boards"
STORY = "Register Agent Operations"
STORY_RENAMED_BY_HAND = "Register Agent Operations By Hand"
STORY_RENAMED_IN_PAGE = "Register Operations Of An Agent"
STARTED_WITHIN_SECONDS = 60
SHOWN_MILLISECONDS = 60_000
# An edit answers at once; one unanswered after this is the "Saving forever" the change log ended.
ANSWERED_WITHIN_MILLISECONDS = 10_000
STOPPED_WITHIN_SECONDS = 5
WAITS_SAID = "waits in the change log: click its format's badge to write it"


class StoryUiNotBuilt(Exception):
    """npm run build left the Story UI without its built page."""

    def __init__(self, stderr: str) -> None:
        super().__init__(f"npm run build in {STORY_UI_FOLDER} failed: {stderr}")


def _git(folder: Path, *arguments: str) -> None:
    subprocess.run(["git", "-c", "user.email=spec@example.test", "-c", "user.name=spec", *arguments], cwd=folder, check=True, capture_output=True)


def _built() -> None:
    built = Npm().run(STORY_UI_FOLDER, "run", "build")
    if built.code != 0:
        raise StoryUiNotBuilt(built.stderr)


def _listening(origin: str, server: subprocess.Popen) -> None:
    """Wait until the board's server answers, failing with what it printed when it exits or never answers."""
    deadline = time.monotonic() + STARTED_WITHIN_SECONDS
    while time.monotonic() < deadline and server.poll() is None:
        try:
            urlopen(f"{origin}/story-map/", timeout=5).close()
            return
        except URLError:
            time.sleep(0.2)
    server.kill()
    raise RuntimeError(f"The board's server did not answer at {origin}: {server.communicate()[0]}")


def _badge(page, format: str):
    return page.locator(f'.format-badge:text-matches("^{format}")')


def _badge_shown(page, format: str) -> tuple[str, str]:
    """How the badge of format stands, as the class that colours it says, and the count of changes it shows, or none."""
    badge = _badge(page, format)
    return badge.get_attribute("class").replace("format-badge", "").strip(), "".join(badge.locator(".format-behind").all_text_contents())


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
    """Wait until the page has read the story map again, so its badges and cards show what the graph holds now."""
    for _ in range(2):
        page.wait_for_event("response", lambda response: response.url.endswith("/show"), timeout=SHOWN_MILLISECONDS)


def _status(page) -> str:
    """What the page's status says of the last edit."""
    return page.locator(".status-rail").inner_text().strip()


def _settled(page) -> None:
    """Wait until the page has taken the answer of its last edit, its status saying how the edit stands, not saving."""
    page.wait_for_function("() => !document.querySelector('.status-rail').innerText.includes('saving')", timeout=SHOWN_MILLISECONDS)


def _story_card(page, name: str):
    return page.locator(".story-card-header").filter(has_text=name).first


with description("Story: Switch Format On And Synch It") as self:
    with before.all:
        self.top = Path(SPEC_FOLDERS.made(prefix="badges-e2e-")).resolve()
        self.project = self.top / "project"
        (self.project / ".context").mkdir(parents=True)
        shutil.copy(FIXTURE_MAP, self.project / MAP_FILE)
        _git(self.project, "init", "-q")
        _git(self.project, "add", "-A")
        _git(self.project, "commit", "-qm", "the story map")
        self.cdd = SpecServer()
        self.cdd.start()
        _built()
        self.origin = f"http://127.0.0.1:{free_port()}"
        self.server = subprocess.Popen(BOARD_SERVER.command, cwd=APP_FOLDER, env={**os.environ, "BOARD_PORT": self.origin.rsplit(":", 1)[1]},
                                       stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
        _listening(self.origin, self.server)
        self.playwright = sync_playwright().start()
        self.browser = self.playwright.chromium.launch()
        self.page = self.browser.new_page(viewport={"width": 1600, "height": 900})
        query = urllib.parse.urlencode({"project": str(self.project), "file": MAP_FILE})
        self.page.goto(f"{self.origin}/story-map/?{query}")
        _badge(self.page, "markdown").wait_for(timeout=SHOWN_MILLISECONDS)

    with after.all:
        self.browser.close()
        self.playwright.stop()
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(self.server.pid)], capture_output=True) if sys.platform == "win32" else self.server.terminate()
        self.server.communicate(timeout=STOPPED_WITHIN_SECONDS)
        self.cdd.stop()
        shutil.rmtree(self.top, ignore_errors=True)

    with it("Scenario Outline: Each format's badge shows how far it has written | markdown | active and caught up | green"):
        expect(_badge(self.page, "markdown").get_attribute("class")).to(contain("caught-up"))

    with context("Scenario: An edit made after a hand edit keeps both and leaves the badge green"):
        with before.all:
            _note_added_by_hand(self.project / MAP_FILE, HAND_NOTE)
            self.page.get_by_title("Add Story", exact=True).first.click()
            self.page.keyboard.type(NEW_STORY)
            with _answered(self.page, "new-story"):
                self.page.keyboard.press("Enter")
            _shown_again(self.page)

        with it("Then the file holds the new story"):
            expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(f"--> {NEW_STORY}"))

        with it("And the file still holds the hand edit"):
            expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(HAND_NOTE))

        with it("And the markdown badge is green and shows no count"):
            expect(_badge_shown(self.page, "markdown")).to(equal(("caught-up", "")))

        with it("And nothing asks to keep or overwrite the hand edit"):
            expect(self.page.get_by_role("alertdialog").count()).to(equal(0))

    with context("Scenario: An edit that conflicts with a hand edit waits and turns the badge red"):
        with before.all:
            _story_card(self.page, STORY).locator(".type-label").dblclick()
            self.page.keyboard.type(STORY_RENAMED_IN_PAGE)
            # The page reads the map again every two seconds: the person saves the file just after one such read, so the
            # page still shows the story by the name it had.
            self.page.wait_for_event("response", lambda response: response.url.endswith("/show"), timeout=SHOWN_MILLISECONDS)
            _story_renamed_by_hand(self.project / MAP_FILE, STORY, STORY_RENAMED_BY_HAND)
            self.written_by_hand = (self.project / MAP_FILE).read_text(encoding="utf-8")
            with _answered(self.page, "rename") as self.renaming:
                self.page.keyboard.press("Enter")
            self.page.locator(".format-badge.failed").wait_for(timeout=SHOWN_MILLISECONDS)

        with it("Then the edit answers at once, never saving on and on"):
            expect((self.renaming.value.status, "saving" in self.page.locator(".status-rail").inner_text())).to(equal((200, False)))

        with it("And the markdown badge is red and shows 1"):
            expect(_badge_shown(self.page, "markdown")).to(equal(("failed", "1")))

        with it("And its tooltip says the file was changed by hand"):
            expect(_badge(self.page, "markdown").get_attribute("title")).to(contain("changed by hand"))

        with it("And the change log keeps the rename"):
            expect("".join(log.read_text(encoding="utf-8") for log in self.project.rglob("change-log.jsonl"))).to(contain(STORY_RENAMED_IN_PAGE))

        with it("And the file is left as the person changed it"):
            expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(equal(self.written_by_hand))

        with it("And nothing asks to keep or overwrite the hand edit"):
            expect(self.page.get_by_role("alertdialog").count()).to(equal(0))

        with it("And the status says the edit waits in the change log and to click its format's badge to write it, never that it is saved"):
            expect(_status(self.page)).to(equal(WAITS_SAID))

        with context("Scenario: Synching from a red badge while the conflict is still there keeps it red and says how to clear it"):
            with before.all:
                with _answered(self.page, "activate-format") as self.synching:
                    _badge(self.page, "markdown").click()
                self.page.locator(f'.format-badge.failed[title*="{STORY}"]').wait_for(timeout=SHOWN_MILLISECONDS)
                # The tooltip named the story already before the click, so wait for the page to take the synch's answer.
                _settled(self.page)

            with it("Then the markdown badge is still red and shows 1"):
                expect(_badge_shown(self.page, "markdown")).to(equal(("failed", "1")))

            with it("And its tooltip says the file was changed by hand and no longer holds the story's name, and that putting that name back writes the rename"):
                expect(_badge(self.page, "markdown").get_attribute("title")).to(contain("changed by hand", f"no longer holds {STORY}", f"put {STORY} back"))

            with it("And the status says the edit waits in the change log"):
                expect(_status(self.page)).to(equal(WAITS_SAID))

        with context("Scenario: Synching from a red badge writes the edit once the conflict is gone"):
            with before.all:
                _story_renamed_by_hand(self.project / MAP_FILE, STORY_RENAMED_BY_HAND, STORY)
                _note_added_by_hand(self.project / MAP_FILE, SECOND_HAND_NOTE)
                _badge(self.page, "markdown").click()
                self.page.locator(".format-badge.caught-up").wait_for(timeout=SHOWN_MILLISECONDS)

            with it("Then the file holds the new name"):
                expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(f"--> {STORY_RENAMED_IN_PAGE}"))

            with it("And the file still holds both hand edits"):
                expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(HAND_NOTE, SECOND_HAND_NOTE))

            with it("And the markdown badge is green and shows no count"):
                expect(_badge_shown(self.page, "markdown")).to(equal(("caught-up", "")))

            with it("And the page shows the story by its new name"):
                _story_card(self.page, STORY_RENAMED_IN_PAGE).wait_for(timeout=SHOWN_MILLISECONDS)
