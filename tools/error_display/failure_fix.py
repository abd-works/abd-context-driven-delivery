"""*FailureFix*: how far the chat has come fixing a failure a page sent it, so the page that showed it can say so.

A page shows a failure and sends it to the chat; the chat's debug session reports each stage of its fix here: fixing,
with the root cause once it is found; then fixed, or reload when the page must be reloaded to get the fix, or reinstall
when CDD must be installed again. The page reads it every few seconds and colours its failure band by it: yellow while
the chat fixes, green once fixed, with the message to reload or reinstall when one is needed.

The stages are kept in one file in the stable lane's home folder (``~/.cdd/failure-fixes.json``), which both lanes'
servers read, because the chat that fixes a failure and the page that showed it may talk to different lanes, and a
repin of either lane, which the fix itself often makes, keeps it.
"""
from __future__ import annotations

import time
from pathlib import Path

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool
from harness.installation.data_class import data_field, language_adapter
from harness.installation.json_file import JsonFile, JsonFileUnreadable
from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_annotations import idempotent, mcp

FIXING = "fixing"
FIXED = "fixed"
RELOAD = "reload"
REINSTALL = "reinstall"
FIX_STATES = (FIXING, FIXED, RELOAD, REINSTALL)
# The fixes kept: older ones are let go, so the file never grows past what a person could read.
FIXES_KEPT = 100


class FixStateUnknownError(ValueError):
    """A fix reported in a stage no fix has, which names the stage and the stages there are."""

    def __init__(self, state: str) -> None:
        super().__init__(f"No stage of a fix is called {state}: the stages are {', '.join(FIX_STATES)}")
        self.state = state


class FailureFixesUnreadable(JsonFileUnreadable):
    def message(self, path: Path, cause: Exception) -> str:
        return f"{path} does not hold the fixes of failures as a JSON object ({cause}): repair or delete it"


class FailureFixes:
    """The stage each failure's fix has reached, by the failure's own words, in the stable lane's home folder."""

    def __init__(self, folder: Path | None = None, kept: int = FIXES_KEPT) -> None:
        self._kept = kept
        self._file = JsonFile((folder or self._stable_home()) / "failure-fixes.json", FailureFixesUnreadable)

    def of(self, failure: str) -> dict[str, str]:
        return self._file.read().get(failure.strip(), {})

    def report(self, failure: str, state: str, root_cause: str, note: str) -> dict[str, str]:
        if state not in FIX_STATES:
            raise FixStateUnknownError(state)
        named = failure.strip()
        with self._file.held():
            fixes = self._file.read()
            was = fixes.pop(named, {})
            fixes[named] = {"state": state, "root_cause": root_cause or was.get("root_cause", ""), "note": note, "reported_at": str(time.time())}
            self._file.write(dict(list(fixes.items())[-self._kept:]))
        return fixes[named]

    @staticmethod
    def _stable_home() -> Path:
        home = CddHome()
        return home.folder.parent if home.is_dev_lane else home.folder


@language_adapter(language="typescript")
@agent_toolset
class FailureFix:
    """The fix of one failure as the page that showed it draws it: its stage, the root cause the chat found, and what
    the person must do to get the fix, such as reload the page."""

    def __init__(self, failure: str = "", fix: dict[str, str] | None = None) -> None:
        self._failure = failure
        self._fix = fix or {}

    @classmethod
    @mcp
    @agent_tool
    def report(cls, failure: str, state: str, root_cause: str = "", note: str = "") -> FailureFix:
        """Report how far the fix of a failure has come, so the page that showed it says so. failure is the failure's
        own words, as the debug session's details give them between "Failure: " and " Context:". state is fixing once
        the fix starts, with root_cause once it is found; then fixed once the fix is served, reload when the page must
        be reloaded to get it, or reinstall when CDD must be installed again. note says anything else the person must
        know, such as the command to install with. A root cause reported once is kept by every later stage."""
        return cls(failure, FailureFixes().report(failure, state, root_cause, note))

    @classmethod
    @idempotent
    @mcp
    @agent_tool
    def of(cls, failure: str) -> FailureFix:
        """How far the fix of a failure has come, by the failure's own words; no stage while no chat has reported one."""
        return cls(failure, FailureFixes().of(failure))

    @property
    @data_field
    def failure(self) -> str:
        return self._failure

    @property
    @data_field
    def state(self) -> str:
        """fixing, fixed, reload or reinstall; empty while no chat has reported the fix."""
        return self._fix.get("state", "")

    @property
    @data_field
    def root_cause(self) -> str:
        return self._fix.get("root_cause", "")

    @property
    @data_field
    def note(self) -> str:
        return self._fix.get("note", "")
