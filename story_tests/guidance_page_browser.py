"""The guidance page as a person meets it, every part of it the spec's own: the master app started from this checkout as
its chat starts it, the cdd server it asks, the repository abd-cdd with graph-fixes' real git worktree beside it
(guidance_page_project), and Chromium. The e2e specs of the stories under Arrange Panes open it."""

from __future__ import annotations

import os
import shutil
import socket
import subprocess
import time
import urllib.parse
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

from guidance_page_project import GRAPH_FIXES, MAIN, REPO, write_graph_fixes, write_story_map
from harness.mcp.cdd_home import CDD_HOME_ENV
from harness.mcp.spec_support import SpecServer
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_APP = Path(__file__).resolve().parents[1] / "panel" / "apps" / "guidance_panel"
# The Story UI pane frames the Story UI's built page, which the page's web server serves as built (story-map-routes'
# storyMapBuild) and git does not keep: it is built again from this checkout, so the pane shows the code under test.
_STORY_UI = _APP.parent / "story_ui"
# The page's port and the web server's, as ports.json gives the first of each: the web server's moves with the page's.
WEB_BELOW_PAGE = 5173 - 3000
STARTS_WITHIN_SECONDS = 60
# The first read of a graph builds it on a cold server.
GRAPH_READ_MILLISECONDS = 60_000


def is_free(port: int) -> bool:
    with socket.socket() as probe:
        try:
            probe.bind(("127.0.0.1", port))
        except OSError:
            return False
    return True


def answers(port: int) -> bool:
    """Whether a server takes connections on port. A bind on 127.0.0.1 cannot tell: on Windows it succeeds while another
    process listens on every address, as both the master app's servers do."""
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1):
            return True
    except OSError:
        return False


def free_page_port() -> int:
    """A port free for the page whose web server's port is free too."""
    while True:
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            page = probe.getsockname()[1]
        if is_free(page) and is_free(page - WEB_BELOW_PAGE) and not answers(page - WEB_BELOW_PAGE):
            return page


def master_app(port: int, **environment: str) -> subprocess.Popen:
    """The master app's process, its page on port and its calls on the spec's own cdd server, with environment added to
    this process's; shell=False, so ending this one process ends both the servers it runs."""
    command = ["node", "--import", "tsx", "start.ts", "--port", str(port), "--cdd-home", os.environ[CDD_HOME_ENV]]
    return subprocess.Popen(command, cwd=_APP, env={**os.environ, **environment}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, shell=False)


def page_started(port: int) -> None:
    """Returns once the master app's two servers answer."""
    deadline = time.monotonic() + STARTS_WITHIN_SECONDS
    while time.monotonic() < deadline:
        if answers(port) and answers(port - WEB_BELOW_PAGE):
            return
        time.sleep(0.25)
    raise TimeoutError(f"the master app did not answer on port {port} within {STARTS_WITHIN_SECONDS} s")


def story_ui_built() -> None:
    """Builds the Story UI's page from this checkout's code, about two seconds."""
    subprocess.run("npx vite build", cwd=_STORY_UI, shell=True, capture_output=True, text=True, check=True)


def _git(folder: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=folder, capture_output=True, text=True, check=True)


class GuidancePageStack:
    """``open`` opens a page on graph-fixes' checkout; ``close`` stops and removes everything the stack made."""

    def __init__(self) -> None:
        self.top = Path(SPEC_FOLDERS.made(prefix="page-")).resolve()
        self.repository = self.top / REPO
        self.worktree = self.top / f"abd-c-{GRAPH_FIXES}"
        self._seed()
        story_ui_built()
        self.cdd = SpecServer()
        self.cdd.start()
        self.port = free_page_port()
        self._app = master_app(self.port)
        page_started(self.port)
        self._playwright = sync_playwright().start()
        self.browser = self._playwright.chromium.launch()

    def _seed(self) -> None:
        self.repository.mkdir()
        _git(self.repository, "init", "-b", "main")
        _git(self.repository, "config", "user.email", "page@example.com")
        _git(self.repository, "config", "user.name", "Page")
        write_story_map(self.repository, MAIN)
        _git(self.repository, "add", ".")
        _git(self.repository, "commit", "-m", "start")
        _git(self.repository, "worktree", "add", "-b", GRAPH_FIXES, str(self.worktree))
        write_story_map(self.worktree, GRAPH_FIXES)
        write_graph_fixes(self.repository, self.worktree)

    def open(self, checkout: Path | None = None) -> Page:
        """A new page on checkout, graph-fixes' worktree unless another is named (such as the repository's main
        checkout), once its panel shows the session open there."""
        page = self.browser.new_page(viewport={"width": 1500, "height": 900})
        page.goto(f"http://localhost:{self.port}/?{urllib.parse.urlencode({'project': str(checkout or self.worktree)})}")
        page.get_by_label("Session", exact=True).wait_for()
        page.locator(".practice-toggle").first.wait_for()
        return page

    def close(self) -> None:
        self.browser.close()
        self._playwright.stop()
        self._app.kill()
        self._app.wait()
        self.cdd.stop()
        shutil.rmtree(self.top, ignore_errors=True)


def pressed(page: Page, kind: str) -> list[str]:
    """The names on the switches of one kind (stage, practice or pane) that are on."""
    return page.locator(f'.{kind}-toggle[aria-pressed="true"]').all_inner_texts()


def epics_shown(page: Page, epic: str) -> list[str]:
    """The entries of the Stories tree the Knowledge Graph draws, opened, once epic is among them."""
    page.locator(".tree li").first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
    # The epics sit under the Stories tree's Story Map area, each opened in turn.
    for entry in ("stories", "Story Map"):
        closed = page.get_by_role("button", name=f"Expand {entry}", exact=True)
        closed.or_(page.get_by_role("button", name=f"Collapse {entry}", exact=True)).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
        if closed.count():
            closed.click()
    page.locator(".tree .node-name", has_text=epic).first.wait_for(timeout=GRAPH_READ_MILLISECONDS)
    return [name for name in page.locator(".tree .node-name").all_inner_texts()]


def turn_panes(page: Page, on: list[str]) -> None:
    """Presses the panel's pane switches until exactly the panes titled in on are on, each press waited for, as a person
    turns them; a pane the app does not have stays dimmed and is never pressed."""
    for switch in page.locator(".pane-toggle:not([disabled])").all():
        title = switch.inner_text()
        if (switch.get_attribute("aria-pressed") == "true") != (title in on):
            switch.click()
            page.locator(".pane-toggle", has_text=title).and_(page.locator(f'[aria-pressed="{str(title in on).lower()}"]')).wait_for()
    page.wait_for_function("count => document.querySelectorAll('section.pane').length === count", arg=len(on))
    if not on:
        page.locator(".panes-none").wait_for()


def panes_shown(page: Page) -> list[str]:
    """The titles of the panes below the guidance panel, left to right as the page draws them."""
    panes = [(pane.bounding_box()["x"], pane.get_attribute("aria-label")) for pane in page.locator("section.pane").all()]
    return [title for _, title in sorted(panes)]
