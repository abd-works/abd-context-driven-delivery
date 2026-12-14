"""A node the knowledge graph holds at no line of its file, as a saved graph keeps a node whose read placed it at none:
an edit of its own lines is refused, naming the node, and the file is left as it was, since no line of the file is its
own (card e48b9d7f40ab: a saved line of 0 was read back as 1, so a rename, description, move or removal of such a node
was written over the first line of its file)."""

import json
import shutil

from expects import contain, equal, expect
from mamba import after, before, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import ToolCall
from harness.graph.persistent_node import OwnLinesNotWritten
from harness.installation.data_class import data_of
from harness.mcp.mcp_server import ProjectToolsets
from space.session.spec_support.throwaway_project import ThrowawayProject

_MODEL = "tools/.context/tools-model.md"
_MODEL_TEXT = "# tools\n\n## Queue\n\nThe work a chat has queued.\n\n## GivenAnswer\n\nAn answer waiting to be sent.\n"
_GIVEN_ANSWER = "tools/given-answer"
_QUEUE = "tools/queue"
_TOOLSETS = ("cdd_guidance.practices.clean_engineering.model.base_class_model:OoadClass", "space.session.sessions:Sessions", "harness.graph.graph:Graph")


class _ModelProject:
    """A throwaway project whose tools module's model markdown holds two class cards, the Clean Engineering model of its
    session written in markdown, whose class tools run on a ProjectToolsets."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "main"
        session.mkdir(parents=True)
        practices = {"clean_engineering": {"enabled": True, "fidelities": {"model": {"formats": ["markdown"]}}}}
        (session / "session.json").write_text(json.dumps({"name": "main", "workpath": str(self.root), "practices": practices}), encoding="utf-8")
        (self.root / "tools" / ".context").mkdir(parents=True)
        (self.root / "tools" / ".context" / "module-context.md").write_text("# tools\n", encoding="utf-8")
        (self.root / _MODEL).write_text(_MODEL_TEXT, encoding="utf-8")
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in _TOOLSETS])

    def held_at_no_line(self, path: str) -> None:
        """Have the graph hold the class at path at no line of its file, as a graph read back from its saved file holds
        a node saved at line 0."""
        session = ToolCall({}, self.root).session
        session.session_graph.current_of("clean_engineering", [self.root / _MODEL])
        graph = session.session_graph.graph
        practice = next(each for each in graph.practices.opened.values() if each.key == "clean_engineering")
        node = next(each for each in practice.reading.in_graph.nodes("OoadClass") if each.path == path)
        node.source.start_line, node.source.end_line = 0, 0

    def refusal_of(self, tool: str, **arguments) -> OwnLinesNotWritten | None:
        """What the call of tool refused with; none when it was not refused."""
        try:
            json.dumps(self.server.invoke(tool, arguments), default=data_of)
        except OwnLinesNotWritten as refused:
            return refused
        return None

    def text(self) -> str:
        return (self.root / _MODEL).read_text(encoding="utf-8")

    def removed(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


with description("a class of a model markdown the graph holds at no line of its file"):
    with before.all:
        self.project = _ModelProject()
        self.project.held_at_no_line(_GIVEN_ANSWER)

    with after.all:
        self.project.removed()

    with description("that is renamed, its card rendered again"):
        with before.all:
            self.refused = self.project.refusal_of("ooad-class.rename", file=_MODEL, read_path=_GIVEN_ANSWER, name="Answer")

        with it("should refuse the rename, naming the class"):
            expect(str(self.refused)).to(contain("the rename of", "GivenAnswer"))

        with it("should name the line it is held at, no line"):
            expect(self.refused.line).to(equal(0))

        with it("should leave the file as it was"):
            expect(self.project.text()).to(equal(_MODEL_TEXT))

    with description("that a class is added after"):
        with before.all:
            self.refused = self.project.refusal_of("ooad-class.new_class_after", file=_MODEL, read_path=_GIVEN_ANSWER, name="Reply", description="A reply.")

        with it("should refuse the add, naming the line it is held at, no line"):
            expect(self.refused.line).to(equal(0))

        with it("should leave the file as it was"):
            expect(self.project.text()).to(equal(_MODEL_TEXT))

    with description("that is moved before another class"):
        with before.all:
            self.refused = self.project.refusal_of("ooad-class.move_before", file=_MODEL, read_path=_GIVEN_ANSWER, other={"file": _MODEL, "read_path": _QUEUE})

        with it("should refuse the move, naming the line it is held at, no line"):
            expect(self.refused.line).to(equal(0))

        with it("should leave the file as it was"):
            expect(self.project.text()).to(equal(_MODEL_TEXT))

    with description("that is removed"):
        with before.all:
            self.refused = self.project.refusal_of("ooad-class.remove", file=_MODEL, read_path=_GIVEN_ANSWER)

        with it("should refuse the removal, naming the line it is held at, no line"):
            expect(self.refused.line).to(equal(0))

        with it("should leave the file as it was"):
            expect(self.project.text()).to(equal(_MODEL_TEXT))

    # The description was refused before card e48b9d7f40ab too; these examples keep it so.
    with description("that is described"):
        with before.all:
            self.refused = self.project.refusal_of("ooad-class.edit_description", file=_MODEL, read_path=_GIVEN_ANSWER, description="A reply kept for the chat.")

        with it("should refuse the description, naming the class"):
            expect(str(self.refused)).to(contain("the edit_description of", "GivenAnswer"))

        with it("should leave the file as it was"):
            expect(self.project.text()).to(equal(_MODEL_TEXT))
