"""What a member added to a class answers: the class alone to a chat's call of the tool, and to a graph.batch each member
it made, where the explorer tree shows it, with its own facts, whatever the number of members the class holds. Three
new_member edits in one batch on harness/windows/windows.py answered 1.4 MB, the whole tree entry of a class another
file declares among what they made, and a new_member on graph-model.md answered about 464,000 characters: the cdd MCP
connection closed on an answer too large to parse, so the edits were made and the chat saw a failure (card
5fa4d5351c19)."""

import json

from expects import be_below, equal, expect
from mamba import after, before, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

# The most characters an answer of a few member edits takes: well under what an MCP connection parses.
_SMALL_ANSWER = 20_000
_MEMBERS = 60
_MODEL = "tools/.context/tools-model.md"
_CODE = "tools/prompt_queue/prompt_queue.py"
_QUEUE = "tools/prompt-queue/queue"
_TOOLSETS = ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "cdd_guidance.practices.clean_engineering.model.base_class_model:Module", "space.session.sessions:Sessions", "harness.graph.graph:Graph")
# A class of many members, carded and declared in code, extending a class of another file, which the graph holds by its
# name only until an edit of the class reads it to know what the class inherits.
_FILES = {
    "tools/.context/module-context.md": "# tools\n",
    _MODEL: "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n------\n----\n" + "".join(f"+ step_{n}(count: int): str\n" for n in range(_MEMBERS)),
    _CODE: "from tools.ship.barrel import Barrel\n\n\nclass Queue(Barrel):\n" + "".join(f'    def step_{n}(self, count: int) -> str:\n        """Step {n} of the queue."""\n        return str(count)\n\n' for n in range(_MEMBERS)),
    "tools/ship/barrel.py": "class Barrel:\n" + "".join(f"    def roll_{n}(self) -> None:\n        pass\n\n" for n in range(30)),
}


class _QueueProject:
    """A throwaway project holding the class Queue of many members, whose Clean Engineering model is written in markdown
    and Python, its class tools answered as the cdd server answers a chat or a view."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "main"
        session.mkdir(parents=True)
        practices = {"clean_engineering": {"enabled": True, "fidelities": {"modules": {"formats": ["markdown"]}, "model": {"formats": ["markdown", "python"]}}}}
        (session / "session.json").write_text(json.dumps({"name": "main", "workpath": str(self.root), "practices": practices}), encoding="utf-8")
        for relative, text in _FILES.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in _TOOLSETS])

    def sent(self, tool: str, from_a_view: bool = False, **arguments) -> str:
        """The answer the cdd server sends for a call of tool, as JSON text: to a chat's agent, or to a view."""
        host = McpHost(self.server)
        request = ToolRequest(tool=tool, mcp_host=host, from_a_view=from_a_view)
        return json.dumps(host.answer_for_chat(ToolCall(arguments, self.root, request), None), default=data_of)

    def added(self, names: list[str], from_a_view: bool = False) -> str:
        """The answer of one graph.batch adding a member to Queue called each of names."""
        edits = [{"tool": "ooad-class.new_member", "arguments": {"file": _MODEL, "read_path": _QUEUE, "declaration": f"{name}(barrel: Barrel): str"}} for name in names]
        return self.sent("graph.batch", from_a_view=from_a_view, edits=edits)

    def settled(self) -> None:
        """Make the writes still waiting after an edit's answer."""
        graph = ToolCall({}, self.root).session.session_graph.graph
        if graph is not None:
            WRITES_AFTER_ANSWER.of(graph.changes).write_waiting()


def _made(answer: str) -> list[dict]:
    return [made for edit in json.loads(answer)["edits"] for made in edit["made"]]


with description("a member added to a class of many members"):
    with before.all:
        self.folders = SPEC_FOLDERS.since()
        self.project = _QueueProject()
        self.from_chat = self.project.added(["load", "unload"])
        self.from_view = self.project.added(["weigh", "seal"], from_a_view=True)
        self.alone = self.project.sent("ooad-class.new_member", file=_MODEL, read_path=_QUEUE, declaration="ship(count: int): str")
        self.project.settled()

    with after.all:
        OPEN_PROJECTS.close_all()
        self.folders.remove()

    with it("should answer a chat's batch in a few thousand characters"):
        expect(len(self.from_chat)).to(be_below(_SMALL_ANSWER))

    with it("should answer as made only the members the batch added, not the class the edit read to know what it inherits"):
        expect([made["entry"]["node"]["name"] for made in _made(self.from_chat)]).to(equal(["load", "unload"]))

    with it("should answer a view's batch in a few thousand characters"):
        expect(len(self.from_view)).to(be_below(_SMALL_ANSWER))

    with it("should give a view each member it made under the class, with its parameter, to draw at once"):
        expect([(made["under"].rsplit(":", 1)[-1], made["entry"]["label"], [child["label"] for child in made["entry"]["children"]]) for made in _made(self.from_view)]).to(equal([("Queue", "weigh", ["barrel"]), ("Queue", "seal", ["barrel"])]))

    with it("should answer a chat's call of the tool alone in a few thousand characters"):
        expect(len(self.alone)).to(be_below(_SMALL_ANSWER))
