"""How the connect script names the project a chat's cdd calls are for."""

import importlib.util
import json
import os
import shutil
import sys
import threading
from pathlib import Path

from expects import be_true, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.mcp.mcp_address import CHAT_HEADER, CHAT_PROCESS_HEADER, PROJECT_HEADER, McpAddress

_SCRIPT = Path(__file__).resolve().parent / "scripts" / "connect.py"
_ADDRESS = McpAddress(8790)
_URL = _ADDRESS.url
_REPOSITORY = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("cdd_connect", _SCRIPT)
connect = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(connect)

# What the pinned runtime's modules build on, loaded with the spec, so an example that imports the runtime times the wait
# for its record and the runtime's own modules rather than the standard library's HTTP client and the toolset framework.
import http.client  # noqa: E402,F401
import harness.process.claude_chat_process  # noqa: E402,F401
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402


with description("the project a chat's connect script names"):
    with context("with the chat's folder passed by the cdd plugin"):
        with it("should be that folder"):
            expect(connect.project_folder([r"C:\dev\pets"])).to(equal(r"C:\dev\pets"))

    with context("with a folder Claude Code never filled in"):
        with it("should be the folder the script runs in"):
            expect(connect.project_folder(["${CLAUDE_PROJECT_DIR}"])).to(equal(os.getcwd()))

    with context("with no folder passed"):
        with it("should be the folder the script runs in"):
            expect(connect.project_folder([])).to(equal(os.getcwd()))


with description("what a chat's connect script prints") as self:
    with before.each:
        self.prior_chat = os.environ.pop(connect.CHAT_ID_VARIABLE, None)

    with after.each:
        os.environ.pop(connect.CHAT_ID_VARIABLE, None)
        if self.prior_chat is not None:
            os.environ[connect.CHAT_ID_VARIABLE] = self.prior_chat

    with context("for an IDE's headers helper, with the chat's folder passed"):
        with it("should be the headers alone, naming that folder and an unnamed chat"):
            expect(connect.answer([r"C:\dev\pets"], _ADDRESS)).to(equal({PROJECT_HEADER: r"C:\dev\pets", CHAT_HEADER: connect.UNNAMED_CHAT}))

    with context("for a Claude Code chat's headers helper"):
        with it("should name the chat, so the server can follow it to the folder it works in now"):
            os.environ[connect.CHAT_ID_VARIABLE] = "chat-7"
            expect(connect.answer([r"C:\dev\pets"], _ADDRESS)).to(equal({PROJECT_HEADER: r"C:\dev\pets", CHAT_HEADER: "chat-7"}))

    with context("for a headers helper run by a Claude Code chat process"):
        with it("should name that process, so the server can read the folder its session works in now"):
            headers = connect.answer([r"C:\dev\pets"], _ADDRESS, 40364)
            expect(headers[CHAT_PROCESS_HEADER]).to(equal("40364"))

    with context("for a language adapter, asked for the server's address in the project's folder"):
        with it("should be the server's address with the headers naming the folder it runs in"):
            expect(connect.answer(["--address"], _ADDRESS)).to(equal({"url": _URL, "headers": {PROJECT_HEADER: os.getcwd(), CHAT_HEADER: connect.UNNAMED_CHAT}}))

        # A board or graph server started from a chat serves every chat, so it never takes on the chat that started it:
        # the server would otherwise follow that chat to its folder and show that repository to everyone.
        with context("that a Claude Code chat started"):
            with it("should name only the project, never the chat or its process"):
                os.environ[connect.CHAT_ID_VARIABLE] = "chat-7"
                answer = connect.answer(["--address"], _ADDRESS, 40364)
                expect(answer["headers"]).to(equal({PROJECT_HEADER: os.getcwd(), CHAT_HEADER: connect.UNNAMED_CHAT}))


# An install swaps the pinned runtime in place; a headers helper that exits then prints nothing, and its chat is cut
# off from cdd until a reload, so the script waits out the swap.
with description("the pinned runtime a chat's connect script imports") as self:
    with before.each:
        self.prior = (connect.HOME, connect.RUNTIME_SWAP_SECONDS, connect.RUNTIME_RETRY_SECONDS)
        self.home = Path(SPEC_FOLDERS.made())
        connect.HOME = self.home
        connect.RUNTIME_RETRY_SECONDS = 0.005

    with after.each:
        connect.HOME, connect.RUNTIME_SWAP_SECONDS, connect.RUNTIME_RETRY_SECONDS = self.prior
        shutil.rmtree(self.home, ignore_errors=True)

    with context("that an install is swapping, its record written a moment later"):
        with it("should import it once the record is there"):
            connect.RUNTIME_SWAP_SECONDS = 5
            record = json.dumps({"source": str(_REPOSITORY)})
            threading.Timer(0.02, lambda: (self.home / "runtime.json").write_text(record, encoding="utf-8")).start()
            connect.import_runtime()
            expect("harness.mcp.mcp_address" in sys.modules).to(be_true)

    with context("whose record stays missing longer than an install swaps it"):
        with it("should fail, naming the missing record"):
            connect.RUNTIME_SWAP_SECONDS = 0.02
            expect(connect.import_runtime).to(raise_error(FileNotFoundError))


with description("the server a connect script reaches"):
    # Seen live 2026-11-17: the Files app of a dev-lane session, started with the dev lane's home, ran its calls through
    # ~/.cdd/dev/connect.py, which answered the stable lane's port; a session kept in the main checkout is the stable
    # lane's project there, so main's code answered every call of the feature being served.
    with context("in the stable lane's home"):
        with it("should be the stable lane's server"):
            expect(connect.lane_address(Path.home() / ".cdd").port).to(equal(McpAddress().port))

    with context("running other code than the home names"):
        with it("should be taken for one to restart when a chat starts"):
            prior, connect.HOME = connect.HOME, Path(SPEC_FOLDERS.made())
            (connect.HOME / "runtime.json").write_text(json.dumps({"source": str(_REPOSITORY)}), encoding="utf-8")
            asked = [connect.runs_other_code(source) for source in (str(_REPOSITORY / "older"), str(_REPOSITORY), "")]
            shutil.rmtree(connect.HOME, ignore_errors=True)
            connect.HOME = prior
            expect(asked).to(equal([True, False, False]))

    with context("in the dev lane's home"):
        with it("should be the dev lane's server, on the port after the stable lane's"):
            expect(connect.lane_address(Path.home() / ".cdd" / "dev").port).to(equal(McpAddress().port + 1))
