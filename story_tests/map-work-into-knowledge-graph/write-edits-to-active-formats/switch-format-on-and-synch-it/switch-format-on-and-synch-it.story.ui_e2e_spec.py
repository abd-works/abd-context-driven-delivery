"""Switch Format On And Synch It in a real browser, on the board's server and a cdd server of the spec's own, over a
throwaway project: the Story UI's format badges, an edit made after the story map's file was changed by hand waiting
in the change log with no question about keeping or overwriting the hand edit, markdown's badge red with the reason,
and clicking it writing the change (story-map.activate_format, graph.synch), keeping the hand edit and the edit both.

Scenarios: switch_format_on_and_synch_it_story.test.md beside this file. The markdown rows of "Each format's badge
shows how far it has written", and "Switching a format on writes every change it missed" for markdown; the drawio
rows wait for drawio to write a story map node's lines (increment 13, Drawings Follow Every Edit).

This is the Flow A run of the change log's Story UI edit path, captured; story_map_edits_spec.py proves the same log,
hand edit and synch through the tools, and story-map-client.spec.tsx the badges against a stubbed server."""

import os
import shutil
import subprocess
import sys
import tempfile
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

MAP_FILE = ".context/story-map.md"
FIXTURE_MAP = STORY_UI_FOLDER.parent / "model" / "fixtures" / "repository-story-map" / "story-map.md"
HAND_NOTE = "<!-- a note the person wrote by hand -->"
NEW_STORY = "Retire Old Boards"
STARTED_WITHIN_SECONDS = 60
SHOWN_MILLISECONDS = 60_000
# An edit answers at once; a status still saving after this is the "Saving forever" the change log ended.
ANSWERED_WITHIN_MILLISECONDS = 10_000
STOPPED_WITHIN_SECONDS = 5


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


def _hand_edited(file: Path) -> None:
    """Add HAND_NOTE at the end of file, as a person editing it in their editor does."""
    file.write_text(file.read_text(encoding="utf-8") + f"\n{HAND_NOTE}\n", encoding="utf-8")


def _badge(page, format: str):
    return page.locator(f'.format-badge:text-matches("^{format}")')


with description("Story: Switch Format On And Synch It") as self:
    with before.all:
        self.top = Path(tempfile.mkdtemp(prefix="cdd-badges-e2e-")).resolve()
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

    with context("Scenario Outline: Each format's badge shows how far it has written | markdown | active, its last write failed | red"):
        with before.all:
            _hand_edited(self.project / MAP_FILE)
            self.page.get_by_title("Add Story", exact=True).first.click()
            self.page.keyboard.type(NEW_STORY)
            self.page.keyboard.press("Enter")
            self.page.locator(".format-badge.failed").wait_for(timeout=SHOWN_MILLISECONDS)

        with it("Then the edit answers at once, waiting in the change log, never saving on and on"):
            self.page.locator(".status-rail").get_by_text("waits in the change log", exact=False).wait_for(timeout=ANSWERED_WITHIN_MILLISECONDS)
            expect(self.page.locator(".status-rail").inner_text()).to(contain("waits in the change log"))

        with it("And nothing asks to keep or overwrite the hand edit"):
            expect(self.page.get_by_role("alertdialog").count()).to(equal(0))

        with it("And the markdown badge is red, its tooltip saying the file was changed by hand"):
            expect(_badge(self.page, "markdown").get_attribute("title")).to(contain("changed by hand"))

        with it("But the file is left as the person changed it"):
            expect(NEW_STORY in (self.project / MAP_FILE).read_text(encoding="utf-8")).to(equal(False))

        with context("Scenario: Switching a format on writes every change it missed"):
            with before.all:
                _badge(self.page, "markdown").click()
                self.page.locator(".format-badge.caught-up").wait_for(timeout=SHOWN_MILLISECONDS)

            with it("Then the markdown badge shows caught up"):
                expect(_badge(self.page, "markdown").get_attribute("class")).to(contain("caught-up"))

            with it("And the file holds the change"):
                expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(NEW_STORY))

            with it("And the file keeps the hand edit"):
                expect((self.project / MAP_FILE).read_text(encoding="utf-8")).to(contain(HAND_NOTE))
