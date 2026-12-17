"""Small transcripts written as Claude Code writes them, in a projects folder of the spec's own, for the specs and
story tests of run records: a robot's run handed a card, and a lead's turn, each a few entries long."""
from __future__ import annotations

import json
from pathlib import Path

from harness.evals.traces.transcript import Transcripts

PROJECT = "C--dev-abd-cdd-graph-fixes"
CWD = r"C:\dev\abd-cdd-graph-fixes"


class TranscriptExamples:
    """A projects folder holding the transcripts of one chat and its robots, written entry by entry."""

    def __init__(self, folder: Path, chat: str) -> None:
        self.projects = folder / "projects"
        self.chat = chat
        self._clock = 0

    @property
    def transcripts(self) -> Transcripts:
        return Transcripts(self.projects)

    def robot(self, agent: str) -> _Writer:
        """The transcript of the chat's sub-agent agent."""
        return _Writer(self, self.projects / PROJECT / self.chat / "subagents" / f"agent-{agent}.jsonl")

    def lead(self) -> _Writer:
        """The chat's own transcript."""
        return _Writer(self, self.projects / PROJECT / f"{self.chat}.jsonl")

    def stamp(self) -> str:
        """The next moment of the transcripts, a second after the last."""
        self._clock += 1
        return f"2026-12-17T10:{self._clock // 60:02}:{self._clock % 60:02}.000Z"


class _Writer:
    def __init__(self, examples: TranscriptExamples, path: Path) -> None:
        self._examples = examples
        self._path = path
        path.parent.mkdir(parents=True, exist_ok=True)

    def said(self, text: str, origin: str = "human", names_tool_answer: bool = False) -> _Writer:
        """A message to the agent: the person's, the lead's to its robot, or Claude Code's own; names_tool_answer gives its
        entry a tool answer field holding none, as no tool's answer, so only a reader of the entry itself tells it is no
        tool's answer."""
        return self._entry("user", {"role": "user", "content": text}, origin=origin, result=None if names_tool_answer else False)

    def called(self, tool: str, given: dict) -> _Writer:
        """The agent calling tool with given, and the call's answer."""
        self._entry("assistant", {"role": "assistant", "content": [{"type": "tool_use", "id": "t", "name": tool, "input": given}], "usage": {"output_tokens": 50, "input_tokens": 1000}})
        return self._entry("user", {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "t", "content": "ok"}]}, result=True)

    def answered(self, text: str) -> _Writer:
        """The agent's last words, ending its turn."""
        return self._entry("assistant", {"role": "assistant", "content": [{"type": "text", "text": text}], "stop_reason": "end_turn", "usage": {"output_tokens": 20, "input_tokens": 1200}})

    def interrupted(self) -> _Writer:
        return self._entry("user", {"role": "user", "content": [{"type": "text", "text": "[Request interrupted by user]"}]}, origin=None)

    def _entry(self, kind: str, message: dict, origin: str | None = "", result: bool | None = False) -> _Writer:
        """Write one entry; result True gives it a tool's answer, None a tool answer field holding none."""
        entry = {"parentUuid": None, "type": kind, "message": message, "timestamp": self._examples.stamp(), "cwd": CWD}
        if origin:
            entry["origin"] = {"kind": origin}
        if result is None:
            entry["toolUseResult"] = None
        elif result:
            entry["toolUseResult"] = {}
        with self._path.open("a", encoding="utf-8") as kept:
            kept.write(json.dumps(entry, separators=(",", ":")) + "\n")
        return self
