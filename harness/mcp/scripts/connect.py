"""Run before something connects to the cdd server: start the server when none answers, then name the project.

The installer copies this file to ``~/.cdd/connect.py``. In Claude Code the cdd plugin runs it with ``--start`` when a
chat starts, which only starts the server; the server names a Claude Code chat's project from its connection. Run with
the project's folder as its argument, it prints the headers to send, so every request says which project it works on. A
language adapter runs it with ``--address`` and reads the server's address from it too, so only the server reads and
writes the file it publishes its address in."""
from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from harness.mcp.mcp_address import McpAddress

HOME =Path(__file__).resolve().parent
ADDRESS_FLAG = "--address"
# Start the server when none answers, and print nothing: what the cdd plugin's chat-start hook runs.
START_FLAG = "--start"
# Claude Code runs a chat's tools, this script among them, with the chat's id in this variable. The id stays the same
# when the chat moves to another folder, which the folder Claude Code fills into the arguments does not.
CHAT_ID_VARIABLE = "CLAUDE_CODE_SESSION_ID"
# The chat header always goes, so the server never refuses a second time for a chat this script has already named:
# an IDE that gives no chat id sends this in its place.
UNNAMED_CHAT = "unnamed"


# An install swaps the pinned runtime in place, and for those seconds its code cannot be imported. The script waits that
# long rather than exit, because a header helper that prints nothing leaves its chat cut off from cdd until a reload.
RUNTIME_SWAP_SECONDS = 30
RUNTIME_RETRY_SECONDS = 0.5


# While a chat starts every file a Python import reads is slow, so the script imports only what names the server and the
# chat. The framework that starts a server loads only when none answers.
def main() -> None:
    import_runtime()
    from harness.mcp.mcp_address import McpAddress
    from harness.process.claude_chat_process import ClaudeChatProcess

    address = lane_address(HOME)
    ensure_server(address, restarts_other_code=START_FLAG in sys.argv[1:])
    if START_FLAG in sys.argv[1:]:
        return
    process = ClaudeChatProcess.from_ancestors()
    print(json.dumps(answer(sys.argv[1:], address, process.pid if process is not None else None)))


def lane_address(home: Path) -> McpAddress:
    """The server the cdd home in home runs: an app started with the dev lane's home talks to the dev lane's server,
    which serves the feature, whatever project it names."""
    from harness.mcp.mcp_address import McpAddress

    return McpAddress.of_home(home)


def ensure_server(address: McpAddress, restarts_other_code: bool = False) -> None:
    """Start the lane's front door, or a server behind it, when the front door at address says it has no live server:
    a server whose heartbeat is fresh is busy at worst, and is left alone however slowly it answers. With
    restarts_other_code, as when a chat starts, a live server that runs other code than the home names is restarted on
    it too; a headers helper never waits for that, since Claude Code would not wait for the helper."""
    from harness.mcp.lane_front_door import LaneFrontDoor

    status = LaneFrontDoor(address).status()
    if status is not None and status.has_live_server and not (restarts_other_code and runs_other_code(status.source)):
        return
    from harness.mcp.cdd_home import CddHome
    from harness.mcp.mcp_daemon import McpDaemon

    McpDaemon(CddHome(HOME), address).ensure()


def runs_other_code(source: str) -> bool:
    """Whether a server running the code in source runs other code than the home's runtime record names. Asked here from
    the record alone, since the daemon, which decides whether to restart it, loads the framework; a server that does not
    say what it runs is left alone."""
    named = json.loads((HOME / "runtime.json").read_text(encoding="utf-8"))["source"]
    return bool(source) and os.path.normcase(str(Path(source).resolve())) != os.path.normcase(str(Path(named).resolve()))


def import_runtime() -> None:
    """Put the pinned runtime on the import path and import the modules main needs, retrying while an install swaps it.
    The last failure is raised once the swap has taken longer than an install ever does."""
    waited = 0.0
    while True:
        try:
            _import_pinned_runtime()
            return
        except (OSError, ValueError, KeyError, ImportError) as failure:
            if waited >= RUNTIME_SWAP_SECONDS:
                raise
            if isinstance(failure, ImportError):
                _forget_partial_imports()
        time.sleep(RUNTIME_RETRY_SECONDS)
        waited += RUNTIME_RETRY_SECONDS


def _import_pinned_runtime() -> None:
    runtime = json.loads((HOME / "runtime.json").read_text(encoding="utf-8"))
    if runtime["source"] not in sys.path:
        sys.path.insert(0, runtime["source"])
    import harness.mcp.lane_front_door  # noqa: F401
    import harness.mcp.mcp_address  # noqa: F401
    import harness.process.claude_chat_process  # noqa: F401


def _forget_partial_imports() -> None:
    """A failed import can leave half-loaded harness modules behind, which the next try would reuse."""
    for name in [name for name in sys.modules if name == "harness" or name.startswith("harness.")]:
        del sys.modules[name]


def answer(arguments: list[str], address: McpAddress, chat_process: int | None = None) -> dict:
    """What the script prints: the headers alone for an IDE's ``headersHelper``, or, asked with ``--address``, the
    server's address with the headers, for a language adapter that connects on its own. A Claude Code chat's id goes
    in the chat header, and chat_process, the Claude Code process that runs this script, goes with it, so the server reads the folder the chat's session works in now on every call. A language adapter is a server
    of its own, such as the session board, that serves every chat, so it names only its project: carrying the chat
    that happened to start it would make the cdd server follow that chat's folder instead."""
    from harness.mcp.mcp_address import CHAT_HEADER, CHAT_PROCESS_HEADER, PROJECT_HEADER

    is_language_adapter = ADDRESS_FLAG in arguments
    names_its_process = not is_language_adapter and chat_process is not None
    headers = {
        PROJECT_HEADER: project_folder([word for word in arguments if word != ADDRESS_FLAG]),
        CHAT_HEADER: UNNAMED_CHAT if is_language_adapter else os.environ.get(CHAT_ID_VARIABLE, "").strip() or UNNAMED_CHAT,
        **({CHAT_PROCESS_HEADER: str(chat_process)} if names_its_process else {}),
    }
    return {"url": address.url, "headers": headers} if is_language_adapter else headers


def project_folder(arguments: list[str]) -> str:
    """The chat's folder: the cdd plugin passes ``${CLAUDE_PROJECT_DIR}``, which Claude Code fills in with it. An IDE
    that passes nothing runs this script in the open project. Text still reading ``${`` was never filled in."""
    named = arguments[0] if arguments else ""
    return named if named and not named.startswith("${") else os.getcwd()


if __name__ == "__main__":
    main()
