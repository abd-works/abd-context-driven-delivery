"""EditedProject: a throwaway project of the files a spec gives, whose class tools a chat calls as the cdd server answers
them, with what the graph holds compared with a fresh read of the files."""

from __future__ import annotations

import json
import shutil
from contextlib import AbstractContextManager
from pathlib import Path
from typing import Any

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.graph.drawn_again import DrawnAgain
from harness.graph.refused_writes_spec_support import files_held_open, writes_refused
from harness.graph.skipped_folders import scanned_files
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.data_class import data_of
from harness.markdown.format import Format
from harness.mcp.mcp_server import McpHost, ProjectToolsets
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject

_MODEL_TOOLS = "cdd_guidance.practices.clean_engineering.model.base_class_model"
_TOOLSETS = (f"{_MODEL_TOOLS}:OoadClass", f"{_MODEL_TOOLS}:Module", "cdd_guidance.practices.clean_engineering.model.package:Package", "space.session.sessions:Sessions", "harness.graph.graph:Graph")
_CLEAN_ENGINEERING = "clean_engineering"
# What a node of the graph says that a file writes.
_WRITTEN = ("held_fields", "stereotypes", "bases", "card_purpose", "card_line", "card_notes", "return_type", "value_type", "type_hint", "body_fingerprint")


class EditedProject:
    """The project: files, each by its path from the root, its Clean Engineering model written in formats. Its graph has
    read every file, or, when is_read is false, only the names each declares, as the graph of a session the cdd server
    just opened has: the first call reads what it needs."""

    # The practice whose model it is, the fidelities that model is written at, and the toolsets a chat edits it with.
    practice = _CLEAN_ENGINEERING
    fidelities = ("modules", "model")
    # The formats its first fidelity is written in, of those the project is.
    first_formats: tuple[str, ...] = ("markdown",)
    toolsets = _TOOLSETS

    def __init__(self, files: dict[str, str], formats: tuple[str, ...] = ("markdown", "python"), is_read: bool = True) -> None:
        self._formats = formats
        # The chat whose agent calls the tools; none named.
        self.chat = ""
        self.root = ThrowawayProject().root
        session = self.root / ".sessions" / "main"
        session.mkdir(parents=True)
        (self.root / ".git").mkdir()
        first, *others = self.fidelities
        fidelities = {first: {"formats": [each for each in formats if each in self.first_formats]}, **{each: {"formats": list(formats)} for each in others}}
        (session / "session.json").write_text(json.dumps({"name": "main", "workpath": str(self.root), "practices": {self.practice: {"enabled": True, "fidelities": fidelities}}}), encoding="utf-8")
        for file, text in files.items():
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8", newline="\n")
        self._files = list(files)
        self._served()
        if is_read:
            self._session_graph.current_of(self.practice, [self.root / file for file in files])

    def _served(self) -> None:
        self._server = ProjectToolsets(project=self.root)
        self._server.start([ToolsetReference.parsed(each) for each in self.toolsets])

    def copied(self, root: Path | None = None) -> EditedProject:
        """This project as its files and its change log are on disk now, in a folder of its own, root when it is given,
        which no graph has opened: what the next server finds when the one that holds this project is killed now."""
        root = root or ThrowawayProject().root
        shutil.copytree(self.root, root, dirs_exist_ok=True)
        session = root / ".sessions" / "main" / "session.json"
        session.write_text(json.dumps({**json.loads(session.read_text(encoding="utf-8")), "workpath": str(root)}), encoding="utf-8")
        return EditedProject.opened_at(root, self._files, self._formats)

    @classmethod
    def opened_at(cls, root: Path, files: list[str], formats: tuple[str, ...] = ("markdown", "python")) -> EditedProject:
        """The project whose files and session are at root already, as a server that starts finds it."""
        project = object.__new__(cls)
        project.root, project._files, project._formats, project.chat = root, list(files), formats, ""
        project._served()
        return project

    @property
    def _session_graph(self) -> Any:
        return ToolCall({}, self.root).session.session_graph

    @property
    def graph(self) -> Any:
        return self._session_graph.graph

    def call(self, tool: str, **arguments: Any) -> dict:
        """What a chat's agent is sent for tool, once the edit is written in every format."""
        host = McpHost(self._server)
        try:
            return json.loads(json.dumps(host.answer_for_chat(ToolCall(arguments, self.root, ToolRequest(ChatPointer.from_request(self.chat), tool, mcp_host=host)), None), default=data_of))
        finally:
            WRITES_AFTER_ANSWER.of(self.graph.changes).write_waiting()

    def draw(self, drawing: str, *files: str) -> None:
        """Draw the Clean Engineering model of files as drawing, as a render does."""
        path, format = self.root / drawing, Format.from_extension(Path(drawing).suffix)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")
        DrawnAgain(self.graph.render_stamps, path, format).drawn_from_graph(self.graph.practices.named(self.practice).formats, self.graph, [self.root / file for file in files])
        self._files.append(drawing)
        self._session_graph.read_again([path])

    def refusal(self, tool: str, **arguments: Any) -> str:
        """What the call is refused with: the failure's kind and what it says; empty for one that is answered."""
        try:
            self.call(tool, **arguments)
        except Exception as refused:  # noqa: BLE001 - the spec asks which failure it is
            return f"{type(refused).__name__}: {refused}"
        return ""

    def refusing(self, *files: str) -> AbstractContextManager[None]:
        """Have the system refuse each write of files, as on a full drive."""
        return writes_refused(*(self.root / file for file in files))

    def held_open(self, *files: str) -> AbstractContextManager[None]:
        """Have another program hold files open, so the system writes none of them."""
        return files_held_open(*(self.root / file for file in files))

    @property
    def texts(self) -> dict[str, str]:
        """The text of each file it was made of that is still there, and of each file of their kinds an edit added."""
        added = (path.relative_to(self.root).as_posix() for path in scanned_files(self.root, {Path(file).suffix for file in self._files}, entering_context=True) if ".sessions" not in path.parts)
        files = [file for file in dict.fromkeys([*self._files, *added]) if (self.root / file).is_file()]
        return {file: (self.root / file).read_text(encoding="utf-8") for file in files}

    @property
    def operations_logged(self) -> list[str]:
        """The operation of each change the log holds."""
        return [change.operation for change in self.graph.changes.after(0)]

    @property
    def differences(self) -> set[str]:
        """What the graph holds of the files and a graph that reads them afresh does not, and the other way about."""
        fresh = type(self)(self.texts, self._formats)
        try:
            return _held(self.graph, self.practice) ^ _held(fresh.graph, self.practice)
        finally:
            shutil.rmtree(fresh.root, ignore_errors=True)


def projects_closed() -> None:
    OPEN_PROJECTS.close_all()


def _held(graph: Any, practice: str) -> set[str]:
    """Each node graph holds of the files' classes, with its lines and what it says, and each link between two."""
    in_graph = next(each for each in graph.practices.opened.values() if each.key == practice).reading.in_graph
    nodes = [node for node in in_graph.nodes() if node.source is not None and node.type not in ("File", "Folder")]
    said = {repr((node.path, node.type, node.source.file, node.source.start_line, node.source.end_line, sorted((format, place.file, place.line) for format, place in node.places.items()), [(fact, node.get_fact(fact)) for fact in _WRITTEN if node.has_fact(fact) and node.get_fact(fact)])) for node in nodes}
    return said | {repr((edge.kind, edge.parent.path, edge.child.path)) for node in nodes for edge in in_graph.edge_index.leaving(node)}
