"""The guidance page as a person filters it, every part of it the spec's own: the master app started from this checkout as
its chat starts it, the cdd server it asks, a git repository holding the session checkout-flow, and Chromium. The e2e specs
of the stories under Filter All UIs By Stage And Fidelity, By Practice And Pattern and By Format open it, and press the
panel's stage, practice, format and files switches as a person presses them.

checkout-flow is the scenarios' example: on its story map the epic Sell Books, its sub-epic Fill Cart and the stories Add
Book, whose scenario Add one book its scenarios file holds, and Remove Book, whose scenario Remove the only book only its
story test in TypeScript holds; a bounded context map for DDD, a module for Clean Engineering, and a published design
canvas for UX. Everything is committed, so the branch has changed nothing."""

from __future__ import annotations

import json
import shutil
import subprocess
import time
import urllib.parse
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

from guidance_page_browser import GRAPH_READ_MILLISECONDS, free_page_port, master_app, page_started
from harness.mcp.spec_support import SpecServer
from harness.panes.panes import PaneLayout
from space.session.spec_support.spec_folders import SPEC_FOLDERS

CHECKOUT_FLOW = "checkout-flow"
STORY_MAP = ".context/story-map.md"
THIN_SLICE = ".context/thin-slice.md"
SCENARIOS = "story_tests/sell-books/fill-cart/fill_cart_story.test.md"
STORY_TEST = "story_tests/sell-books/fill-cart/remove-book/remove_book_story.test.ts"
BOUNDED_CONTEXT_MAP = ".context/bounded-context-map.md"
MODULE_CONTEXT = "shop/.context/module-context.md"
CANVAS = "design/ux/design-canvas/version-1/project/canvas.json"
CANVAS_LINK = "https://claude.ai/artifact/checkout-flow-canvas"
# A press is answered once the session has saved it and every pane has read again; a whole read of the trees can take
# seconds on a cold server (the lead's card 9b39e3b56078 holds the slowness).
FOLLOWS_MILLISECONDS = GRAPH_READ_MILLISECONDS
SETTLE_SECONDS = 30

STORY_MAP_TEXT = f"""# (E) Sell Books

## (E) Fill Cart

### (S) Customer --> [Add Book](../{SCENARIOS}#story-add-book)

### (S) Customer --> Remove Book
"""
SCENARIOS_TEXT = """# Fill Cart

## Story: Add Book

#### Scenario: Add one book

*Given* a cart
*When* the Customer adds a book
*Then* the cart holds it
"""
# Its steps have bodies, so the graph places the test at acceptance tests, the Implementation stage.
STORY_TEST_TEXT = """/**
 * Epic: Fill Cart
 */
import { scenario, story } from "../../../story-test";
import { Cart } from "../cart";

/**
 * Story: Remove Book
 * Actor: Customer
 */
story("Remove Book", () => {
  scenario("Remove the only book", ({ given, when, then }) => {
    const cart = new Cart();
    given("a cart with one book", () => { cart.add("Dune"); });
    when("the Customer removes it", () => { cart.remove("Dune"); });
    then("the cart is empty", () => { expect(cart.books).toEqual([]); });
  });
});
"""
BOUNDED_CONTEXT_MAP_TEXT = "# Bounded Context Map\n\n## Shop\n\nSells books to customers.\n"
MODULE_CONTEXT_TEXT = "# shop\n\nThe shop: carts and the books in them.\n"
# The practices checkout-flow works on as it starts: Stories, DDD and Clean Engineering on, UX and BDD off; Discovery alone.
PRACTICES_ON = {"stories": True, "ddd": True, "clean_engineering": True, "ux": False, "bdd": False}


def _git(folder: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=folder, capture_output=True, text=True, check=True)


def _write(root: Path, path: str, text: str) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")


def write_checkout_flow(project: Path, more_files: dict[str, str] | None = None, overlays: tuple[str, ...] = (), practices: tuple[str, ...] | None = None) -> None:
    """checkout-flow's files and session in a git repository, every file committed, with more_files, path to text, beside
    them when a story's scenarios need files of their own; the session lays the patterns overlays names over its graph,
    as the chat bar's chips choose them, and works on the practices named, by key, or on PRACTICES_ON's when none are."""
    _git(project, "init", "-b", "main")
    _git(project, "config", "user.email", "filter@example.com")
    _git(project, "config", "user.name", "Filter")
    for path, text in ((STORY_MAP, STORY_MAP_TEXT), (SCENARIOS, SCENARIOS_TEXT), (STORY_TEST, STORY_TEST_TEXT),
                       (BOUNDED_CONTEXT_MAP, BOUNDED_CONTEXT_MAP_TEXT), (MODULE_CONTEXT, MODULE_CONTEXT_TEXT),
                       (CANVAS, "{}\n"), ("design/ux/design-canvas/versions.json", json.dumps({"version-1": CANVAS_LINK})),
                       (".gitignore", ".sessions/\n"), *(more_files or {}).items()):
        _write(project, path, text)
    _git(project, "add", ".")
    _git(project, "commit", "-m", "checkout-flow")
    enabled = PRACTICES_ON if practices is None else {key: key in practices for key in PRACTICES_ON}
    record = {"name": CHECKOUT_FLOW, "title": "Checkout flow", "practices": {key: {"enabled": is_on} for key, is_on in enabled.items()}, "guidance": {"version": 1, "stages": ["discovery"]}, "overlays": list(overlays)}
    _write(project, f".sessions/{CHECKOUT_FLOW}/session.json", json.dumps(record))
    _write(project, f".sessions/{CHECKOUT_FLOW}/session.log", "")


class FilterPageStack:
    """``open`` opens the guidance page on checkout-flow with the Knowledge Graph and the File Explorer on; ``close``
    stops and removes everything the stack made. more_files, path to text, are written and committed beside
    checkout-flow's own, and the session starts with the patterns overlays names laid over its graph and, when practices
    names them by key, on those practices alone."""

    def __init__(self, more_files: dict[str, str] | None = None, overlays: tuple[str, ...] = (), practices: tuple[str, ...] | None = None) -> None:
        self.top = Path(SPEC_FOLDERS.made(prefix="filter-")).resolve()
        self.project = self.top / "shop"
        self.project.mkdir()
        self.cdd = SpecServer()
        self.cdd.start()
        write_checkout_flow(self.project, more_files, overlays, practices)
        layout = PaneLayout.load(project=self.project)
        for kind in ("story-ui", "content-viewer", "node-editor"):
            layout.pane(kind).turn_on(False)
        layout.pane("knowledge-graph").turn_on(True)
        layout.pane("file-explorer").turn_on(True)
        layout.pane("knowledge-graph").make_parent(True)
        self.port = free_page_port()
        self._app = master_app(self.port, GRAPH_PROJECT=str(self.project))
        page_started(self.port)
        self._playwright = sync_playwright().start()
        self.browser = self._playwright.chromium.launch()

    def open(self) -> Page:
        """A new page on checkout-flow, once its panel shows the session's practices."""
        page = self.browser.new_page(viewport={"width": 1600, "height": 1000})
        query = {"project": str(self.project), "session": CHECKOUT_FLOW}
        page.goto(f"http://localhost:{self.port}/?{urllib.parse.urlencode(query)}")
        page.locator(".practice-toggle").first.wait_for(timeout=FOLLOWS_MILLISECONDS)
        return page

    @property
    def session_record(self) -> dict:
        """checkout-flow's session.json as the session last saved it, which the chat bar reads its chips from."""
        return json.loads((self.project / ".sessions" / CHECKOUT_FLOW / "session.json").read_text(encoding="utf-8"))

    def close(self) -> None:
        self.browser.close()
        self._playwright.stop()
        self._app.kill()
        self._app.wait()
        self.cdd.stop()
        shutil.rmtree(self.top, ignore_errors=True)


def settled(read, is_settled, seconds: float = SETTLE_SECONDS):
    """What read answers once is_settled holds of it, or its last answer after seconds: the panes follow a press only
    once the session has saved it and they have read again."""
    deadline = time.monotonic() + seconds
    answer = read()
    while not is_settled(answer) and time.monotonic() < deadline:
        time.sleep(0.25)
        answer = read()
    return answer


def stages_chosen(page: Page) -> list[str]:
    return page.locator('.stage-toggle[aria-pressed="true"] .stage-name').all_inner_texts()


def choose_stages(page: Page, *stages: str) -> None:
    """Presses the panel's stage switches, each press waited for, until exactly stages are chosen."""
    for switch in page.locator(".stage-toggle").all():
        name = switch.locator(".stage-name").inner_text()
        if (switch.get_attribute("aria-pressed") == "true") != (name in stages):
            switch.click()
            settled(lambda: name in stages_chosen(page), lambda shown: shown == (name in stages))


def practices_on(page: Page) -> list[str]:
    return page.locator('.practice-toggle[aria-pressed="true"]').all_inner_texts()


def turn_practice(page: Page, practice: str, is_on: bool) -> None:
    """Presses the practice's switch in the panel, if it is not already as is_on says, and waits for it to show."""
    if (practice in practices_on(page)) != is_on:
        page.locator(".practice-toggle", has_text=practice).first.click()
        settled(lambda: practice in practices_on(page), lambda shown: shown == is_on)


def format_said(page: Page, label: str) -> str:
    """What the panel's chip of the format group label says of it: Off, On, or Master."""
    chip = page.locator(f'.format-toggle[title^="{label}:"]')
    return chip.get_attribute("title").split(":", 1)[1].split(",")[0].strip() if chip.count() else ""


def choose_format(page: Page, label: str, is_on: bool) -> None:
    """Presses the chip of the format group label until it is chosen (On or Master) or Off, as is_on says, each press
    waited for: a chip goes Off, On, Master in turn."""
    for _ in range(3):
        said = format_said(page, label)
        if (said != "Off") == is_on:
            return
        page.locator(f'.format-toggle[title^="{label}:"]').click()
        settled(lambda: format_said(page, label), lambda now: now != said)


def show_files(page: Page, which: str) -> None:
    """Chooses which files every pane shows: All files, Session files or Changes."""
    # Changes carries its count in its name, such as "Changes, 2 changed".
    switch = page.get_by_role("button", name=which, exact=which != "Changes").first
    switch.click()
    settled(lambda: "is-chosen" in (switch.get_attribute("class") or ""), lambda chosen: chosen)


def _graph_pane(page: Page):
    return page.locator(".pane").filter(has=page.locator(".pane-title", has_text="Knowledge Graph"))


def _files_pane(page: Page):
    return page.locator(".pane").filter(has=page.locator(".pane-title", has_text="File Explorer"))


def lead_with_files(page: Page) -> None:
    """Makes the File Explorer the parent the other panes follow, pressing its sync switch as a person does (Child, Off,
    Parent in turn), so the markdown and code formats can be chosen together."""
    switch = _files_pane(page).locator("button.window-sync-bar")
    for _ in range(3):
        if switch.inner_text().strip() == "Parent":
            return
        said = switch.inner_text()
        switch.click()
        settled(lambda: switch.inner_text(), lambda now: now != said)


def nodes_drawn(page: Page) -> list[tuple[str, str]]:
    """The kind and name of every entry the Knowledge Graph pane draws, top to bottom."""
    return _graph_pane(page).locator(".tree li[data-kind]").evaluate_all(
        "entries => entries.map(entry => [entry.dataset.kind, entry.querySelector('.node-name').textContent])")


def open_every_entry(page: Page) -> list[tuple[str, str]]:
    """Opens every closed entry of the Knowledge Graph pane, as a person opens each in turn, and answers what it draws
    then."""
    for _ in range(20):
        closed = _graph_pane(page).locator('.tree button.tree-twist[aria-expanded="false"]')
        if not closed.count():
            break
        closed.first.click()
        page.wait_for_timeout(300)
    return [(kind, name) for kind, name in nodes_drawn(page)]


def graph_text(page: Page) -> str:
    """The words the Knowledge Graph pane shows below its header, such as why it draws no tree."""
    return _graph_pane(page).inner_text()


def files_listed(page: Page) -> list[str]:
    """The paths of the files the File Explorer lists, in its list view."""
    pane = _files_pane(page)
    as_list = pane.locator('button.file-bar-view[title="Show the files as a list"]')
    if as_list.get_attribute("aria-pressed") != "true":
        as_list.click()
        pane.locator('button.file-bar-view[title="Show the files as a list"][aria-pressed="true"]').wait_for()
    return sorted(title.split(":")[0] for title in pane.locator(".file-entry").evaluate_all("entries => entries.map(entry => entry.title)"))


def failures_shown(page: Page) -> list[str]:
    """What the panel's error icon says of each failure; nothing while it is not drawn, as when nothing failed."""
    icon = page.locator(".failure-icon-button")
    return [icon.get_attribute("aria-label")] if icon.count() else []
