"""A render, and the validate an agent runs after it, refresh the session's graph with only the files they name, called
by a chat through a real cdd server on a session whose graph the server opened from the graph it saved. Heavy: the spec
starts two cdd servers of its own, one after the other, from throwaway ``~/.cdd`` folders, on a throwaway project.

Defect #127: in pml-web, a render of one file refreshed the session's graph, and the refresh ran every practice's read
again. Clean Engineering's read links every call and statement of the working copy's code again, whatever the refresh
names, so the refresh took minutes in a worker while validate calls waited on the graph. The refresh read the text of
every code file again, so a code file changed on disk but named by no call shows which files a refresh read: a refresh
that reads only the files it names leaves that file's nodes and edges as the graph read them."""
import asyncio
import json
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_empty, equal, expect
from mamba import after, before, description, it

from harness.mcp.spec_support import SpecServer
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

_TOOLSETS = (
    "cdd_guidance.practices.clean_engineering.clean_engineering:CleanEngineering",
    "harness.graph.graph:Graph",
    "cdd_guidance.actions.render.render:Render",
    "cdd_guidance.actions.validate.validate:Validate",
    "space.session.sessions:Sessions",
)
_CALL_SECONDS = 300
_PRACTICES = ["stories", "ddd", "ux", "clean_engineering", "bdd"]
_STORY_MAP = ".context/story-map.md"
_STORY_MAP_TEXT = """# (E) Manage Customer Orders

## (E) Place New Order

### (S) Customer --> Place Order
"""
_CODE = "shop/cart.py"
_CODE_TEXT = '''def audit() -> None:
    """Audit what the cart holds."""


class Cart:
    """Cart holds line items and places orders."""

    def place(self) -> None:
        pass
'''
# A statement the code file gains on disk after the graph was saved: its folder then invokes audit when it is imported.
_CALLED_ON_IMPORT = "\n\naudit()\n"


def _project() -> ThrowawayProject:
    project = ThrowawayProject()
    for name, text in {_STORY_MAP: _STORY_MAP_TEXT, _CODE: _CODE_TEXT}.items():
        path = project.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return project


async def _called(server: SpecServer, project: Path, *calls: tuple[str, dict]) -> list[tuple[bool, str]]:
    """Each tool's answer to one chat on project, in order: whether it failed, and its text."""
    answers: list[tuple[bool, str]] = []
    async with server.chat(project, _CALL_SECONDS) as chat:
        for tool, arguments in calls:
            result = await chat.call_tool(tool, arguments=arguments)
            answers.append((bool(result.isError), result.content[0].text))
    return answers


def _with_server(run):
    """What run answers, given a cdd server started for it and stopped after it."""
    server = SpecServer(_TOOLSETS)
    server.start()
    try:
        return run(server)
    finally:
        server.stop()


def _invokes_audit(saved: Path) -> list[str]:
    """Each invokes edge to audit the graph saved at saved holds."""
    edges = json.loads(saved.read_text(encoding="utf-8"))["practices"]["clean_engineering"]["edges"]
    return sorted(f"{edge['parent']} -> {edge['child']}" for edge in edges if edge["kind"] == "invokes" and edge["child"].endswith(":audit:_module"))


with description("a render and a validate called through a cdd server, on a session whose graph was saved") as self:
    with before.all:
        self.project = _project()
        root = self.project.root
        # The first server loads every file of the session's project and saves its graph in the session's folder.
        load = ("graph.load_files", {"folder": str(root), "practices": _PRACTICES, "files": ["."]})
        save = ("graph.save_json", {})
        self.loaded = _with_server(lambda server: asyncio.run(_called(server, root, load, save)))
        self.saved = next(root.glob(".sessions/*/graph.json"))
        self.saved_text = self.saved.read_text(encoding="utf-8")
        self.log = self.saved.parent / "session.log"
        self.logged_before = self.log.read_text(encoding="utf-8") if self.log.is_file() else ""
        # A change made on disk, which no call names to the graph.
        code = root / _CODE
        code.write_text(code.read_text(encoding="utf-8") + _CALLED_ON_IMPORT, encoding="utf-8")
        # A second server, as after a restart, opens the session's graph from the graph the first one saved.
        render = ("render.render", {"guidance": "stories-story-map", "format": "drawio", "paths": [_STORY_MAP], "source": "markdown"})
        validate = ("validate.validate", {"guidance": "stories-story-map", "paths": [_STORY_MAP]})
        held = ("graph.save_json", {})
        refresh_code = ("graph.refresh", {"paths": [_CODE]})

        def run(server: SpecServer) -> None:
            self.rendered, self.validated = asyncio.run(_called(server, root, render, validate))
            self.saved_after_calls = self.saved_text == self.saved.read_text(encoding="utf-8")
            self.logged_after_calls = (self.log.read_text(encoding="utf-8") if self.log.is_file() else "")[len(self.logged_before):]
            # Saving the graph the server holds shows what the calls read into it.
            (_saved, held_answer), = asyncio.run(_called(server, root, held))
            self.held_after_calls = _invokes_audit(Path(json.loads(held_answer)["path"]))
            (_failed, self.refreshed), held_again = asyncio.run(_called(server, root, refresh_code, held))
            self.held_after_refreshing_code = _invokes_audit(Path(json.loads(held_again[1])["path"]))
        _with_server(run)

    with after.all:
        OPEN_PROJECTS.close_all()

    with it("should load every file of the session's project and save its graph first"):
        expect([failed for failed, _answer in self.loaded]).to(equal([False, False]))

    with it("should render the story map"):
        expect((self.rendered[0], (self.project.root / ".context" / "story-map.drawio").is_file())).to(equal((False, True)))

    with it("should validate the story map with the session's graph"):
        expect((self.validated[0], "graph" in self.validated[1])).to(equal((False, True)))

    with it("should read no whole graph, which would save the session's graph again"):
        expect(self.saved_after_calls).to(equal(True))

    with it("should log no rebuild of the whole graph"):
        expect([line for line in self.logged_after_calls.splitlines() if "opened the graph again" in line]).to(be_empty)

    with it("should read again only the files the calls name, leaving a code file changed on disk as the graph read it"):
        expect(self.held_after_calls).to(be_empty)

    with it("should answer a refresh that names the code file without rebuilding the whole graph"):
        expect(self.refreshed).to(equal('{"message": "Refreshed 1 files.", "rebuilt_because": ""}'))

    with it("should read that code file once a refresh names it"):
        expect(self.held_after_refreshing_code).to(equal(["clean_engineering:Package:shop -> clean_engineering:Operation:shop/cart.py:audit:_module"]))
