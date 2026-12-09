"""A batch of node edits made in one call: each edit answered by the tool its name publishes, in order, through the
server that answers the call, stopping at the first that fails. The server is faked at the MCP host the call names."""

import shutil
import tempfile
import threading
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.file_texts import FileTexts
from harness.graph.node_batch import NodeBatch


class _EditedGraph:
    """The graph a batch edits: its change log and the text of its files, which each faked edit writes in."""

    def __init__(self, root: Path) -> None:
        self.changes = _Positions()
        self.file_texts = FileTexts()
        self.root = root


class _Positions:
    """A change log that counts the changes kept."""

    def __init__(self) -> None:
        self.last_position = 0
        self.taking_turns = threading.RLock()


class _Toolsets:
    """The checkout's toolsets as the MCP host answers each tool: an edit renames a line of its file and keeps one
    change; a tool named "missing" fails."""

    def __init__(self, graph: _EditedGraph) -> None:
        self._graph = graph
        self.answered: list[str] = []

    def answer(self, tool: str, call: ToolCall) -> object:
        self.answered.append(tool)
        if tool == "missing":
            raise LookupError("no node at that path")
        path = self._graph.root / call.arguments["file"]
        self._graph.file_texts.write(path, [*self._graph.file_texts.of(path), call.arguments["name"] + "\n"])
        self._graph.changes.last_position += 1
        return {"named": call.arguments["name"]}


class _Host:
    def __init__(self, toolsets: _Toolsets) -> None:
        self.checkout_toolsets = toolsets


def _edit(name: str, file: str = "map.md", tool: str = "story.rename") -> dict:
    return {"tool": tool, "arguments": {"file": file, "name": name}}


with description("a batch of node edits made in one call"):
    with before.each:
        self.root = Path(tempfile.mkdtemp()).resolve()
        self.graph = _EditedGraph(self.root)
        self.toolsets = _Toolsets(self.graph)
        self.call = ToolCall({}, self.root, ToolRequest(tool="graph.batch", mcp_host=_Host(self.toolsets)))

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("that every edit makes"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Two"), _edit("Three", "map.drawio")])

        with it("should answer each edit by its tool, in order"):
            expect(self.toolsets.answered).to(equal(["story.rename", "story.rename", "story.rename"]))

        with it("should answer the position each edit kept its change at"):
            expect([edit.position for edit in self.answer.edits]).to(equal([1, 2, 3]))

        with it("should answer the first and last positions the batch kept"):
            expect((self.answer.first_position, self.answer.last_position)).to(equal((1, 3)))

        with it("should answer what the last edit answered"):
            expect(self.answer.answer).to(equal({"named": "Three"}))

        with it("should name each file written once, from the project's root"):
            expect(self.answer.files_written).to(equal(["map.md", "map.drawio"]))

        with it("should name the format of each file written"):
            expect(self.answer.formats_written).to(equal(["markdown", "drawio"]))

        with it("should write each file as its edits left it"):
            expect((self.root / "map.md").read_text(encoding="utf-8")).to(equal("One\nTwo\n"))

    with context("that an edit fails part way"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([_edit("One"), _edit("Lost", tool="missing"), _edit("Two")])

        with it("should make no edit after it"):
            expect(self.toolsets.answered).to(equal(["story.rename", "missing"]))

        with it("should name its failure"):
            expect(self.answer.edits[-1].failure).to(equal("LookupError: no node at that path"))

        with it("should say the batch failed"):
            expect(self.answer.failed).to(equal(True))

        with it("should keep the edits before it in their files"):
            expect((self.root / "map.md").read_text(encoding="utf-8")).to(equal("One\n"))

    with context("that no server answers"):
        with before.each:
            self.answer = NodeBatch(self.graph, ToolCall({}, self.root)).answered([_edit("One")])

        with it("should name the missing server as the failure"):
            expect(self.answer.edits[0].failure.split(":")[0]).to(equal("NoServerToAnswer"))

    with context("that holds no edit"):
        with before.each:
            self.answer = NodeBatch(self.graph, self.call).answered([])

        with it("should keep no position"):
            expect((self.answer.first_position, self.answer.last_position, self.answer.answer)).to(equal((0, 0, None)))
