"""BDD spec for cdd_guidance/context_setup/context_setup.py — ContextSetup toolset.

Covers Increment 1 stories:
  Tool --> Convert To Markdown           (convert tool)
  AI Chat --> Review Document Structure  (action expansion — convert is listed)
  User --> Capture From Documents        (action expansion — step order)

Covers Increment 2 stories:
  User --> Capture From Live App         (action expansion — step order)
  Tool --> Smoke Test App                (smoke_test tool — real HTTP server)
  Tool --> Scout App Pages               (scout_app tool — in context_setup_e2e_spec.py)
  Tool --> Complete App Capture          (complete_capture tool — in context_setup_e2e_spec.py)
"""
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
import mcp.types  # SDK, before harness/mcp is on PYTHONPATH
for _cat in ("tools", "cdd_guidance/practices", "cdd_guidance/actions"):
    _p = str(_REPO_ROOT / _cat)
    if _p not in sys.path:
        sys.path.insert(0, _p)

from expects import be_a, be_empty, be_false, be_true, contain, equal, expect, have_len
from mamba import after, before, context, description, it

from inspect import signature

from cdd_guidance.context_setup.context_setup import ContextSetup, ConversionResult, StructureNote
from cdd_guidance.context_setup.live_app_capture import CaptureResult, PageCapture, ScoutResult, ScreenResult, SmokeTestResult
from harness.agent_tools.agent_tools import AgentInstructions
from harness.agent_tools.tool_call import ToolCall
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject
from space.session.spec_support.spec_folders import SPEC_FOLDERS


# ── helpers ───────────────────────────────────────────────────────────────────

_TEST_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>Test App</title></head>
<body>
  <main>
    <h1>Home</h1>
    <nav aria-label="main">
      <a href="/login">Login</a>
    </nav>
    <button>Get Started</button>
  </main>
</body>
</html>"""

_LOGIN_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>Login</title></head>
<body>
  <main>
    <h1>Login</h1>
    <form>
      <input type="text" aria-label="Username" />
      <input type="password" aria-label="Password" />
      <button type="submit">Sign In</button>
    </form>
  </main>
</body>
</html>"""


class _AppHandler(BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        body = _LOGIN_HTML if self.path == "/login" else _TEST_HTML
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_: object) -> None:
        pass  # silence server logs during tests


class SpecFixture:
    """Opens the folders, servers, and projects an example works with, and closes every one of them in ``release``. An
    ``after.all`` that closed the attributes its ``before.all`` set would raise AttributeError whenever that setup
    failed part way, and mamba would report that error in place of the one that broke the setup."""

    def __init__(self) -> None:
        self._root = Path()
        self._name = ""
        self._content = ""
        self._folders: list[tempfile.TemporaryDirectory] = []
        self._servers: list[HTTPServer] = []
        self.session_root = Path()

    def temporary_folder(self) -> Path:
        folder = SPEC_FOLDERS.temporary()
        self._folders.append(folder)
        return Path(folder.name)

    def start_test_server(self) -> int:
        """Serve the test app on a free port until ``release``; answer the port."""
        server = HTTPServer(("localhost", 0), _AppHandler)
        self._servers.append(server)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        time.sleep(0.1)
        return server.server_address[1]

    def release(self) -> None:
        while self._servers:
            self._servers.pop().shutdown()
        while self._folders:
            self._folders.pop().cleanup()
        OPEN_PROJECTS.close_all()

    def context_setup_for_a_call(self) -> ContextSetup:
        """A ContextSetup made for a call on a throwaway project, as the cdd server makes one for each call, so it works
        in the session open in that project."""
        call = ToolCall(project=ThrowawayProject().root)
        self.session_root = call.session.work_root
        return ContextSetup().for_call(call)

    def instructions_for(self, cs: ContextSetup, name: str) -> AgentInstructions:
        return AgentInstructions.for_callable(getattr(type(cs), name), cs)

    def expanded_capture_from_live_app(self) -> str:
        cs = ContextSetup()
        return "\n".join(self.instructions_for(cs, "capture_from_live_app").prompt)

    def write(self) -> Path:
        path = self._root / self._name
        path.write_text(self._content, encoding="utf-8")
        return path


fixture = SpecFixture()


# ── spec ─────────────────────────────────────────────────────────────────────

with description("a ContextSetup"):
    with context("that is created"):
        with it("should be a ContextSetup instance"):
            expect(ContextSetup()).to(be_a(ContextSetup))

    # ── Tool: Convert To Markdown ─────────────────────────────────────────────

    with context("whose convert tool is given a folder with a plain markdown file"):
        with before.all:
            self._root = fixture.temporary_folder()
            fixture._root = self._root
            fixture._name = "notes.md"
            fixture._content = "# Title\n\nSome body text with several words.\n"
            fixture.write()
            self._result = fixture.context_setup_for_a_call().convert(str(self._root))

        with after.all:
            fixture.release()

        with it("should return a ConversionResult"):
            expect(self._result).to(be_a(ConversionResult))

        with it("should list exactly one markdown file"):
            expect(self._result.markdown_files).to(have_len(1))

        with it("should write the markdown file under the markdown/ subdirectory"):
            out = Path(self._result.markdown_files[0])
            expect(out.parent.name).to(equal("markdown"))

        with it("should preserve the file stem"):
            out = Path(self._result.markdown_files[0])
            expect(out.stem).to(equal("notes"))

        with it("should produce one StructureNote"):
            expect(self._result.structure_notes).to(have_len(1))

        with it("should detect the heading depth as 1"):
            note = self._result.structure_notes[0]
            expect(note.heading_depth).to(equal(1))

        with it("should count one heading"):
            note = self._result.structure_notes[0]
            expect(note.heading_count).to(equal(1))

        with it("should count words greater than zero"):
            note = self._result.structure_notes[0]
            expect(note.word_count > 0).to(be_true)

    with context("whose convert tool is given a folder with multiple heading levels"):
        with before.all:
            self._root = fixture.temporary_folder()
            fixture._root = self._root
            fixture._name = "deep.md"
            fixture._content = "# H1\n\n## H2\n\n### H3\n\nsome content words here\n"
            fixture.write()
            self._result = fixture.context_setup_for_a_call().convert(str(self._root))

        with after.all:
            fixture.release()

        with it("should report heading_depth as 3"):
            note = self._result.structure_notes[0]
            expect(note.heading_depth).to(equal(3))

        with it("should count three headings"):
            note = self._result.structure_notes[0]
            expect(note.heading_count).to(equal(3))

    with context("whose convert tool is given a folder with no headings"):
        with before.all:
            self._root = fixture.temporary_folder()
            fixture._root = self._root
            fixture._name = "flat.md"
            fixture._content = "Just plain prose with no headings at all.\n"
            fixture.write()
            self._result = fixture.context_setup_for_a_call().convert(str(self._root))

        with after.all:
            fixture.release()

        with it("should report heading_depth as 0 (flat document)"):
            note = self._result.structure_notes[0]
            expect(note.heading_depth).to(equal(0))

        with it("should report heading_count as 0"):
            note = self._result.structure_notes[0]
            expect(note.heading_count).to(equal(0))

    with context("whose convert tool is given a folder containing an unsupported file type"):
        with before.all:
            self._root = fixture.temporary_folder()
            fixture._root = self._root
            fixture._name = "ignored.csv"
            fixture._content = "col1,col2\nval1,val2\n"
            fixture.write()
            fixture._name = "kept.md"
            fixture._content = "# Kept\n\nContent.\n"
            fixture.write()
            self._result = fixture.context_setup_for_a_call().convert(str(self._root))

        with after.all:
            fixture.release()

        with it("should skip the unsupported file"):
            expect(self._result.markdown_files).to(have_len(1))

        with it("should only include the supported file"):
            expect(Path(self._result.markdown_files[0]).stem).to(equal("kept"))

    with context("whose convert tool is given an empty folder"):
        with before.all:
            self._result = fixture.context_setup_for_a_call().convert(str(fixture.temporary_folder()))

        with after.all:
            fixture.release()

        with it("should return no markdown files"):
            expect(self._result.markdown_files).to(be_empty)

        with it("should return no structure notes"):
            expect(self._result.structure_notes).to(be_empty)

    with context("whose convert tool is given multiple supported files"):
        with before.all:
            self._root = fixture.temporary_folder()
            fixture._root = self._root
            fixture._name = "alpha.md"
            fixture._content = "# Alpha\n\nAlpha content.\n"
            fixture.write()
            fixture._name = "beta.md"
            fixture._content = "# Beta\n\nBeta content.\n"
            fixture.write()
            self._result = fixture.context_setup_for_a_call().convert(str(self._root))

        with after.all:
            fixture.release()

        with it("should produce one entry per file"):
            expect(self._result.markdown_files).to(have_len(2))

        with it("should produce one structure note per file"):
            expect(self._result.structure_notes).to(have_len(2))

    # ── AgentTool: capture_from_live_app (expansion tests) ──────────────────────

    with context("whose capture_from_live_app action is expanded"):
        with it("should instruct the AI to classify external dependencies"):
            prose = fixture.expanded_capture_from_live_app()
            expect("Classify External Dependencies" in prose or "classify" in prose.lower()).to(be_true)

        with it("should mention the complex-stub trigger threshold"):
            prose = fixture.expanded_capture_from_live_app()
            expect("5" in prose and "external" in prose.lower()).to(be_true)

        with it("should write the complex-stub pre-pass as stub-focus-map.md not Stories story-map.md"):
            prose = fixture.expanded_capture_from_live_app()
            expect("tests/stubs/stub-focus-map.md" in prose).to(be_true)
            expect("tests/stubs/story-map.md" in prose).to(be_false)

        with it("should instruct the AI to write external stubs"):
            prose = fixture.expanded_capture_from_live_app()
            expect("stub" in prose.lower()).to(be_true)

        with it("should tell the AI to write global stubs under tests/stubs/{system}/"):
            prose = fixture.expanded_capture_from_live_app()
            expect("tests/stubs/{system}/" in prose).to(be_true)

        with it("should tell the AI domain-owned stubs go on the aggregate"):
            prose = fixture.expanded_capture_from_live_app()
            expect("domain/{aggregate}/stubs/{system}/" in prose).to(be_true)

        with it("should forbid a domain folder inside tests"):
            prose = fixture.expanded_capture_from_live_app()
            expect("never" in prose.lower() and "domain folder" in prose.lower()).to(be_true)

        with it("should scout under sandbox/extracted-context"):
            prose = fixture.expanded_capture_from_live_app()
            expect("sandbox/extracted-context" in prose).to(be_true)

        with it("should accept capture_repo on capture_from_live_app"):
            expect("capture_repo" in signature(ContextSetup.capture_from_live_app).parameters).to(
                be_true
            )

        with it("should tell the AI to pass capture_repo to smoke_test with repo_path and surface"):
            prose = fixture.expanded_capture_from_live_app()
            expect("smoke_test(repo_path=repo_path, surface=surface, capture_repo=capture_repo)" in prose).to(be_true)

        with it("should list smoke_test as a tool to call"):
            prose = fixture.expanded_capture_from_live_app()
            expect("smoke_test" in prose).to(be_true)

        with it("should list scout_app as a tool to call"):
            prose = fixture.expanded_capture_from_live_app()
            expect("scout_app" in prose).to(be_true)

        with it("should list complete_capture as a tool to call"):
            prose = fixture.expanded_capture_from_live_app()
            expect("complete_capture" in prose).to(be_true)

        with it("should mention PASS WARN FAIL review verdicts"):
            prose = fixture.expanded_capture_from_live_app()
            expect("PASS" in prose and "FAIL" in prose).to(be_true)

        with it("should list embed as the final indexing step"):
            prose = fixture.expanded_capture_from_live_app()
            expect("embed" in prose).to(be_true)

    with context("whose capture_from_live_app action tools are resolved"):
        with it("should include smoke_test"):
            cs = ContextSetup()
            func = getattr(type(cs), "capture_from_live_app")
            body = AgentInstructions.for_callable(func, cs)
            expect("smoke_test" in body.tools).to(be_true)

        with it("should include scout_app"):
            cs = ContextSetup()
            func = getattr(type(cs), "capture_from_live_app")
            body = AgentInstructions.for_callable(func, cs)
            expect("scout_app" in body.tools).to(be_true)

        with it("should include complete_capture"):
            cs = ContextSetup()
            func = getattr(type(cs), "capture_from_live_app")
            body = AgentInstructions.for_callable(func, cs)
            expect("complete_capture" in body.tools).to(be_true)

        with it("should include embed from ContextIndex"):
            cs = ContextSetup()
            func = getattr(type(cs), "capture_from_live_app")
            body = AgentInstructions.for_callable(func, cs)
            expect("embed" in body.tools).to(be_true)

    # ── Tool: smoke_test ─────────────────────────────────────────────────────

    with context("whose smoke_test tool is given a running web server"):
        with before.all:
            self._folder = str(fixture.temporary_folder())
            port = fixture.start_test_server()
            self._base_url = f"http://localhost:{port}"
            self._result = fixture.context_setup_for_a_call().smoke_test(
                repo_path=self._folder,
                surface="web",
                base_url=self._base_url,
                entry_paths=["/"],
            )

        with after.all:
            fixture.release()

        with it("should return a SmokeTestResult"):
            expect(self._result).to(be_a(SmokeTestResult))

        with it("should report passed=True when the root is reachable"):
            expect(self._result.passed).to(be_true)

        with it("should contain one ScreenResult for the probed path"):
            expect(self._result.screen_results).to(have_len(1))

        with it("should record status 200 for the root"):
            expect(self._result.screen_results[0].status_code).to(equal(200))

        with it("should write an inventory file"):
            expect(Path(self._result.inventory_path).exists()).to(be_true)

        with it("should write the inventory under tests/stubs/"):
            expect(Path(self._result.inventory_path).as_posix()).to(
                contain("tests/stubs/stub-inventory.md")
            )

    with context("whose smoke_test tool is probing a non-existent server"):
        with before.all:
            self._folder = str(fixture.temporary_folder())
            self._result = fixture.context_setup_for_a_call().smoke_test(
                repo_path=self._folder,
                surface="web",
                base_url="http://localhost:19999",
                entry_paths=["/"],
            )

        with after.all:
            fixture.release()

        with it("should return passed=False when the server is not reachable"):
            expect(self._result.passed).to(be_false)

        with it("should record status 0 for the unreachable path"):
            expect(self._result.screen_results[0].status_code).to(equal(0))

    with context("whose smoke_test tool probes multiple paths"):
        with before.all:
            self._folder = str(fixture.temporary_folder())
            port = fixture.start_test_server()
            self._base_url = f"http://localhost:{port}"
            self._result = fixture.context_setup_for_a_call().smoke_test(
                repo_path=self._folder,
                surface="web",
                base_url=self._base_url,
                entry_paths=["/", "/login"],
            )

        with after.all:
            fixture.release()

        with it("should produce one ScreenResult per path"):
            expect(self._result.screen_results).to(have_len(2))

        with it("should mark all reachable paths as passed"):
            expect(self._result.passed).to(be_true)
