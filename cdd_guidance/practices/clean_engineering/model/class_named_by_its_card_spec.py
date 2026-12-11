"""A class of a module's model markdown that its tools name by that markdown, its card, when code declares it too: the
knowledge graph holds one class, at the path its code gives it, written on the card as well, so a tool names it by the
card at that path; a tool that names it at a path the graph holds no class of the card at is refused naming the paths
of the classes the card's file holds, so the caller can name it again (card 602c21c704a5: ooad-class.new_member on
tools/.context/tools-model.md at 'Queue' and at 'tools/Queue' answered only that no class was there)."""

import json

from expects import contain, expect, raise_error
from mamba import before, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.graph.persistent_node import PersistentNodeNotFound
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject

_MODEL = "tools/.context/tools-model.md"
_FILES = {
    "tools/.context/module-context.md": "# tools\n",
    _MODEL: "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n------\n----\n+ show(): Queue\n",
    "tools/prompt_queue/prompt_queue.py": 'class Queue:\n    def show(self) -> "Queue":\n        return self\n',
}
# The path the graph holds the class at: the package of the code that declares it, under the module.
_QUEUE = "tools/prompt-queue/queue"
_TOOLSETS = ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "space.session.sessions:Sessions", "harness.graph.graph:Graph")


class _ToolsProject:
    """A throwaway project holding the tools module, its model markdown and the code of its Queue, its session's
    Clean Engineering model written in markdown, whose class tools run on a ProjectToolsets."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "main"
        session.mkdir(parents=True)
        practices = {"clean_engineering": {"enabled": True, "fidelities": {"model": {"formats": ["markdown"]}}}}
        (session / "session.json").write_text(json.dumps({"name": "main", "workpath": str(self.root), "practices": practices}), encoding="utf-8")
        for relative, text in _FILES.items():
            (self.root / relative).parent.mkdir(parents=True, exist_ok=True)
            (self.root / relative).write_text(text, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in _TOOLSETS])

    def call(self, tool: str, **arguments):
        return json.loads(json.dumps(self.server.invoke(tool, arguments), default=data_of))

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")


with description("a class of a module's model markdown that code declares too, named by its card"):
    with before.all:
        self.project = _ToolsProject()

    with description("at a path the graph holds no class of the card at"):
        with it("should refuse, naming the path of each class the card's file holds"):
            expect(lambda: self.project.call("ooad-class.new_member", file=_MODEL, read_path="Queue", declaration="accept_reviews(): dict")).to(
                raise_error(PersistentNodeNotFound, contain(_QUEUE)))

    with description("at the path its code gives it"):
        with before.all:
            self.project.call("ooad-class.new_member", file=_MODEL, read_path=_QUEUE, declaration="accept_reviews(): dict")

        with it("should write the member on the class's card"):
            expect(self.project.text(_MODEL)).to(contain("+ accept_reviews(): dict"))
