"""A class of a module's model markdown that its tools name by that markdown, its card, when code declares it too: the
knowledge graph holds one class, at the path its code gives it, written on the card as well, so a tool names it by the
card at that path; a tool that names it at a path the graph holds no class of the card at is refused naming the paths
of the classes the card's file holds, so the caller can name it again (card 602c21c704a5: ooad-class.new_member on
tools/.context/tools-model.md at 'Queue' and at 'tools/Queue' answered only that no class was there). A member added on
the card that the code already declares is written on the card alone, the code left as it was, and the drawing beside
the card draws it on the page that holds the class (card 6abdd11a0680: ooad-class.new_member appended a second
Queue.accept_reviews to code that declared it, and drew a new page in front of the drawing's own)."""

import re

import json
import time

from expects import contain, equal, expect, raise_error
from mamba import before, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall
from harness.graph.drawn_again import DrawnAgain
from harness.markdown.format import Format
from harness.graph.persistent_node import PersistentNodeNotFound
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject

_MODEL = "tools/.context/tools-model.md"
_FILES = {
    "tools/.context/module-context.md": "# tools\n",
    _MODEL: "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n------\n----\n+ show(): Queue\n",
    "tools/prompt_queue/prompt_queue.py": 'class Queue:\n    def show(self) -> "Queue":\n        return self\n\n    def accept_reviews(self) -> dict:\n        """Approve every review waiting on the queue."""\n        return {}\n',
}
_CODE = "tools/prompt_queue/prompt_queue.py"
_DRAWING = "tools/.context/tools-model.drawio"
# The path the graph holds the class at: the package of the code that declares it, under the module.
_QUEUE = "tools/prompt-queue/queue"
_TOOLSETS = ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "space.session.sessions:Sessions", "harness.graph.graph:Graph")


class _ToolsProject:
    """A throwaway project holding the tools module, its model markdown and the code of its Queue, its session's
    Clean Engineering model written in markdown, whose class tools run on a ProjectToolsets."""

    def __init__(self, formats: tuple[str, ...] = ("markdown",)) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "main"
        session.mkdir(parents=True)
        practices = {"clean_engineering": {"enabled": True, "fidelities": {"model": {"formats": list(formats)}}}}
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

    def drawn(self) -> None:
        """Draw the card's model beside it on one page named for the module, tools, as the project's own drawing is,
        and have the graph read the drawing."""
        session = ToolCall({}, self.root).session
        session.session_graph.current_of("clean_engineering", [self.root / _MODEL])
        graph = session.session_graph.graph
        drawing = self.root / _DRAWING
        drawing.write_text("", encoding="utf-8")
        practice = next(each for each in graph.practices.opened.values() if each.key == "clean_engineering")
        DrawnAgain(graph.file_texts, drawing, Format("drawio")).drawn_from_graph(practice.formats, graph, [self.root / _MODEL])
        text = drawing.read_text(encoding="utf-8")
        drawing.write_text(re.sub(r'<diagram name="[^"]*" id="[^"]*"', '<diagram name="tools" id="page-tools"', text), encoding="utf-8")
        session.session_graph.read_again([drawing])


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


with description("a member the code of a class already declares, added on the class's card with its code and drawing active"):
    with before.all:
        self.project = _ToolsProject(("markdown", "python", "drawio"))
        self.project.drawn()
        self.project.call("ooad-class.new_member", file=_MODEL, read_path=_QUEUE, declaration="accept_reviews(): dict")

    with it("should write the member on the class's card"):
        expect(self.project.text(_MODEL)).to(contain("+ accept_reviews(): dict"))

    with it("should leave the code declaring the member once"):
        expect(self.project.text(_CODE).count("def accept_reviews(")).to(equal(1))

    with it("should keep the code's declaration of the member as it was written"):
        expect(self.project.text(_CODE)).to(contain('"""Approve every review waiting on the queue."""'))

    with it("should draw on the drawing's own page alone"):
        expect(re.findall(r'<diagram name="([^"]*)"', self.project.text(_DRAWING))).to(equal(["tools"]))

    with it("should draw the member on that page"):
        expect(self.project.text(_DRAWING)).to(contain("accept_reviews"))

    with description("then a member the code does not declare"):
        with before.all:
            started = time.perf_counter()
            self.project.call("ooad-class.new_member", file=_MODEL, read_path=_QUEUE, declaration="close(): None")
            self.seconds = time.perf_counter() - started

        with it("should declare the member in the code"):
            expect(self.project.text(_CODE).count("def close(")).to(equal(1))

        with it("should write it in every format within a second, as one node edit does"):
            expect(self.seconds < 1.0).to(equal(True))
