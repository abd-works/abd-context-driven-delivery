"""Heavy spec: board.overview and server-health.report answered while a restarted cdd server warms several open sessions
at once, each restoring a large saved graph and catching up a file changed since it was saved (#217).

Seen on main, 2026-12-13: right after a restart, server-health.report held a server thread over 10 s beside
board.overview, and after the next one board.overview held one over 10 s beside four sessions' warms. Reproduced on a
throwaway server holding copies of three sessions' saved graphs of some 220 MB each: every session's catch-up ran on a
thread of its own at once, each taking its worker's answers into the graph and saving the graph in the server's
interpreter, and none of them gave way to the calls beside them. Here three sessions of a small throwaway project each
hold a saved graph of a few megabytes, chats have each one open, and the warm runs as ``McpHost.warm_open_sessions``
starts it, with real kept workers, while board.overview and server-health.report are asked again and again as a chat's
calls. The run holds a memory budget, this process and its workers together: with graphs of some 170 MB each it took
14 GB, left the machine 1 GB and starved the live cdd server (#227).

Since card 03161d30b750 the server warms main's graph alone, and each other session's graph is read when a call first
asks for it: warming every chat's session held about 1,700 MB on 2026-12-14 that nothing had asked for in 25 minutes."""
import json
import threading
import time
from pathlib import Path

from expects import be_below, contain, equal, expect
from mamba import after, before, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.patterns  # noqa: E402,F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.chat_pointer import ChatPointer  # noqa: E402
from harness.agent_tools.thread_waits import BACKGROUND_RUNS  # noqa: E402
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, SESSION_OPENING, ToolCall, ToolRequest  # noqa: E402
from harness.diagnostics.server_health import ServerHealth  # noqa: E402
from harness.graph.memory_spec_support import ProcessTreeMemory  # noqa: E402
from harness.graph.spec_support import opened_whole  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from space.kanban.board_tools_examples import ProjectTools  # noqa: E402
from space.session.sessions import SERVED_SESSIONS  # noqa: E402
from space.work_state import WorkState  # noqa: E402

# How many copies of the shop's code each session's saved graph holds: a few megabytes, so three sessions and their
# workers fit the memory budget; 6000 copies, some 170 MB each, took 14 GB (#227).
COPIES = 150
CART = "export class Cart {\n  total() { return 1; }\n  place(a, b, c, d, e, f) { return a; }\n}\n"
TILL = "import { Cart } from './cart';\n\nexport class Till {\n  charge(cart: Cart): number { return cart.total(); }\n}\n"
# The folder of the shop's code, as the graph's nodes name it.
SHOP = "shop/src/"
# How many files of the shop no catch-up reads again.
UNCHANGED_FILES = 8
# The sessions chats have open; only main's is warmed as the server starts.
SESSIONS = ("main", "second", "third")
# The longest board.overview or server-health.report may take by the clock while the sessions warm.
CALL_BUDGET_SECONDS = 2.0
# The longest the warms and their catch-ups are given to end.
WARM_LIMIT_SECONDS = 300.0
# The most memory this spec's process may hold at once, in MB.
MEMORY_BUDGET_MB = 1024
# How long a call waits before it is asked again.
ASKED_AGAIN_SECONDS = 0.2
# The threads a restart's warm starts for each session: its warm read.
WARM_RUNS = ("warm-graph-",)


def _shop_saved_in(project: ProjectTools, session: str) -> Path:
    """The session's saved graph written as its own graph, opened by names, opens every file of the project and saves
    it, with its manifest: the saved graph holds the session's roots, so a start opens on it and catches up only what
    changed since. Every session working on the whole project saves in the one file of its checkout (Graph.saved_in)."""
    sessions = SERVED_SESSIONS.of_project(project.root.resolve())
    held = sessions.named(session) or sessions.create(session)
    graph = opened_whole(held.session_graph.graph, project.root.resolve())
    graph.save_json()
    return held.session_graph.saved_file


def _shop_copied_in(saved: Path) -> None:
    """The nodes and edges of the shop's code in the saved graph copied COPIES times, each copy in a folder of its own.
    Copied only once every session's graph is saved: a session with no graph of its own starts from main's (CDR 0007),
    so copying main's first had each later session copy main's copies again, COPIES times more each time (#227)."""
    document = json.loads(saved.read_text(encoding="utf-8"))
    practice = document["practices"]["clean_engineering"]
    shop_nodes = [json.dumps(node) for node in practice["nodes"] if SHOP in json.dumps(node)]
    shop_edges = [json.dumps(edge) for edge in practice["edges"] if SHOP in json.dumps(edge)]
    practice["nodes"] += [json.loads(node.replace(SHOP, f"{SHOP}copy{index}/")) for index in range(COPIES) for node in shop_nodes]
    practice["edges"] += [json.loads(edge.replace(SHOP, f"{SHOP}copy{index}/")) for index in range(COPIES) for edge in shop_edges]
    saved.write_text(json.dumps(document, separators=(",", ":")), encoding="utf-8")


def _opened_by_a_chat_each(project: ProjectTools) -> None:
    """A chat working in the project with each session open, as the cdd server keeps them by the chat's id."""
    for index, session in enumerate(SESSIONS):
        WorkState(project.root.resolve(), f"restart-warms-several-sessions-{index}").session = session


def _warm_started(project: ProjectTools) -> None:
    """The server's warm of the open sessions, as ``McpHost.warm_open_sessions`` starts it."""
    with BACKGROUND_RUNS.running("warm-open-sessions, restoring the open sessions' saved graphs as the server starts"):
        SESSION_OPENING.warm_open_in(ToolCall(project=project.root.resolve(), request=ToolRequest(answers_a_chat=True)))


def _warming() -> list[str]:
    """The threads of the warm and its catch-ups running now."""
    return [thread.name for thread in threading.enumerate() if thread.name.startswith(WARM_RUNS)]


def _cart_total_opened_in_main(project: ProjectTools) -> str:
    """The text of Cart's total as main's warmed graph holds it once a call opens the cart's file: a graph opened by
    names forgets the nodes of a file changed since it was saved and reads that file when a node of it is opened (CDR
    0007); nothing reads it after a call answers (card 1032736f2259)."""
    graph = SERVED_SESSIONS.of_project(project.root.resolve()).named("main").session_graph.graph
    graph.reads.open_files([project.root.resolve() / SHOP / "cart.ts"])
    totals = [node for node in graph.practices.opened["clean_engineering"].reading.in_graph.nodes("Operation") if node.name == "total" and node.source.file.endswith(f"{SHOP}cart.ts")]
    return "".join(node.source.text for node in totals)


class _CallsAsked:
    """board.overview and server-health.report asked again and again as a chat's calls, each the longest it took."""

    def __init__(self, project: ProjectTools) -> None:
        self._project = project
        self._root = project.root.resolve()
        self.longest = {"board.overview": 0.0, "server-health.report": 0.0}
        self.runs_seen: set[str] = set()

    def asked_once(self) -> None:
        self._timed("board.overview", lambda call: self._project.server.answer("board.overview", call))
        self._timed("server-health.report", lambda call: ServerHealth(self._root).report())
        self.longest = {tool: 0.0 for tool in self.longest}

    def asked_until_warmed(self) -> None:
        began = time.monotonic()
        while time.monotonic() - began < WARM_LIMIT_SECONDS:
            warming = _warming()
            self.runs_seen.update(warming)
            if not warming and self.runs_seen:
                return
            self._timed("board.overview", lambda call: self._project.server.answer("board.overview", call))
            self._timed("server-health.report", lambda call: ServerHealth(self._root).report())
            time.sleep(ASKED_AGAIN_SECONDS)

    def _timed(self, tool: str, answered) -> None:
        call = ToolCall({}, self._root, ToolRequest(tool=tool, chat=ChatPointer("restart-warms-several-sessions-0"), answers_a_chat=True))
        began = time.perf_counter()
        with CALLS_BEING_ANSWERED.answering(call):
            json.dumps(answered(call), default=data_of)
        self.longest[tool] = max(self.longest[tool], time.perf_counter() - began)


def _warmed(spec) -> None:
    """The project made, its sessions' graphs saved and a file changed since, opened by a chat each, then warmed as a
    restarted server warms them, with the calls asked until every warm has ended."""
    spec.project = ProjectTools()
    shop = spec.project.root / "shop" / "src"
    shop.mkdir(parents=True)
    (shop / "cart.ts").write_text(CART, encoding="utf-8")
    (shop / "till.ts").write_text(TILL, encoding="utf-8")
    # Files unchanged beside the one changed, so the catch-up reads that one again rather than the whole project.
    for index in range(UNCHANGED_FILES):
        (shop / f"shelf{index}.ts").write_text(f"export class Shelf{index} {{\n  size() {{ return {index}; }}\n}}\n", encoding="utf-8")
    # The sessions share the checkout's one saved graph, so its shop is copied once, however many sessions saved it.
    for saved in dict.fromkeys(_shop_saved_in(spec.project, session) for session in SESSIONS):
        _shop_copied_in(saved)
    # A file changed since the graphs were saved, which each session's catch-up reads in its worker.
    (shop / "cart.ts").write_text(CART.replace("return 1", "return 12"), encoding="utf-8")
    _opened_by_a_chat_each(spec.project)
    SERVED_SESSIONS.forget_under(spec.project.root.resolve())
    spec.calls = _CallsAsked(spec.project)
    # Each asked once before the warm, so what is timed is the warm beside them, not their own first answer.
    spec.calls.asked_once()
    warm = threading.Thread(target=_warm_started, args=(spec.project,), name="warm-open-sessions")
    warm.start()
    warm.join()
    spec.calls.asked_until_warmed()


with description("a restarted cdd server, with chats on several sessions, warming main's saved graph") as self:
    with before.all:
        with ProcessTreeMemory() as self.memory:
            _warmed(self)

    with after.all:
        SERVED_SESSIONS.forget_under(self.project.root.resolve())
        self.project.close()

    with it("should warm main's graph"):
        expect(self.calls.runs_seen).to(contain("warm-graph-main"))

    with it("should leave the graph of every other session a chat has open until a call asks for it"):
        expect([run for run in self.calls.runs_seen if run.startswith("warm-graph-") and run != "warm-graph-main"]).to(equal([]))

    with it("should read the file changed since the graphs were saved when a call opens it"):
        expect(_cart_total_opened_in_main(self.project)).to(contain("return 12"))

    with it("should answer board.overview within its budget all along"):
        expect(self.calls.longest["board.overview"]).to(be_below(CALL_BUDGET_SECONDS))

    with it("should answer server-health.report within its budget all along"):
        expect(self.calls.longest["server-health.report"]).to(be_below(CALL_BUDGET_SECONDS))

    with it("should hold its process and its workers within the memory budget all along"):
        expect(self.memory.highest).to(be_below(MEMORY_BUDGET_MB))
