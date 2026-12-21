"""The guidance page's File Explorer and Content Viewer in a real browser, on the page's real server, talking to a real
cdd server about a real git project: what the browser tier of the story tests about a session's files
(`*.story.ui_e2e_spec.py`, each in its story's folder under story_tests) runs on. The twins of the panes' unit specs
(``panel/apps/guidance_panel/shared/files/source-folding.spec.ts``, ``reached-members.spec.ts``, ``file-bar.spec.ts``),
which stub the session's answers and the editor: here the master app runs from this checkout's source
(``panel/apps/guidance_panel/start.ts``, as its chat starts it) and drives Monaco in Chromium, while the session's files,
graph and members come from a cdd server of the spec's own.

Everything is the spec's own, so it runs beside anything else: the page, the cdd server and the draw.io viewer answer on
free ports, never 5173, 8791 or the person's cdd server; the cdd server runs from a throwaway ``~/.cdd`` (*SpecServer*),
which also keeps which panes are on; the draw.io viewer is already running, from a throwaway folder of its own, as the
person's shared viewer runs from whichever project started it; and the project is a throwaway git repository. Monaco loads
as the live page loads it, and draw.io from embed.diagrams.net as the viewer loads it.

``FilesStack.on_another_project`` starts the master app for this CDD checkout, as its chat starts it for GRAPH_PROJECT,
and opens the page on the throwaway project, as a chat working in another project opens it: every file, graph and diagram
the page shows must then come from the project its link names."""

import json
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.parse
from contextlib import ExitStack
from urllib.request import urlopen
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from playwright.sync_api import Page, sync_playwright
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError

from guidance_page_browser import free_page_port, master_app, page_started
from harness.mcp.spec_support import SpecServer
from harness.panes.panes import PaneLayout
from harness.whiteboard import Whiteboard
from space.session import Sessions
from space.kanban.graph_view_rule_examples import VIOLATING_MAP_TEXT
from space.kanban.graph_view_examples import BOARD_CODE, BOARD_TEXT, CHECKOUT_FLOW, EXAMPLES_SCENARIOS, EXAMPLES_SCENARIOS_TEXT, SCENARIOS, SCENARIOS_TEXT, STEP_STORY, STEP_STORY_TEXT, STORY_MAP, STORY_MAP_WITH_REOPEN_TEXT, TICKET_EXAMPLES, TICKET_EXAMPLES_TEXT
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.guidance_presses import press

_SERVER_STARTS_WITHIN_SECONDS = 60
# A graph read builds the session's graph of the files listed on the cdd server, which takes seconds on a cold server.
GRAPH_READ_MILLISECONDS = 180_000
SHOWN_MILLISECONDS = 30_000
SETTLE_SECONDS = 10
# Interaction: the first line of the seed's ticket.py; the CDD checkout's own space/kanban/ticket.py opens with its
# docstring.
TICKET_FIRST_LINE = "class Ticket:"
# Interaction: the lines of Ticket.delete's body in the seed's ticket.py.
DELETE_LINES = ["        self.close()", "        reread_all(board)", "        Board.reread(board)"]
# Interaction: the branches above Delete Ticket's scenarios in the Stories tree. checkout-flow's own story map, in the
# project's .context, holds no Delete Ticket, so the story its story test writes sits under the story test's folders,
# Manage Tickets and Remove Tickets, as the Python tiers' Stories tree holds it; story-review's map, in its own review
# folder, places nothing for checkout-flow. The story test is a shared story file named delete-ticket in the folder
# remove-tickets, so it is a sub-epic of its own, Delete Ticket, holding the story Delete Ticket: each opens in turn.
DELETE_TICKET_BRANCHES = ["Manage Tickets", "Remove Tickets", "Delete Ticket"]
# Seed: a markdown file beside board.py, which the page renders as a page, and its text.
README = str(Path(BOARD_CODE).with_name("README.md").as_posix())
README_TEXT = "# Checkout\n\nPlace an order from a [cart](cart.md).\n"
# A format chip pressed while the press before it still filters is pressed again, this many times, each given this long.
PRESS_TRIES = 3
PRESS_SETTLES_MILLISECONDS = 6000
NBSP = "\u00a0"

# Seed: the ticket code of reached-members.spec.ts, as the person verified it live: the class Ticket on lines 1 to 9,
# its close on lines 2 to 3 and its delete on lines 5 to 9, which calls self.close(), the module function reread_all,
# and names the class Board; reread_all on lines 12 to 13.
TICKET_CODE = "space/kanban/ticket.py"
TICKET_TEXT = (
    "class Ticket:\n"
    "    def close(self) -> None:\n"
    "        return None\n"
    "\n"
    "    def delete(self, board: Board) -> None:\n"
    "        self.close()\n"
    "        reread_all(board)\n"
    "        Board.reread(board)\n"
    "        return None\n"
    "\n"
    "\n"
    "def reread_all(board) -> None:\n"
    "    board.reread()\n"
)
CLOSE_LINES = "    def close(self) -> None:\n        return None"

# Seed: design-review, a session working in the project's design folder with UX on, its design canvas's version-1
# published at its link (versions.json) and its story map drawn on a whiteboard published to a board, whose address the file keeps.
DESIGN_REVIEW = "design-review"
CANVAS = "design/ux/design-canvas/version-1/project/canvas.json"
CANVAS_LINK = "https://claude.ai/artifact/checkout-canvas"
WHITEBOARD = "design/.context/story-map.whiteboard"
BOARD_LINK = "https://claude.ai/artifact/story-board"
# The story map's board as Render saves it: one epic bar over one story card.
BOARD_STORY = "Browse Product Catalog"
WHITEBOARD_TEXT = json.dumps({
    "v": 1,
    "title": "Story Map",
    "order": ["epic", "story"],
    "elements": {
        "epic": {"type": "shape", "color": "purple", "text": "Manage Customer Orders", "x": 20, "y": 120, "w": 168, "h": 60},
        "story": {"type": "shape", "color": "yellow", "text": f"*Customer*\n{BOARD_STORY}", "x": 32, "y": 280, "w": 152, "h": 152},
    },
})

# Seed: story-review, a session working in the project's review folder with Stories alone on, whose story map holds two
# stories whose names describe a system mechanic, which story-name-captures-system-mechanic lists as candidates, beside
# Delete Ticket, which it does not.
STORY_REVIEW = "story-review"
REVIEW_MAP = "review/.context/story-map.md"

# Seed, on another project only: design-review's story map drawn in draw.io, one page named Checkout Story Map holding
# one cell labelled Place Order. The draw.io viewer's own folder holds no such file, so a viewer sent the path from the
# project's root opens a blank Page-1 instead.
DIAGRAM = "design/.context/story-map.drawio"
DIAGRAM_PAGE = "Checkout Story Map"
DIAGRAM_CELL = "Place Order"
DIAGRAM_TEXT = (
    '<mxfile><diagram id="checkout-map" name="Checkout Story Map"><mxGraphModel><root>'
    '<mxCell id="0"/><mxCell id="1" parent="0"/>'
    '<mxCell id="place-order" value="Place Order" style="rounded=1;whiteSpace=wrap;html=1;" vertex="1" parent="1">'
    '<mxGeometry x="40" y="40" width="160" height="60" as="geometry"/></mxCell>'
    "</root></mxGraphModel></diagram></mxfile>\n"
)
# design-review's story map chosen as a diagram (draw.io and whiteboard) beside markdown, as a person chooses it once
# they draw it: a fidelity's files are listed in the formats it chose, and the story map chooses markdown alone until
# someone chooses more.
DRAWN_STORY_MAP = {"practices": {"stories": {"fidelities": {"story_map": {"formats": ["markdown", "drawio", "claude_artifact"]}}}}}
# draw.io loads from embed.diagrams.net before it draws the diagram it is sent.
DRAWIO_LOADS_MILLISECONDS = 60_000
_DRAWIO_VIEWER = _REPO_ROOT / "tools" / "drawio_viewer" / "drawio_viewer.py"


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return probe.getsockname()[1]


def _git(folder: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=True)


def _ended(process: subprocess.Popen) -> None:
    """process killed, and waited for until it has gone."""
    process.kill()
    process.wait()


def _write(root: Path, path: str, text: str) -> None:
    (root / path).parent.mkdir(parents=True, exist_ok=True)
    (root / path).write_text(text, encoding="utf-8")


# Seed: the person turned every stage filter off, so a session's files show from every stage and in every format. Until
# someone chooses, a session's guidance selection shows only the stage its ticket stands in, whose format chips can leave
# out the files these scenarios list.
EVERY_STAGE = {"guidance": {"stages": []}}


def _seed_project(root: Path) -> None:
    """A git project holding checkout-flow's story test and ticket code, design-review's canvas and whiteboard, and
    story-review's story map."""
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.email", "files@example.com")
    _git(root, "config", "user.name", "Files")
    _write(root, "README.md", "project\n")
    _git(root, "add", "README.md")
    _git(root, "commit", "-m", "start")
    # board.py is on main already and checkout-flow's work is on its own branch, so This session lists the files the
    # branch changed without board.py and All session files adds it.
    _write(root, BOARD_CODE, BOARD_TEXT)
    _git(root, "add", BOARD_CODE)
    _git(root, "commit", "-m", "board")
    _git(root, "checkout", "-b", CHECKOUT_FLOW.name)
    for path, text in ((STEP_STORY, STEP_STORY_TEXT), (TICKET_CODE, TICKET_TEXT), (TICKET_EXAMPLES, TICKET_EXAMPLES_TEXT)):
        _write(root, path, text)
    _write(root, ".sessions/checkout-flow/session.json", json.dumps({"name": CHECKOUT_FLOW.name, "title": CHECKOUT_FLOW.title, **CHECKOUT_FLOW.fields, **EVERY_STAGE}))
    _write(root, ".sessions/checkout-flow/session.log", "")
    _write(root, CANVAS, "{}\n")
    _write(root, "design/ux/design-canvas/versions.json", json.dumps({"version-1": CANVAS_LINK}))
    _write(root, WHITEBOARD, Whiteboard.published_to(WHITEBOARD_TEXT, BOARD_LINK))
    _write(root, f".sessions/{DESIGN_REVIEW}/session.json", json.dumps({"name": DESIGN_REVIEW, "title": "Design review", "workpath": str(root / "design"), **EVERY_STAGE}))
    _write(root, f".sessions/{DESIGN_REVIEW}/session.log", "")
    _write(root, REVIEW_MAP, VIOLATING_MAP_TEXT)
    review = {"practices": {key: {"enabled": False} for key in ("ux", "ddd", "bdd", "clean_engineering")}}
    _write(root, f".sessions/{STORY_REVIEW}/session.json", json.dumps({"name": STORY_REVIEW, "title": "Story review", "workpath": str(root / "review"), **review, **EVERY_STAGE}))
    _write(root, f".sessions/{STORY_REVIEW}/session.log", "")


def _seed_measured_project(root: Path) -> None:
    """The seeded project, whose config chooses to measure its code with the shipped tools and limits."""
    _seed_project(root)
    _write(root, ".context/config.json", json.dumps({"code_measures": {}}))


# Seed: in story-review's folder, what its file menu acts on: a note to delete, a note no fidelity declares, which only All
# files lists, and a folder of scenarios to add to Stories.
REVIEW_NOTE = "review/.context/notes.md"
UNDECLARED_NOTE = "review/notes.txt"
REVIEW_SCENARIOS = "review/checkout"
REVIEW_SCENARIO_FILE = "review/checkout/checkout_story.test.md"


def _seed_files_to_act_on(root: Path) -> None:
    """The seeded project, with story-review's note, its undeclared note and its folder of scenarios."""
    _seed_project(root)
    for path, text in ((REVIEW_NOTE, "# notes\n"), (UNDECLARED_NOTE, "a note\n"), (REVIEW_SCENARIO_FILE, "# Checkout\n")):
        _write(root, path, text)


# Seed: shop-work, a session on a shop whose every practice is on and whose areas impacted hold the story Pay: a package of
# a class and of two, a story map with a scenarios file, notes no practice reads, and a class a person deletes once the
# page has listed it. returns.py is empty: a class written into it later is one the graph has not read yet, in a file the
# page lists at once, where a new file is listed only once the listing kept for LISTING_KEPT_SECONDS is made again.
SHOP_WORK = "shop-work"
SHOP_FILES = {
    "shop/__init__.py": "",
    "shop/cart.py": "class Cart:\n    def add(self, book: str) -> str:\n        return book\n",
    "shop/orders.py": "class Order:\n    def pay(self) -> bool:\n        return True\n\n\nclass Refund:\n    def pay(self) -> bool:\n        return False\n",
    "shop/returns.py": "",
    "shop/old_cart.py": "class OldCart:\n    def add(self) -> int:\n        return 1\n",
    "docs/notes.md": "# Notes\n\nBuy milk.\n",
    ".context/story-map.md": "# (E) Sell Books\n\n## (E) Fill Cart\n\n### (S) Customer --> Add Book\n\n### (S) Customer --> Pay\n",
    "story_tests/sell-books/fill-cart/fill_cart_story.test.md": (
        "# Sub-epic: Fill Cart\n\nMap: [story-map.md](../../../.context/story-map.md)\n\n## Story: Add Book\n\n#### Scenario: Add one book\n\n"
        "*Given* the cart is empty  \n*When* the Customer adds Dune  \n*Then* the cart holds Dune\n"
    ),
}


def _seed_shop(root: Path) -> None:
    """A git project holding shop-work's session, its shop, its story map with a scenarios file, and its notes."""
    _git(root, "init", "-b", "main")
    _git(root, "config", "user.email", "files@example.com")
    _git(root, "config", "user.name", "Files")
    for path, text in SHOP_FILES.items():
        _write(root, path, text)
    _git(root, "add", ".")
    _git(root, "commit", "-m", "shop")
    impacted = {"filter": {"areas_impacted": {"stories": ["sell-books/fill-cart/pay"]}}}
    _write(root, f".sessions/{SHOP_WORK}/session.json", json.dumps({"name": SHOP_WORK, "title": "Shop work", **impacted, **EVERY_STAGE}))
    _write(root, f".sessions/{SHOP_WORK}/session.log", "")


# Seed: plain-work, a session in a project that is a plain folder, no git repository, with Discovery and Stories alone
# on and its story map in markdown, as the Nov 18 demo's session had them: its story map and its sketch written under
# .context, and a note of no fidelity beside it.
PLAIN_WORK = "plain-work"
PLAIN_MAP = ".context/story-map.md"
PLAIN_NOTE = "notes/plain.txt"
PLAIN_SKETCH = f".context/{PLAIN_WORK}-sketch.md"


def _seed_plain_folder(root: Path) -> None:
    """A plain folder, never made a git repository, holding plain-work's session, its story map, its sketch and a note."""
    _write(root, PLAIN_MAP, VIOLATING_MAP_TEXT)
    _write(root, PLAIN_SKETCH, "# Stories\n")
    _write(root, PLAIN_NOTE, "a note\n")
    practices = {key: {"enabled": False} for key in ("ux", "ddd", "bdd", "clean_engineering")}
    practices["stories"] = {"enabled": True, "formats": {"story_map": ["markdown"]}}
    plain = {"guidance": {"stages": ["discovery"]}, "practices": practices}
    _write(root, f".sessions/{PLAIN_WORK}/session.json", json.dumps({"name": PLAIN_WORK, "title": "Plain work", **plain}))
    _write(root, f".sessions/{PLAIN_WORK}/session.log", "")


class FilesStack:
    """A session's files as a person meets them, every part of it the spec's own: the master app run from this checkout,
    the cdd server it asks, a project, a git repository unless seeded otherwise, and Chromium.
    ``close`` stops and removes all of them."""

    def __init__(self, started_for: Path | None = None, seed=_seed_project) -> None:
        """started_for is the project the master app is started for, the one a call naming no project is about; the
        seeded project when none is given. seed writes the project. When a part fails to start, such as Chromium when
        Playwright's browsers are not installed, the parts already started are stopped and the failure is raised as it
        came, so a spec's setup shows its own error and leaves no server running."""
        self.top = Path(SPEC_FOLDERS.made(prefix="files-e2e-")).resolve()
        self._started = ExitStack()
        self._started.callback(shutil.rmtree, self.top, ignore_errors=True)
        try:
            self._start(started_for, seed)
        except BaseException:
            self._started.close()
            raise

    def _start(self, started_for: Path | None, seed) -> None:
        """Each part started in turn, each kept to be stopped by close, the last started stopped first."""
        self.project = self.top / "project"
        self.project.mkdir()
        # The server's throwaway home first, so a whiteboard the seed publishes belongs to the home the server reads it under.
        self.cdd = SpecServer()
        self.cdd.start()
        self._started.callback(self.cdd.stop)
        seed(self.project)
        # The session's files alone: the Knowledge Graph's trees would answer to the names of the File Explorer's own.
        PaneLayout.load(project=self.project).pane("knowledge-graph").turn_on(False)
        self.drawio_root = self.top / "drawio-viewer"
        self.drawio_root.mkdir()
        self.drawio_port = _free_port()
        self._drawio = subprocess.Popen([sys.executable, str(_DRAWIO_VIEWER), str(self.drawio_root), str(self.drawio_port)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self._started.callback(_ended, self._drawio)
        self._wait_for(self.drawio_port, "the draw.io viewer")
        self.port = free_page_port()
        self._app = master_app(self.port, GRAPH_PROJECT=str(started_for or self.project), DRAWIO_PORT=str(self.drawio_port))
        self._started.callback(_ended, self._app)
        page_started(self.port)
        self._playwright = sync_playwright().start()
        self._started.callback(self._playwright.stop)
        self.browser = self._playwright.chromium.launch()
        self._started.callback(self.browser.close)
        self._user_agent = self._browser_user_agent()

    @classmethod
    def on_another_project(cls) -> "FilesStack":
        """The page opened on a project other than the CDD checkout: its server started for this checkout, the
        draw.io viewer running from a folder of its own, and the page on the seeded project, which also holds
        design-review's story map diagram, chosen in draw.io for that session."""
        stack = cls(started_for=_REPO_ROOT)
        _write(stack.project, DIAGRAM, DIAGRAM_TEXT)
        record = stack.project / ".sessions" / DESIGN_REVIEW / "session.json"
        _write(stack.project, f".sessions/{DESIGN_REVIEW}/session.json", json.dumps({**json.loads(record.read_text(encoding="utf-8")), **DRAWN_STORY_MAP}))
        return stack

    @classmethod
    def on_a_project_that_measures_its_code(cls) -> "FilesStack":
        """The page opened on the seeded project once its config holds a code measures section, so its code is
        held to Clean Engineering's shipped limits and a node's metrics group shows."""
        return cls(seed=_seed_measured_project)

    @classmethod
    def with_files_to_act_on(cls) -> "FilesStack":
        """The page opened on the seeded project once story-review's folder holds what its file menu acts on: a
        note to delete, a note no fidelity declares and a folder of scenarios."""
        return cls(seed=_seed_files_to_act_on)

    @classmethod
    def on_a_shop(cls) -> "FilesStack":
        """The page opened on shop-work's project, whose files hold nodes of several practices to add to an area."""
        return cls(seed=_seed_shop)

    @classmethod
    def in_a_plain_folder(cls) -> "FilesStack":
        """The page opened on a project that is a plain folder, no git repository: plain-work's story map and a
        note."""
        return cls(seed=_seed_plain_folder)

    def _wait_for(self, port: int, server: str) -> None:
        deadline = time.monotonic() + _SERVER_STARTS_WITHIN_SECONDS
        while time.monotonic() < deadline:
            try:
                with urlopen(f"http://127.0.0.1:{port}/", timeout=2):
                    return
            except (urllib.error.URLError, OSError):
                time.sleep(0.25)
        raise TimeoutError(f"{server} did not answer on port {port} within {_SERVER_STARTS_WITHIN_SECONDS} s")

    def _browser_user_agent(self) -> str:
        """Chromium's own user agent, named as the browser a person runs: embed.diagrams.net refuses a headless one, so
        draw.io would never load in the viewer's page."""
        page = self.browser.new_page()
        try:
            return page.evaluate("navigator.userAgent").replace("HeadlessChrome", "Chrome")
        finally:
            page.close()

    def address(self, ticket: str, **named: str) -> str:
        """The page's address on ticket's session with its two file panes on, as the chat bar's files button names it;
        named is what else the link carries, such as the file to open first."""
        query = {"project": str(self.project), "session": ticket, "panes": "file-explorer,content-viewer", **named}
        return f"http://localhost:{self.port}/?{urllib.parse.urlencode(query)}"

    def open(self, ticket: str) -> Page:
        """A new page on the files of ticket's session."""
        page = self.browser.new_page(viewport={"width": 1600, "height": 900}, user_agent=self._user_agent)
        page.goto(self.address(ticket))
        return page

    def viewing(self, path: str) -> Page:
        """A new page on checkout-flow's files opened on path, as a link naming the file to open first opens it."""
        page = self.browser.new_page(viewport={"width": 1600, "height": 900})
        page.goto(self.address(CHECKOUT_FLOW.name, file=path))
        page.locator(f'section.open-file[aria-label="{path}"]').wait_for(timeout=SHOWN_MILLISECONDS)
        return page

    def with_story_files_written(self) -> None:
        """checkout-flow's story map, with Reopen Ticket, its scenarios file and its scenarios that observe examples,
        written into the project, so the rendered scenarios carry callouts into ticket.py and into the examples."""
        for path, text in ((STORY_MAP, STORY_MAP_WITH_REOPEN_TEXT), (SCENARIOS, SCENARIOS_TEXT), (EXAMPLES_SCENARIOS, EXAMPLES_SCENARIOS_TEXT)):
            _write(self.project, path, text)

    def no_practice_selected(self) -> None:
        """Stories, story-review's one practice, turned off, as its dot on the chat bar turns it off: with no practice
        selected, All files lists every file in the session's folders, those no fidelity declares among them."""
        press(Sessions(self.project).named(STORY_REVIEW), "practice", "stories")

    def close(self) -> None:
        self._started.close()


def drawio_editor(page: Page):
    """The draw.io editor the file view shows: the viewer's page in the Content Viewer's frame, and draw.io in the viewer's."""
    return page.frame_locator("iframe.drawio-frame").frame_locator("iframe#drawio")


def all_session_files(page: Page) -> None:
    """Every file of the chosen stages, practices and formats listed, chosen in the guidance panel as Session files, not only
    the files the session changed (Changes)."""
    page.get_by_role("button", name="Session files", exact=True).click()
    page.locator(".file-list, .file-tree").first.wait_for(timeout=SHOWN_MILLISECONDS)


def all_files(page: Page) -> None:
    """Every file in the session's folders listed, whatever stages, practices and formats are selected."""
    page.get_by_role("button", name="All files", exact=True).click()
    page.locator(".file-list, .file-tree").first.wait_for(timeout=SHOWN_MILLISECONDS)


def listed_titles(page: Page) -> list[str]:
    """The paths of the files the file bar lists."""
    return page.locator("button.file-entry").evaluate_all("entries => entries.map(entry => entry.title)")


def listed(page: Page, path: str):
    """The file bar's entry of path, once every file under the session's root is listed again, which reads the files as
    they are on disk."""
    all_session_files(page)
    folders_opened_to(page, path)
    entry = page.locator(f'button.file-entry[title^="{path}"]').first
    entry.wait_for(timeout=SHOWN_MILLISECONDS)
    return entry


def listed_in_every_format(page: Page, path: str):
    """The file bar's entry of path, once every file under the session's root is listed, in every format."""
    all_session_files(page)
    show_every_format(page)
    folders_opened_to(page, path)
    entry = page.locator(f'button.file-entry[title="{path}"]')
    entry.wait_for(timeout=SHOWN_MILLISECONDS)
    return entry


def show_every_format(page: Page) -> None:
    """Turns on each format not selected beside code, which the seed's session selects, so every format shows, the
    markdown scenarios beside the code. It turns formats on and never off, so each fidelity keeps the formats it had."""
    page.locator(".format-toggle").first.wait_for(timeout=SHOWN_MILLISECONDS)
    titles = page.locator('.format-toggle:not([aria-pressed="true"])').evaluate_all("chips => chips.map(chip => chip.title.split(':')[0])")
    for name in titles:
        pressed_on(page, name)


def pressed_on(page: Page, name: str) -> None:
    """Presses the format chip name until it shows selected: a press made while the one before is still filtering starts
    nothing, and the Filtering note is not drawn on every view, so waiting for it to go cannot tell that the page is free."""
    chip = page.locator(f'.format-toggle[title^="{name}:"]')
    for _ in range(PRESS_TRIES):
        chip.click()
        try:
            page.locator(f'.format-toggle[title^="{name}:"][aria-pressed="true"]').wait_for(timeout=PRESS_SETTLES_MILLISECONDS)
            return
        except PlaywrightTimeoutError:
            continue
    page.locator(f'.format-toggle[title^="{name}:"][aria-pressed="true"]').wait_for(timeout=SHOWN_MILLISECONDS)


def markdown_shown(page: Page) -> None:
    """The markdown chip pressed on beside the chosen code, so the story map's markdown is listed. A session that has
    it on already keeps it, since pressing a chip always flips it."""
    markdown = page.locator('.format-toggle[title^="markdown:"]')
    markdown.wait_for(timeout=SHOWN_MILLISECONDS)
    if markdown.get_attribute("aria-pressed") != "true":
        markdown.click()
    page.locator('.format-toggle[title^="markdown:"][aria-pressed="true"]').wait_for(timeout=SHOWN_MILLISECONDS)


def rendered_marks(page: Page) -> list[str]:
    """What the callout marks of the rendered page name, each name once, in order."""
    return sorted(set(page.locator(".markdown-page .rendered-callout-mark").all_inner_texts()))


def problem_said(page: Page) -> str:
    """What the page says went wrong, once it says so."""
    shown = page.locator(".files-problem")
    shown.wait_for(timeout=SHOWN_MILLISECONDS)
    return shown.inner_text()


def menu_choice(page: Page, choice: str):
    """The file menu's choice named choice, on the menu a right-click opened."""
    return page.get_by_role("menu").first.get_by_role("menuitem", name=choice, exact=True)


def folders_opened_to(page: Page, path: str, seconds: float = SHOWN_MILLISECONDS / 1000) -> None:
    """Each closed folder above path opened, as a person opens them one level at a time: only the top folders of the file
    bar's tree open as it shows, so a file deeper down is listed once the folders above it are open. Returns once the
    file bar shows path, or when seconds have passed, leaving the caller's own wait to say what is missing."""
    closed_above = """path => [...document.querySelectorAll('ul.file-tree li[role=treeitem][aria-expanded=false] > button.file-folder')]
        .map(folder => folder.title).filter(title => path.startsWith(title + '/'))"""
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if page.locator(f'.file-entry[title^="{path}"]').count():
            return
        closed = page.evaluate(closed_above, path)
        if closed:
            page.locator(f'button.file-folder[title="{closed[0]}"]').click()
        else:
            time.sleep(0.1)


def tab_opened_by(page: Page, entry) -> str:
    """The address of the browser tab a press on entry opens, as a page no chat opened opens a board in Claude; the tab
    is closed once read."""
    with page.expect_popup(timeout=SHOWN_MILLISECONDS) as opened:
        entry.click()
    tab = opened.value
    tab.wait_for_load_state(timeout=SHOWN_MILLISECONDS)
    address = tab.url
    tab.close()
    return address


def rules_shown(page: Page, collection: str) -> None:
    """The panel's rules switch of collection (such as "STORY MAP") pressed on, so every pane shows those rules and the
    graph view draws their violations under the nodes that break them; a switch already on stays on."""
    switch = page.locator(".rules-toggle", has_text=collection)
    if switch.get_attribute("aria-pressed") != "true":
        switch.click()
    page.locator(f'.rules-toggle[aria-pressed="true"]:has-text("{collection}")').wait_for(timeout=SHOWN_MILLISECONDS)


def validated(page: Page, path: str) -> None:
    """The file at path, listed under All session files, validated from its file menu as the person does, so the graph
    shows what the rules found broken there; the rules of a graph opened by names are unchecked until a check runs."""
    all_session_files(page)
    page.get_by_role("button", name="List", exact=True).click()
    entry = page.locator(f'button.file-entry[title^="{path}"]').first
    entry.wait_for(timeout=SHOWN_MILLISECONDS)
    entry.click(button="right")
    menu_choice(page, "Validate").click()
    page.locator(".toast", has_text=f"Validated {path}").wait_for(timeout=GRAPH_READ_MILLISECONDS)


def graph_view(page: Page) -> None:
    """Every file under the session's root listed, shown as the session's graph, read for real."""
    all_session_files(page)
    page.get_by_role("button", name="Graph", exact=True).click()
    page.locator("ul.graph-tree").wait_for(timeout=GRAPH_READ_MILLISECONDS)


def open_branches(page: Page, *names: str) -> None:
    """Each branch of names opened inside the one opened before it, so a name two branches share, such as Remove Tickets
    under stories and under Manage Tickets, opens the one on the path. A practice's row is the entry's own, and every
    other node's row is inside the node's view, the section the base component draws."""
    scope = page.locator("ul.graph-tree")
    for name in names:
        scope.locator(f'.tree-row > button[aria-label="Open {name}"]').first.click()
        closes = f'.tree-row > button[aria-label="Close {name}"]'
        scope = scope.locator(f"li.graph-entry:has(> {closes}, > section > {closes})").first
        scope.wait_for(timeout=GRAPH_READ_MILLISECONDS)


def select(page: Page, title: str) -> None:
    page.locator(f'button.graph-node[title="{title}"]').first.click()


def open_whole_file_of(page: Page, title: str) -> None:
    """Choose the node title names, then open its whole file at its lines."""
    select(page, title)
    page.locator(".chosen-node-head").get_by_role("button", name="Whole file").first.click(timeout=SHOWN_MILLISECONDS)


def chosen_nodes(page: Page) -> list[list[str]]:
    """The nodes the Content Viewer shows, top to bottom: each one's name and file."""
    return page.locator(".chosen-node-part").evaluate_all("parts => parts.map(part => [part.getAttribute('aria-label'), part.querySelector('.chosen-node-path').textContent])")


# A callout mark's text at the end of a line, a no-break space then the mark and the name it opens.
CALLOUT_MARK_TEXT = r"(?:\s+▸\s.*)?\s*"


def line(page: Page, text: str):
    """The editor's line reading text and nothing else, its indent aside: Monaco keeps its lines' elements in no order,
    so a line that only holds text, such as reread_all's definition holding reread_all(board), must never answer. Its
    spaces are no-break spaces, which the page's whitespace class matches. A callout mark the line carries (``▸ Ticket.close``)
    is not part of its text."""
    return page.locator(".view-lines .view-line", has_text=re.compile(r"^\s*" + r"\s".join(re.escape(word) for word in text.split(" ")) + CALLOUT_MARK_TEXT + r"$")).first


def shown_lines(page: Page) -> list[str]:
    """The editor's lines as the file holds them: the callout mark a line carries is left off."""
    return [re.sub(CALLOUT_MARK_TEXT + r"$", "", line.replace(NBSP, " ")) for line in page.locator(".view-lines .view-line").all_inner_texts()]


def lines_in_order(page: Page, path: str) -> list[str]:
    """The lines the open file path shows, top to bottom: Monaco keeps their elements in no order, so they are read by
    where each sits."""
    tops = page.locator(f'section.open-file[aria-label="{path}"] .view-lines .view-line').evaluate_all("lines => lines.map(line => [line.offsetTop, line.innerText])")
    return [text.replace(NBSP, " ") for _, text in sorted(tops)]


def open_files(page: Page) -> list[str]:
    """The files open in the file view, top to bottom."""
    return page.locator("section.open-file").evaluate_all("files => files.map(file => file.getAttribute('aria-label'))")


def marked_lines(page: Page, path: str) -> list[str]:
    """The lines the open file path shows marked as selected, top to bottom: the mark sits in the editor's margin, level
    with the line it marks."""
    read = """file => {
        const marked = new Set([...file.querySelectorAll('.file-selected-range')].map(mark => mark.parentElement.style.top))
        return [...file.querySelectorAll('.view-lines .view-line')].filter(line => marked.has(line.style.top)).map(line => [line.offsetTop, line.innerText])
    }"""
    tops = page.locator(f'section.open-file[aria-label="{path}"]').evaluate(read)
    return [text.replace(NBSP, " ") for _, text in sorted(tops)]


def mark_on(page: Page, text: str):
    """The callout mark beside the line reading text, none when the line opens nothing in place."""
    row = line(page, text).bounding_box()
    for mark in page.locator(".callout-mark").all():
        box = mark.bounding_box()
        if box and row and abs((box["y"] + box["height"] / 2) - (row["y"] + row["height"] / 2)) < row["height"] / 2:
            return mark
    return None


def marks_laid_out(page: Page, text: str, seconds: float = SHOWN_MILLISECONDS / 1000) -> None:
    """Returns once the line reading text has its callout mark and every mark has stayed where it is for half a second,
    or when seconds have passed: the page adds a file's marks as the calls in it are read, those into another file last,
    and the editor folds and lays out its lines meanwhile, so a mark found on the first one shown can sit beside another
    line by the time it is pressed."""
    places = "() => [...document.querySelectorAll('.callout-mark')].map(mark => Math.round(mark.getBoundingClientRect().top))"
    deadline = time.monotonic() + seconds
    before = None
    while time.monotonic() < deadline:
        now = page.evaluate(places)
        if now == before and mark_on(page, text) is not None:
            return
        before = now
        time.sleep(0.5)


def open_callout_on(page: Page, text: str) -> None:
    mark = mark_on(page, text)
    if mark is None:
        raise AssertionError(f"no callout mark beside the line {text!r}: the line opens nothing in place")
    mark.click()
    page.locator(".callout-block").first.wait_for(state="attached", timeout=SHOWN_MILLISECONDS)


def callout_texts(page: Page) -> list[str]:
    """Each open callout's lines, one line to each of its rows."""
    return ["\n".join(row.replace(NBSP, " ") for row in block.locator(".callout-text").all_inner_texts()) for block in page.locator(".callout-block").all()]


def settled(read, is_settled, seconds: float = SETTLE_SECONDS):
    """What read answers once is_settled holds of it, or what it answers when seconds have passed: the editor folds,
    unfolds and lays out view zones over a few frames after the page asks it to."""
    deadline = time.monotonic() + seconds
    answer = read()
    while not is_settled(answer) and time.monotonic() < deadline:
        time.sleep(0.1)
        answer = read()
    return answer


def callout_heights(page: Page) -> list[float]:
    return [(block.bounding_box() or {"height": 0.0})["height"] for block in page.locator(".callout-block").all()]


