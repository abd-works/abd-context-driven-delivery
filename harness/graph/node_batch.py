"""NodeBatch: many node edits made in one call, each file they write written once, at the end."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

from harness.installation.data_class import data_field, data_of
from harness.markdown.format import Format

if TYPE_CHECKING:
    from harness.agent_tools.tool_call import ToolCall
    from harness.graph.graph import Graph


class NoServerToAnswer(LookupError):
    """A batch was called outside the cdd server, which alone answers each edit's tool by its published name."""

    def __init__(self) -> None:
        super().__init__("graph.batch answers its edits through the cdd server, and this call names no server to answer them")


class EditAnswered:
    """What one edit of a batch did: the tool it called, and the change-log position its change was kept at, or the
    failure that stopped the batch at it. Its tool's answer is kept, and the batch answers only the last edit's, since
    a node tool answers its whole model, which fifty edits would send fifty times."""

    def __init__(self, tool: str, position: int, answer: Any = None, failure: str = "") -> None:
        self._tool = tool
        self._position = position
        self._failure = failure
        self.answered = answer
        """What the edit's tool answered, as data; none for an edit that failed."""

    @property
    @data_field
    def tool(self) -> str:
        return self._tool

    @property
    @data_field
    def position(self) -> int:
        """The position of the last change the change log held once the edit was made, or once it failed; 0 for a log
        that held none."""
        return self._position

    @property
    @data_field
    def failure(self) -> str:
        """The failure that stopped the batch at this edit, named by its kind and what it said; blank for one that
        succeeded."""
        return self._failure


class BatchAnswered:
    """What a batch did: each edit it made, in order, up to and with the one that failed, if one did; the formats of
    the files it wrote, each written once; and the change-log positions its edits kept their changes at."""

    def __init__(self, edits: list[EditAnswered], files: list[str], first_position: int, last_position: int) -> None:
        self._edits = edits
        self._files = files
        self._first_position = first_position
        self._last_position = last_position

    @property
    @data_field
    def edits(self) -> list[EditAnswered]:
        return list(self._edits)

    @property
    @data_field
    def answer(self) -> Any:
        """What the last edit made answered, as its tool answers it, such as the model as it stands after the batch;
        none when no edit was made."""
        made = [edit for edit in self._edits if not edit.failure]
        return made[-1].answered if made else None

    @property
    @data_field
    def failed(self) -> bool:
        """Whether an edit failed, which stopped the batch there, the edits before it kept."""
        return any(edit.failure for edit in self._edits)

    @property
    @data_field
    def files_written(self) -> list[str]:
        """Each file the batch wrote, once, from the project's root."""
        return list(self._files)

    @property
    @data_field
    def formats_written(self) -> list[str]:
        """The format of each file the batch wrote, each named once, in the order first written."""
        return list(dict.fromkeys(Format.from_extension(Path(file).suffix).name for file in self._files))

    @property
    @data_field
    def first_position(self) -> int:
        """The change-log position of the first change the batch kept; 0 when it kept none."""
        return self._first_position

    @property
    @data_field
    def last_position(self) -> int:
        """The change-log position of the last change the batch kept; 0 when it kept none."""
        return self._last_position


class NodeBatch:
    """The node edits of one call to graph, made in order, each through the tool any practice's node toolset publishes
    for it, called by its published name as a chat calls it, so each is kept in the change log and written in every
    active format as it would be alone. The edits take turns with every other edit of the graph as one, and each file
    they write is written once, when the last is made (``FileTexts.held``); a failed edit stops the batch there and
    keeps the edits made before it."""

    def __init__(self, graph: Graph, call: ToolCall) -> None:
        self._graph = graph
        self._call = call

    def answered(self, edits: list[dict[str, Any]]) -> BatchAnswered:
        """Make edits, each a tool's published name and its arguments, in order, and answer what each did."""
        log = self._graph.changes
        before = log.last_position
        answered: list[EditAnswered] = []
        with log.taking_turns, self._graph.file_texts.held() as written:
            for edit in edits:
                answered.append(self._made(str(edit.get("tool", "")), dict(edit.get("arguments") or {})))
                if answered[-1].failure:
                    break
        after = log.last_position
        root = self._call.project
        files = [str(path.relative_to(root)) if root is not None and path.is_relative_to(root) else str(path) for path in written]
        return BatchAnswered(answered, [file.replace("\\", "/") for file in files], before + 1 if after > before else 0, after if after > before else 0)

    def _made(self, tool: str, arguments: dict[str, Any]) -> EditAnswered:
        """The edit tool names made with arguments, answered as the tool answers it, or the failure it raised named."""
        # The call a tool answers imports nothing of the graph, but the graph's module is read before it at start.
        from harness.agent_tools.tool_call import ToolCall, ToolRequest

        host = self._call.request.mcp_host
        try:
            if host is None:
                raise NoServerToAnswer()
            request = ToolRequest(self._call.request.chat, tool, host, self._call.request.answers_a_chat)
            answer = host.checkout_toolsets.answer(tool, ToolCall(arguments, self._call.project, request))
        except Exception as failure:  # noqa: BLE001 - every failure of an edit stops the batch and is answered by name
            return EditAnswered(tool, self._graph.changes.last_position, failure=f"{type(failure).__name__}: {failure}")
        return EditAnswered(tool, self._graph.changes.last_position, answer if isinstance(answer, str) else data_of(answer))
