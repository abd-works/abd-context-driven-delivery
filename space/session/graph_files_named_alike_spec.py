"""The files a node is written in, named alike by every answer the page compares (card b4ff53a63098): the session's
source of a node (session.graph_source), the files graph.batch says it wrote, and the file a node's tools name it by.
The guidance page reads a chosen node again when an edit wrote a file it is written in, matching the batch's files with
the source's exactly, so a session working in the whole project and one working in a folder of it must name them the same
way, from the project, or the Content Viewer shows the node's old lines with nothing said."""

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import FILES, MAP_FILE, BoardsProject
from harness.agent_tools.tool_call import ToolCall

STORY = "Open Any Board"


def _story(project: BoardsProject) -> dict:
    """The story as the Knowledge Graph's tree holds it, each branch read as a person opens it."""
    pending = list(project.call_from_chat("graph.explorer_trees", filter={"practices": ["stories"]}))
    while pending:
        entry = pending.pop(0)
        if entry["node"]["name"] == STORY:
            return entry["node"]
        children = entry["children"]
        if entry.get("children_left_out") or not children:
            branch = project.call_from_chat("graph.explorer_branch", node_id=entry["node"]["node_id"], filter={"practices": ["stories"]})
            children = branch["children"] if branch else []
        pending.extend(child for child in children if "node" in child)
    raise AssertionError(f"{STORY} is not in the tree")


def _named(example, folder: str) -> None:
    """The story's source files, the files a rename of it wrote, and the file its tools name it by, in a project whose
    session works in folder (the whole project when empty)."""
    prefix = f"{folder}/" if folder else ""
    example.project = BoardsProject({f"{prefix}{file}": text for file, text in FILES.items()})
    if folder:
        example.project.server.invoke("sessions.switch", {"name": "boards", "workpath": str(example.project.root / folder)})
    story = _story(example.project)
    example.map = f"{prefix}{MAP_FILE}"
    example.named_by_tools = story["file_named_by_tools"]
    example.source = ToolCall({}, example.project.root).session.graph_source(story["node_id"]).files
    renamed = example.project.call_from_chat("graph.batch", edits=[{"tool": "story.rename", "arguments": {"file": story["file_named_by_tools"], "read_path": story["path"], "name": "Open Every Board"}}])
    example.written = renamed["files_written"]


with description("The files a node is written in, as the page compares them") as self:
    with context("in a session that works in the whole project"):
        with before.all:
            _named(self, "")

        with it("should name the story's own file first in its source, from the project"):
            expect(self.source[0]).to(equal(self.map))

        with it("should name the story map among the files a rename of the story wrote, as its source names it"):
            expect(self.map in self.written).to(equal(True))

        with it("should name every file the rename wrote from the project, as the story's source names its files"):
            expect([file for file in self.written if not (self.project.root / file).is_file()]).to(equal([]))

        with it("should name the file the story's tools name it by as its source names its own file"):
            expect(self.named_by_tools).to(equal(self.source[0]))

    with context("in a session that works in a folder of the project"):
        with before.all:
            _named(self, "work")

        with it("should name the story's own file first in its source, from the project"):
            expect(self.source[0]).to(equal(self.map))

        with it("should name the story map among the files a rename of the story wrote, as its source names it"):
            expect(self.map in self.written).to(equal(True))

        with it("should name every file the rename wrote from the project, as the story's source names its files"):
            expect([file for file in self.written if not (self.project.root / file).is_file()]).to(equal([]))

        with it("should name the file the story's tools name it by as its source names its own file"):
            expect(self.named_by_tools).to(equal(self.source[0]))
