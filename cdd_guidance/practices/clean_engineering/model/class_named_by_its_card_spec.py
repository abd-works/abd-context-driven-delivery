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

from expects import contain, equal, expect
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
    _MODEL: "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n------\n----\n+ show(): Queue\n\n## GivenAnswer\n\nAn answer waiting to be sent.\n",
    "tools/prompt_queue/prompt_queue.py": 'class Queue:\n    def show(self) -> "Queue":\n        return self\n\n    def accept_reviews(self) -> dict:\n        """Approve every review waiting on the queue."""\n        return {}\n',
}
_CODE = "tools/prompt_queue/prompt_queue.py"
_DRAWING = "tools/.context/tools-model.drawio"
# The path the graph holds the class at: the package of the code that declares it, under the module.
_QUEUE = "tools/prompt-queue/queue"
# The path of a class only the card declares: the module the model markdown describes.
_GIVEN_ANSWER = "tools/given-answer"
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
        with before.all:
            # The first call reads the project's graph, which takes longer than one example may.
            try:
                self.project.call("ooad-class.new_member", file=_MODEL, read_path="Queue", declaration="accept_reviews(): dict")
                self.refused = None
            except PersistentNodeNotFound as refused:
                self.refused = refused

        with it("should refuse, naming the path of each class the card's file holds"):
            expect(str(self.refused)).to(contain(_QUEUE))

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


with description("a class added just after a class card of a module's model markdown"):
    # Card 68ad8c8d44f3: ooad-class.new_class_after after GivenAnswer in tools/.context/tools-model.md was refused with
    # OwnLinesNotWritten, since every class of a module's model markdown is held under the module it describes.
    with description("that only the card declares"):
        with before.all:
            self.project = _ToolsProject()
            started = time.perf_counter()
            self.project.call("ooad-class.new_class_after", file=_MODEL, read_path=_GIVEN_ANSWER, name="NewItem", description="An item a call creates whole.")
            self.seconds = time.perf_counter() - started

        with it("should write the new class's card, its description under it, after that card"):
            expect(self.project.text(_MODEL)).to(contain("## GivenAnswer\n\nAn answer waiting to be sent.\n\n## NewItem\n\nAn item a call creates whole.\n"))

        with it("should hold the new class in the module the markdown describes, where its tools find it"):
            self.project.call("ooad-class.edit_description", file=_MODEL, read_path="tools/new-item", description="An item made whole.")
            expect(self.project.text(_MODEL)).to(contain("## NewItem\n\nAn item made whole.\n"))

        with it("should write it within a second, as one node edit does"):
            expect(self.seconds < 1.0).to(equal(True))

    with description("that the code declares too, named at the path its code gives it"):
        with before.all:
            self.project = _ToolsProject()
            self.project.call("ooad-class.new_class_after", file=_MODEL, read_path=_QUEUE, name="Bot", description="A robot the chat hands cards to.")

        with it("should write the new class's card between that card and the next"):
            expect(self.project.text(_MODEL)).to(contain("+ show(): Queue\n\n## Bot\n\nA robot the chat hands cards to.\n\n## GivenAnswer\n"))

        with it("should hold the new class in the module the markdown describes, not the code's package"):
            self.project.call("ooad-class.edit_description", file=_MODEL, read_path="tools/bot", description="A robot.")
            expect(self.project.text(_MODEL)).to(contain("## Bot\n\nA robot.\n"))
