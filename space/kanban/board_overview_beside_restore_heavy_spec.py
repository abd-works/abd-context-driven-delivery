"""Heavy spec: board.overview answered while the cdd server's warm-up restores the main session's saved graph, as it does
right after a restart (#214). The restore ran under the session's practices' lock, which board.overview takes for each
ticket's column, so board.overview waited out the whole restore, and the wait, on a lock that does not count as
waiting, read as a call holding a server thread over 10 s. The saved graph here is tens of megabytes, restored for real
by ``SESSION_OPENING.warm_open_in`` on a thread running in the background, as ``McpHost.warm_open_sessions`` starts it."""
import json
import threading
import time
from pathlib import Path

from expects import be_below, be_true, expect
from mamba import after, before, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[2]).ensure_import_path()

import cdd_guidance.patterns  # noqa: E402,F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.chat_pointer import ChatPointer  # noqa: E402
from harness.agent_tools.thread_waits import BACKGROUND_RUNS, THREAD_WAITS  # noqa: E402
from harness.agent_tools.tool_call import SESSION_OPENING, ToolCall, ToolRequest  # noqa: E402
from harness.graph.graph import Graph  # noqa: E402
from harness.graph.saved_graph import SavedGraph  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from space.kanban.board_tools_examples import ProjectTools  # noqa: E402
from space.session.sessions import SERVED_SESSIONS  # noqa: E402

# How many copies of a shop of two classes the main session's saved graph holds: tens of megabytes, a restore of
# seconds.
COPIES = 6000
CART = "export class Cart {\n  total() { return 1; }\n  place(a, b, c, d, e, f) { return a; }\n}\n"
TILL = "import { Cart } from './cart';\n\nexport class Till {\n  charge(cart: Cart): number { return cart.total(); }\n}\n"
# The longest board.overview may take beside the restore, by the clock and running Python: it takes a tenth of that alone.
OVERVIEW_BUDGET_SECONDS = 1.0
# How long into the restore board.overview is asked.
ASKED_INTO_RESTORE_SECONDS = 0.3
CHAT = "board-overview-beside-restore-heavy-spec"


def saved_in_main(project: ProjectTools) -> int:
    """The main session's saved graph written: the whole read of a shop of two classes, its nodes and edges copied COPIES
    times, each copy in a folder of its own. The size of the file written."""
    shop = project.root / "shop" / "src"
    shop.mkdir(parents=True)
    (shop / "cart.ts").write_text(CART, encoding="utf-8")
    (shop / "till.ts").write_text(TILL, encoding="utf-8")
    graph = Graph()
    graph.load_working_copy(str(project.root), {"clean_engineering": "shop"}, force=True)
    document = SavedGraph.from_graph(graph).document
    practice = document["practices"]["clean_engineering"]
    nodes, edges = json.dumps(practice["nodes"]), json.dumps(practice["edges"])
    practice["nodes"] = [node for index in range(COPIES) for node in json.loads(nodes.replace("src/", f"src/copy{index}/"))]
    practice["edges"] = [edge for index in range(COPIES) for edge in json.loads(edges.replace("src/", f"src/copy{index}/"))]
    saved = SERVED_SESSIONS.of_project(project.root.resolve()).current().session_graph.saved_file
    saved.parent.mkdir(parents=True, exist_ok=True)
    return SavedGraph.from_document(document).written_at(saved).stat().st_size


def warm_up_started(project: ProjectTools) -> threading.Thread:
    """The server's warm-up of the open sessions, on a thread of its own, once main's restore is under way."""
    root = project.root.resolve()

    def warmed() -> None:
        with BACKGROUND_RUNS.running("warm-open-sessions, restoring the open sessions' saved graphs as the server starts"):
            SESSION_OPENING.warm_open_in(ToolCall(project=root, request=ToolRequest(answers_a_chat=True)))

    warm_up = threading.Thread(target=warmed, name="warm-open-sessions")
    warm_up.start()
    warm_up.join()
    while not any(run.name.startswith("warm-graph-main") for run in BACKGROUND_RUNS.now):
        time.sleep(0.01)
    time.sleep(ASKED_INTO_RESTORE_SECONDS)
    return next(thread for thread in threading.enumerate() if thread.name == "warm-graph-main")


def overview_answered(project: ProjectTools) -> tuple[float, float]:
    """board.overview as the chat bar reads it, written out as the answer is sent: the seconds it took by the clock, and
    those it ran Python, its waits that count as waiting left out."""
    call = ToolCall({}, project.root.resolve(), ToolRequest(tool="board.overview", chat=ChatPointer(CHAT)))
    thread = threading.get_ident()
    waited = THREAD_WAITS.seconds_waited(thread)
    began = time.perf_counter()
    json.dumps(project.server.answer("board.overview", call), default=data_of)
    took = time.perf_counter() - began
    return took, took - (THREAD_WAITS.seconds_waited(thread) - waited)


with description("board.overview while the main session's saved graph is restored as the server starts") as self:
    with before.all:
        self.project = ProjectTools()
        saved_in_main(self.project)
        SERVED_SESSIONS.forget_under(self.project.root.resolve())
        restore = warm_up_started(self.project)
        self.took, self.ran = overview_answered(self.project)
        self.restoring_after = restore.is_alive()
        restore.join()

    with after.all:
        SERVED_SESSIONS.forget_under(self.project.root.resolve())
        self.project.close()

    with it("should be answered while the restore still runs"):
        expect(self.restoring_after).to(be_true)

    with it("should be answered within its budget by the clock"):
        expect(self.took).to(be_below(OVERVIEW_BUDGET_SECONDS))

    with it("should run Python within its budget, never waiting on the restore uncounted"):
        expect(self.ran).to(be_below(OVERVIEW_BUDGET_SECONDS))
