"""Show Only Chosen Formats In Every Open UI in a real browser, on the master app served for real
(filter_page_browser.FilterPageStack): the scenarios walked by hand on 2026-12-19
(.sessions/graph-fixes/walks/interact-with-generated-content-using-guidance-panel/show-only-chosen-formats-in-every-open-ui/verdicts.md),
step for step with the walk's checks.

Each example opens the guidance page on checkout-flow, whose story map is written in markdown and in drawio, with
Session files chosen, since All files lists every file whatever the formats, and the File Explorer the parent the other
panes follow, since only then can two formats be chosen together. A press on the chat bar is posted to the session's
formats.enable, as the chat bar's press reaches it. What the Knowledge Graph app holds is read from the
filter the pane reads its trees with (the session's graph-filter).

Scenarios: the story's section of filter_all_uis_by_format_story.test.md, one folder up."""

import sys
import time
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect
from mamba import after, before, context, description, it
from filter_page_browser import CHECKOUT_FLOW, STORY_MAP, FilterPageStack, choose_format, files_listed, format_said, lead_with_files, settled, show_files

DRAWING = ".context/story-map.drawio"
DRAWING_TEXT = "<mxfile><diagram><mxGraphModel><root/></mxGraphModel></diagram></mxfile>\n"
POSTED = """async ([url, body]) => {
    const answer = await fetch(url, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) });
    return [answer.status, await answer.json()];
}"""


def session_url(stack: FilterPageStack, route: str, resource: str = "session") -> str:
    """Where the page posts route of checkout-flow's resource, the session or one of its own, such as its formats."""
    session_file = (stack.project / ".sessions" / CHECKOUT_FLOW / "session.json").as_posix()
    return f"/api/{resource}/{urllib.parse.quote(session_file, safe='')}/{route}"


def opened(formats: tuple[str, ...]) -> tuple[FilterPageStack, object]:
    """checkout-flow's page with its story map in markdown and drawio, Session files chosen, the File Explorer the parent,
    and exactly the format groups formats chosen."""
    stack = FilterPageStack(more_files={DRAWING: DRAWING_TEXT})
    page = stack.open()
    lead_with_files(page)
    show_files(page, "Session files")
    for label in ("markdown", "diagram"):
        choose_format(page, label, label in formats)
    return stack, page


def story_map_files(page) -> list[str]:
    return [path for path in files_listed(page) if path in (STORY_MAP, DRAWING)]


def listed_as(page, expected: list[str]) -> list[str]:
    return settled(lambda: story_map_files(page), lambda now: now == expected)


with description("Story: Show Only Chosen Formats In Every Open UI") as self:
    with context("Scenario: Show only the files of the format chosen in every open pane"):
        with before.all:
            # Given checkout-flow's story map is written in markdown and in drawio
            # And the File Explorer and the Knowledge Graph app are open, with the markdown and diagram formats chosen
            self.stack, self.page = opened(("markdown", "diagram"))
            self.given = listed_as(self.page, [STORY_MAP, DRAWING])
            # When the Person turns the diagram format off in the guidance panel
            choose_format(self.page, "diagram", False)
            self.listed = listed_as(self.page, [STORY_MAP])

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the File Explorer lists story-map.md"):
            expect((self.given, STORY_MAP in self.listed)).to(equal(([STORY_MAP, DRAWING], True)))

        with it("But not story-map.drawio"):
            expect(DRAWING in self.listed).to(equal(False))

        with it("And the Knowledge Graph app holds only the nodes read from story-map.md"):
            status, narrowed = self.page.evaluate(POSTED, [session_url(self.stack, "graph-filter"), {}])
            expect((status, narrowed["formats"], [path for path in narrowed["written_in"] if path.startswith(".context/story-map")])).to(equal((200, ["markdown"], [STORY_MAP])))

    with context("Scenario: Turn a format back on to show its files again"):
        with before.all:
            # Given the File Explorer lists story-map.md and not story-map.drawio, with only the markdown format chosen
            self.stack, self.page = opened(("markdown",))
            self.given = listed_as(self.page, [STORY_MAP])
            # When the Person turns the diagram format on in the guidance panel
            choose_format(self.page, "diagram", True)

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the File Explorer lists story-map.md and story-map.drawio"):
            expect((self.given, listed_as(self.page, [STORY_MAP, DRAWING]))).to(equal(([STORY_MAP], [STORY_MAP, DRAWING])))

    with context("Scenario: Show a format turned off on the chat bar in every open pane"):
        with before.all:
            # Given the File Explorer lists story-map.md and story-map.drawio
            self.stack, self.page = opened(("markdown", "diagram"))
            self.given = listed_as(self.page, [STORY_MAP, DRAWING])
            # When the Person turns the diagram format off on the chat bar
            self.pressed_at = time.monotonic()
            self.status, _ = self.page.evaluate(POSTED, [session_url(self.stack, "enable", "formats"), {"name": "diagram", "is_enabled": False}])
            self.chip = settled(lambda: format_said(self.page, "diagram"), lambda said: said == "Off", seconds=1)
            self.chip_seconds = time.monotonic() - self.pressed_at

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then within a second, with no press in the guidance panel or the File Explorer, the guidance panel shows diagram not chosen"):
            expect((self.given, self.status, self.chip, self.chip_seconds < 1.5)).to(equal(([STORY_MAP, DRAWING], 200, "Off", True)))

        with it("And the File Explorer no longer lists story-map.drawio"):
            # The walk saw it follow only after 16.5 s: the scenario's second is held here, so this fails until the File
            # Explorer follows a press as fast as the chip does.
            listed = settled(lambda: story_map_files(self.page), lambda now: DRAWING not in now, seconds=1)
            expect(listed).to(equal([STORY_MAP]))

    with context("Scenario: Open a pane on the formats already chosen"):
        with before.all:
            # Given only the markdown format is chosen for checkout-flow
            self.stack, self.page = opened(("markdown",))
            listed_as(self.page, [STORY_MAP])
            # But the File Explorer pane is off
            switch = self.page.locator('button[title^="File Explorer:"]').first
            switch.click()
            self.off = settled(lambda: switch.get_attribute("title"), lambda title: ": off" in title)
            # When the Person turns the File Explorer pane on
            switch.click()

        with after.all:
            if getattr(self, "stack", None) is not None:
                self.stack.close()

        with it("Then the File Explorer lists story-map.md"):
            expect((": off" in self.off, STORY_MAP in listed_as(self.page, [STORY_MAP]))).to(equal((True, True)))

        with it("But not story-map.drawio"):
            expect(DRAWING in story_map_files(self.page)).to(equal(False))
