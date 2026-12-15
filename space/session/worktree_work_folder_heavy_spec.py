"""A cdd server serving a git worktree of a project keeps the graph of the session it works in inside that worktree, and
leaves the main checkout's own session graph as it was (card 9bdc641bb67d).

Seen on 2026-12-13: a server serving a scratch worktree of this repository opened main's session, whose work folder was
the main checkout's ``.sessions/main``; it found the saved graph read from the main checkout's roots, read the whole
worktree again, and saved that graph over the live ``.sessions/main/graph.json``, and its board's progress cache over
main's too. Heavy: real git makes the main checkout and its worktree, both in the temporary folder, and a cdd server of
its own, on its own port and throwaway ``~/.cdd``, serves the worktree, so no server ever serves a worktree of this
repository."""
import asyncio
import json
import subprocess
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_true, equal, expect
from mamba import after, before, description, it

from harness.git.folder_deletion import FolderDeletion
from harness.mcp.spec_support import SpecServer
from space.session.spec_support.throwaway_project import SPEC_RUN_HOME
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_SESSIONS = "space.session.sessions:Sessions"
_GRAPH = "harness.graph.graph:Graph"
_CALL_SECONDS = 180
_STORY_MAP = """\
# (E) Sell Books

## (E) Take Orders

### (S) Customer --> Place Order
"""
# What the main checkout's own session graph holds before the server on its worktree runs: any change to it is the fault.
_MAIN_GRAPH = '{"kept": "the main checkout\'s own graph"}'


def _git(folder: Path, *args: str) -> None:
    subprocess.run(["git", *args], cwd=folder, capture_output=True, text=True, check=True)


def _main_checkout_with_worktree(top: Path) -> tuple[Path, Path]:
    """A project committed with a story map, its main session's saved graph kept in its own ``.sessions/main``, and a
    git worktree of it on a branch no session owns, as a scratch worktree is made."""
    main = top / "main"
    (main / ".context").mkdir(parents=True)
    (main / ".context" / "story-map.md").write_text(_STORY_MAP, encoding="utf-8")
    (main / ".gitignore").write_text(".sessions/\n", encoding="utf-8")
    _git(main, "init", "-q", "-b", "main")
    _git(main, "-c", "user.email=spec@example.com", "-c", "user.name=spec", "add", "-A")
    _git(main, "-c", "user.email=spec@example.com", "-c", "user.name=spec", "commit", "-q", "-m", "story map")
    (main / ".sessions" / "main").mkdir(parents=True)
    (main / ".sessions" / "main" / "graph.json").write_text(_MAIN_GRAPH, encoding="utf-8")
    worktree = top / "scratch"
    _git(main, "worktree", "add", "-q", "-b", "scratch", str(worktree))
    return main, worktree


async def _graph_saved(server: SpecServer, worktree: Path) -> str:
    """The path the worktree's session graph is saved at, read from the worktree's story map and saved through the
    server, as a chat working in the worktree does."""
    async with server.chat(worktree, _CALL_SECONDS) as chat:
        loaded = {"folder": str(worktree), "practices": ["stories"], "files": [".context/story-map.md"]}
        await chat.call_tool("graph.load_files", arguments=loaded)
        return json.loads((await chat.call_tool("graph.save_json", arguments={})).content[0].text)["path"]


with description("a cdd server serving a git worktree of a project") as self:
    with before.all:
        SPEC_RUN_HOME.ensure()
        self.top = Path(SPEC_FOLDERS.made(prefix="worktree-graph-")).resolve()
        self.main, self.worktree = _main_checkout_with_worktree(self.top)
        self.server = SpecServer((_SESSIONS, _GRAPH))
        self.server.start()
        try:
            self.saved = Path(asyncio.run(_graph_saved(self.server, self.worktree))).resolve()
        finally:
            self.server.stop()

    with after.all:
        # Git writes its object files read-only, which a plain removal cannot delete on Windows.
        FolderDeletion(self.top).delete()

    with it("should save the session's graph in the worktree's own .sessions"):
        expect(self.saved).to(equal(self.worktree / ".sessions" / "main" / "graph.json"))

    with it("should write the graph it saved"):
        expect(self.saved.is_file()).to(be_true)

    with it("should leave the main checkout's own session graph as it was"):
        expect((self.main / ".sessions" / "main" / "graph.json").read_text(encoding="utf-8")).to(equal(_MAIN_GRAPH))
