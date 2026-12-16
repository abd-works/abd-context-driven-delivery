"""A toolset whose calls end in each way a chat can meet: an answer, a failure, and a call that may take minutes."""
from __future__ import annotations

import ctypes
import os
import sys
import time
from pathlib import Path

from harness.agent_tools.agent_tools import agent_tool, agent_toolset
from harness.apps.app import AppNotRegistered
from harness.agent_tools.tool_call import ToolCall
from harness.agent_tools.worker_process import WorkerProcess
from harness.graph.change_log import ChangeLogUnreadable
from harness.mcp.mcp_annotations import idempotent, long_call, mcp
from harness.process.process_ending import PROCESS_ENDING


MONTH_END_SECONDS = 2
# The module the year audit runs in a worker process.
_YEAR_AUDIT = "harness.mcp._examples.call_outcomes.year_audit"


class LedgerIsLocked(Exception):
    """The ledger the spec's tool writes to is locked."""


class Ledger(dict):
    """The whole ledger, as an edit tool answers its whole model: a view reads it back, and a chat is sent only the
    entry the call corrected (``for_chat``)."""

    def for_chat(self, call: ToolCall) -> dict:
        """The entry call corrected, which a chat is sent in place of the whole ledger."""
        return self["entries"][-1]


@agent_toolset
class CallOutcomes:
    """Tools a host spec calls to see how the cdd server answers each outcome."""

    @mcp
    @agent_tool
    def balance(self) -> str:
        """Answer the ledger's balance."""
        return "42"

    @mcp
    @agent_tool
    def ledger_folder(self, call: ToolCall) -> str:
        """Answer the folder of the project the call works on, where the ledger is kept."""
        return str(call.project)

    @mcp
    @agent_tool
    def clerk(self, call: ToolCall) -> str:
        """Answer the id of the chat the call came from, the clerk posting to the ledger."""
        return call.chat_id

    @idempotent
    @mcp
    @long_call
    @agent_tool
    def read_ledger_slowly(self, seconds: float) -> str:
        """Read the ledger, which takes seconds, and answer the process of the server that read it."""
        time.sleep(seconds)
        return str(os.getpid())

    @mcp
    @long_call
    @agent_tool
    def hold_interpreter(self, seconds: float) -> str:
        """Hold the server's interpreter for seconds, as a long graph build in C code can, so no other thread of the
        server runs meanwhile: its event loop and its heartbeat both wait. Answers the server's process."""
        system = ctypes.PyDLL("kernel32") if sys.platform == "win32" else ctypes.PyDLL(None)
        if sys.platform == "win32":
            system.Sleep(int(seconds * 1000))
        else:
            system.sleep(int(seconds))
        return str(os.getpid())

    @mcp
    @agent_tool
    def correct_entry(self) -> Ledger:
        """Correct the last entry of the ledger and answer the whole ledger."""
        return Ledger(entries=[{"entry": number, "amount": 10} for number in range(1, 8)])

    @mcp
    @agent_tool
    def post_entry(self) -> str:
        """Fail, because the ledger is locked."""
        raise LedgerIsLocked("the ledger is locked for month end")

    @mcp
    @agent_tool
    def open_ledger_app(self) -> str:
        """Fail, because no module of the code the server runs registers the Ledger app."""
        raise AppNotRegistered("Ledger")

    @mcp
    @agent_tool
    def read_ledger_log(self, call: ToolCall) -> str:
        """Fail, because the ledger's change log is damaged on disk at its third line."""
        raise ChangeLogUnreadable(call.project / "change-log.jsonl", 3, 2, "Expecting value")

    @mcp
    @agent_tool
    def close_month(self) -> str:
        """Wait for month end, which takes longer than a diagnostics probe waits for any tool."""
        time.sleep(MONTH_END_SECONDS)
        return "closed"

    @mcp
    @long_call
    @agent_tool
    def reconcile(self) -> str:
        """Reconcile every account, which may take minutes."""
        return "reconciled"

    @mcp
    @long_call
    @agent_tool
    def audit_year(self, pid_file: str) -> str:
        """Audit the year in a worker process, which writes its process id to pid_file and runs for minutes."""
        with open(os.devnull, "w", encoding="utf-8") as errors:
            return f"audited with exit code {WorkerProcess(_YEAR_AUDIT).run([pid_file], errors)}"

    @mcp
    @agent_tool
    def close_books_when_stopped(self, books_file: str) -> str:
        """Have the server write the books to books_file when it is told it is about to be stopped, as each graph it
        holds is saved then."""
        PROCESS_ENDING.when_stopping(lambda: Path(books_file).write_text("closed", encoding="utf-8"))
        return "the books close when the server is stopped"
