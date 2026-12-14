"""ContextSetup as the cdd server makes it, and the live-app capture each of its tools runs for one call.

These examples start no server, no browser, and no worker process: a scripted Playwright stands in for the browser, and
a worker's order is carried out in this process. ``context_setup_heavy_spec.py`` drives a real app, and
``context_setup_e2e_spec.py`` a real browser in a real worker process."""
import contextlib
import io
import socket
from pathlib import Path
from typing import IO
from unittest.mock import patch

from expects import be_a, be_false, be_true, contain, equal, expect, have_len, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import AgentInstructions
from harness.agent_tools.tool_call import ToolCall
from harness.agent_tools.worker_process import WorkerProcess
from harness.guidance_actions import ActionWorksInNoSession
from space.session.spec_support.throwaway_project import ThrowawayProject
from cdd_guidance.context_setup import capture_worker
from cdd_guidance.context_setup.context_index import ContextIndex
from cdd_guidance.context_setup.context_setup import ContextSetup
from cdd_guidance.context_setup.live_app_capture import CaptureFailed, LiveAppCapture
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The characters Windows refuses in a folder name, besides the control characters.
_FORBIDDEN_IN_FOLDER_NAMES = '<>:"/\\|?*'


def _closed_port_url() -> str:
    """A localhost URL on a port nothing listens on, so a request to it is refused, or gives up after the short loopback
    connect wait."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("localhost", 0))
        port = probe.getsockname()[1]
    return f"http://localhost:{port}"


class _ScriptedPage:
    """A browser page that loads every URL at once and shows one heading naming it."""

    def goto(self, url: str, **_options: object) -> None:
        self.url = url

    def wait_for_function(self, *_arguments: object, **_options: object) -> bool:
        return True

    def screenshot(self, path: str, **_options: object) -> None:
        Path(path).write_bytes(b"")

    def aria_snapshot(self) -> str:
        return f'- heading "{self.url}"'


class _ScriptedPlaywright:
    """Playwright as a capture opens it (``with sync_playwright() as playwright``), whose chromium launches a browser
    with one _ScriptedPage. It counts the browsers launched outside a worker, which the process answering the call must
    never launch."""

    def __init__(self) -> None:
        self.in_worker = False
        self.launched_outside_a_worker = 0

    def __call__(self) -> "_ScriptedPlaywright":
        return self

    def __enter__(self) -> "_ScriptedPlaywright":
        return self

    def __exit__(self, *_exception: object) -> None:
        return None

    @property
    def chromium(self) -> "_ScriptedPlaywright":
        return self

    def launch(self, **_options: object) -> "_ScriptedPlaywright":
        if not self.in_worker:
            self.launched_outside_a_worker += 1
        return self

    def new_page(self) -> _ScriptedPage:
        return _ScriptedPage()

    def close(self) -> None:
        return None


class _WorkersInThisProcess:
    """WorkerProcess.run as these examples run it: each worker's module is recorded, and the capture worker's order is
    carried out in this process, with the scripted browser, its printed progress kept as a real worker's stdout is."""

    def __init__(self, browser: _ScriptedPlaywright) -> None:
        self.browser = browser
        self.modules: list[str] = []
        self.progress = ""

    def run(self, worker: WorkerProcess, arguments: list[str], errors: IO[str]) -> int:
        self.modules.append(worker.module)
        self.browser.in_worker = True
        printed = io.StringIO()
        try:
            with contextlib.redirect_stdout(printed):
                capture_worker.main(arguments)
        finally:
            self.browser.in_worker = False
            self.progress += printed.getvalue()
        return 0


def _failing_worker(worker: WorkerProcess, arguments: list[str], errors: IO[str]) -> int:
    errors.write("Traceback (most recent call last):\nOSError: no browser on this computer\n")
    return 1


with description("a ContextSetup"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with context("that the cdd server builds with no arguments"):
        with before.each:
            self.setup = ContextSetup()

        with it("should hold a ContextIndex to embed captured pages into"):
            expect(self.setup.context_index).to(be_a(ContextIndex))

    with context("that is made for a session and converts a folder named from the project's root"):
        with before.each:
            self.throwaway = ThrowawayProject()
            documents = self.throwaway.root / "docs"
            documents.mkdir()
            (documents / "brief.md").write_text("# Brief\n\nThe shop sells plans.\n", encoding="utf-8")
            setup = ContextSetup().for_call(ToolCall(project=self.throwaway.root))
            self.result = setup.convert("docs")

        with after.each:
            self.throwaway.close()

        with it("should write the markdown in that folder of the session's project"):
            expect([Path(file).parent for file in self.result.markdown_files]).to(
                equal([(self.throwaway.root / "docs" / "markdown").resolve()])
            )

    with context("whose capture_from_live_app is expanded for a call"):
        with it("should name the application folder the call gives"):
            throwaway = ThrowawayProject()
            arguments = {"repo_path": "shop"}
            setup = ContextSetup().for_call(ToolCall(arguments, throwaway.root))
            prose = AgentInstructions.for_callable(ContextSetup.capture_from_live_app, setup).expand(arguments).instructions
            throwaway.close()
            expect(prose).to(contain("repo_path=shop"))

    with context("that is made for a call on a project"):
        with it("should work in the session the call works in"):
            throwaway = ThrowawayProject()
            call = ToolCall(project=throwaway.root)
            same = ContextSetup().for_call(call).session is call.session
            throwaway.close()
            expect(same).to(equal(True))

    with context("that is made for no session and converts a folder"):
        with it("should refuse, naming the toolset that works in no session"):
            expect(lambda: ContextSetup().convert(SPEC_FOLDERS.made())).to(raise_error(ActionWorksInNoSession))

    with context("whose smoke_test is given a capture repository and an unreachable app"):
        # Every example here only reads the one result, so the smoke test runs once for them all.
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.throwaway = ThrowawayProject()
            self.app = Path(SPEC_FOLDERS.made())
            self.capture = Path(SPEC_FOLDERS.made())
            setup = ContextSetup().for_call(ToolCall(project=self.throwaway.root))
            self.result = setup.smoke_test(
                repo_path=str(self.app),
                capture_repo=str(self.capture),
                base_url=_closed_port_url(),
                entry_paths=["/", "/login"],
            )

        with after.all:
            self.throwaway.close()
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should write the stub inventory under the capture repository"):
            expect(Path(self.result.inventory_path).resolve().is_relative_to(self.capture.resolve())).to(equal(True))

        with it("should probe every entry path it was given"):
            expect(self.result.screen_results).to(have_len(2))

        with it("should report the app as not passing"):
            expect(self.result.passed).to(be_false)

        with it("should record the refused request as status 0"):
            expect(self.result.screen_results[0].status_code).to(equal(0))

    with context("whose scout_app captures an application in a folder named from the project's root"):
        # The browser holds the process that drives it for the whole capture, so the cdd server, whose one interpreter
        # answers every chat, hands the capture to a worker process and only waits for its answer.
        with before.all:
            self.throwaway = ThrowawayProject()
            self.browser = _ScriptedPlaywright()
            self.workers = _WorkersInThisProcess(self.browser)
            setup = ContextSetup().for_call(ToolCall(project=self.throwaway.root))
            with patch("playwright.sync_api.sync_playwright", self.browser), patch.object(
                WorkerProcess, "run", lambda worker, arguments, errors: self.workers.run(worker, arguments, errors)
            ):
                self.result = setup.scout_app(repo_path="shop", base_url=_closed_port_url(), entry_paths=["/", "/login"])

        with after.all:
            self.throwaway.close()

        with it("should hand the capture to a worker process running the capture worker"):
            expect(self.workers.modules).to(equal(["cdd_guidance.context_setup.capture_worker"]))

        with it("should launch no browser in the process answering the call"):
            expect(self.browser.launched_outside_a_worker).to(equal(0))

        with it("should answer the pages the worker captured"):
            expect(self.result.page_slugs).to(equal(["01-home", "02-login"]))

        with it("should write the capture in that folder of the session's project"):
            shop = (self.throwaway.root / "shop").resolve()
            expect(Path(self.result.overview_path).resolve().is_relative_to(shop)).to(be_true)

        with it("should report each page as the worker captures it"):
            expect(self.workers.progress).to(contain("Capturing page 1 of 2"))

    with context("whose complete_capture captures the pages a scout missed"):
        with before.all:
            self.throwaway = ThrowawayProject()
            self.browser = _ScriptedPlaywright()
            self.workers = _WorkersInThisProcess(self.browser)
            setup = ContextSetup().for_call(ToolCall(project=self.throwaway.root))
            with patch("playwright.sync_api.sync_playwright", self.browser), patch.object(
                WorkerProcess, "run", lambda worker, arguments, errors: self.workers.run(worker, arguments, errors)
            ):
                setup.scout_app(repo_path="shop", base_url=_closed_port_url(), entry_paths=["/"])
                self.result = setup.complete_capture(repo_path="shop", missing_pages=["/login"], base_url=_closed_port_url())

        with after.all:
            self.throwaway.close()

        with it("should hand each capture to a worker process"):
            expect(self.workers.modules).to(have_len(2))

        with it("should launch no browser in the process answering the call"):
            expect(self.browser.launched_outside_a_worker).to(equal(0))

        with it("should answer the pages the worker added"):
            expect([capture.url.rsplit("/", 1)[-1] for capture in self.result.added_captures]).to(equal(["login"]))

        with it("should count the pages the scout captured with the ones it added"):
            expect(self.result.total_page_count).to(equal(2))

    with context("whose scout_app is answered by a worker that fails"):
        with it("should refuse, naming the error the worker wrote"):
            throwaway = ThrowawayProject()
            setup = ContextSetup().for_call(ToolCall(project=throwaway.root))
            try:
                with patch.object(WorkerProcess, "run", _failing_worker):
                    expect(lambda: setup.scout_app(repo_path="shop", base_url=_closed_port_url())).to(
                        raise_error(CaptureFailed, contain("OSError: no browser on this computer"))
                    )
            finally:
                throwaway.close()

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()


with description("a LiveAppCapture"):
    with before.each:
        self.made_in_example = SPEC_FOLDERS.since()

    with context("that is given no capture repository"):
        with it("should write under the app's own repository"):
            app = Path(SPEC_FOLDERS.made())
            capture = LiveAppCapture(repo_path=str(app))
            expect(capture.stubs_root().resolve().as_posix()).to(contain(app.resolve().as_posix()))

    with context("that is given a capture repository"):
        with it("should write under the capture repository"):
            app, other = Path(SPEC_FOLDERS.made()), Path(SPEC_FOLDERS.made())
            capture = LiveAppCapture(repo_path=str(app), capture_repo=str(other))
            expect(capture.scout_root().resolve().as_posix()).to(contain(other.resolve().as_posix()))

    with context("that scouts pages whose paths are not folder names Windows accepts"):
        # Each page is written to a folder named from its path, so a path's query string, fragment, and the characters
        # Windows refuses in a folder name must not reach that name: mkdir would refuse it and stop the capture there.
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.app = Path(SPEC_FOLDERS.made())
            self.long_path = "/reports/" + "quarterly-sales-" * 20
            capture = LiveAppCapture(
                repo_path=str(self.app),
                base_url=_closed_port_url(),
                entry_paths=["/", "/voucher/validate?code=WELCOME10&plan=family", "/help#billing", '/files/a:b*c|d"e<f>g', self.long_path, "/login"],
            )
            with patch("playwright.sync_api.sync_playwright", _ScriptedPlaywright()):
                self.result = capture.scout()

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should name a page's folder from its path without the query string"):
            expect(self.result.page_slugs[1]).to(equal("02-voucher-validate"))

        with it("should name a page's folder from its path without the fragment"):
            expect(self.result.page_slugs[2]).to(equal("03-help"))

        with it("should replace each run of characters Windows refuses in a folder name with a hyphen"):
            expect(self.result.page_slugs[3]).to(equal("04-files-a-b-c-d-e-f-g"))

        with it("should keep a long path's folder name short enough for Windows' path limit"):
            expect(len(self.result.page_slugs[4]) <= 64).to(be_true)

        with it("should make a folder for every page"):
            expect(all(Path(page.screenshot_path).parent.is_dir() for page in self.result.page_captures)).to(be_true)

        with it("should leave no character Windows refuses in any folder name"):
            names = "".join(self.result.page_slugs)
            expect([character for character in names if character in _FORBIDDEN_IN_FOLDER_NAMES or ord(character) < 32]).to(equal([]))

        with it("should go on to capture the pages after it"):
            expect(self.result.page_slugs[-1]).to(equal("06-login"))

    with context("that smoke tests a desktop app on a computer whose process list cannot be read"):
        with it("should refuse, naming the command it listed processes with"):
            app = Path(SPEC_FOLDERS.made())
            capture = LiveAppCapture(repo_path=str(app), surface="desktop")
            with patch("cdd_guidance.context_setup.live_app_capture.subprocess.check_output", side_effect=OSError("no process list here")):
                expect(capture.smoke_test).to(raise_error(CaptureFailed, contain("Could not list running processes", "no process list here")))

    with after.each:
        made = getattr(self, "made_in_example", None)
        if made is not None:
            made.remove()
