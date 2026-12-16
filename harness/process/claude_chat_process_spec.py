"""Specs for finding the Claude Code chat process that started the cdd header helper."""
import os
import sys
from pathlib import Path
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_none, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.process.claude_chat_process import ClaudeChatProcess, ClaudeSessionFileUnreadable, is_desktop_spare
from space.session.spec_support.spec_folders import SPEC_FOLDERS

SHELL = 41
CHAT = 42
DESKTOP_APP = 43


class StandInProcessTree:
    """The operating system's process tree, standing in for it: this process runs under a shell, under the chat's
    Claude Code process, under the desktop app."""

    def __init__(self, claude_processes: set[int]) -> None:
        self._parents = {os.getpid(): SHELL, SHELL: CHAT, CHAT: DESKTOP_APP}
        self._claude_processes = claude_processes

    def parent_of(self, pid: int) -> int | None:
        return self._parents.get(pid)

    def runs_claude(self, pid: int) -> bool:
        return pid in self._claude_processes


with description("the Claude Code chat a header helper runs for"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.config = Path(SPEC_FOLDERS.made())
        self.prior_config = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)
        (self.config / "sessions").mkdir()

    with after.each:
        if self.prior_config is None:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
        else:
            os.environ["CLAUDE_CONFIG_DIR"] = self.prior_config
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that Claude Code has recorded in its sessions folder"):
        with before.each:
            (self.config / "sessions" / f"{CHAT}.json").write_text('{"cwd": "C:/dev/shop"}', encoding="utf-8")

        with it("should be the process that record names"):
            expect(ClaudeChatProcess.from_ancestors(StandInProcessTree(set())).pid).to(equal(CHAT))

    with context("that Claude Code has not recorded yet, as while the desktop app keeps it in a spare folder"):
        with it("should be the nearest process running Claude Code's own executable"):
            found = ClaudeChatProcess.from_ancestors(StandInProcessTree({CHAT, DESKTOP_APP}))
            expect(found.pid).to(equal(CHAT))

    with context("with no Claude Code process above the helper"):
        with it("should be none"):
            expect(ClaudeChatProcess.from_ancestors(StandInProcessTree(set()))).to(be_none)


with description("the session file Claude Code keeps for a chat process"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.config = Path(SPEC_FOLDERS.made())
        self.prior_config = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)
        (self.config / "sessions").mkdir()

    with after.each:
        if self.prior_config is None:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
        else:
            os.environ["CLAUDE_CONFIG_DIR"] = self.prior_config
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that holds text that is not JSON"):
        with before.each:
            (self.config / "sessions" / f"{CHAT}.json").write_text('{"sessionId": "abc', encoding="utf-8")

        with it("should refuse to say which session the process runs, naming the file"):
            expect(lambda: ClaudeChatProcess(CHAT).session_id).to(
                raise_error(ClaudeSessionFileUnreadable, contain(f"{CHAT}.json"))
            )

    with context("that is not there"):
        with it("should say the process runs no session"):
            expect(ClaudeChatProcess(CHAT).session_id).to(equal(""))


# Card 94ec19ac1b39: the cdd server asks whether a folder is a desktop spare folder several times for every call, on the
# loop every chat's answer waits for, and following a path's links the plain way hands the interpreter on at each step:
# beside six refreshes a ping waited 2.3 to 3.8 s, the loop mostly following paths.
with description("a folder asked whether it is a desktop spare folder"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.config = Path(SPEC_FOLDERS.made())
        self.prior_config = os.environ.get("CLAUDE_CONFIG_DIR")
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.config)
        (self.config / "spares" / "chat-1").mkdir(parents=True)
        self.project = Path(SPEC_FOLDERS.made())

    with after.each:
        if self.prior_config is None:
            os.environ.pop("CLAUDE_CONFIG_DIR", None)
        else:
            os.environ["CLAUDE_CONFIG_DIR"] = self.prior_config
        self.made.remove()

    with it("should be one when it is under the desktop app's spares"):
        expect(is_desktop_spare(self.config / "spares" / "chat-1")).to(equal(True))

    with it("should be none when it is a project"):
        expect(is_desktop_spare(self.project)).to(equal(False))

    if sys.platform == "win32":
        with it("should be answered without following its links the plain way, which hands the interpreter on at each step"):
            with patch.object(Path, "resolve", side_effect=AssertionError("followed the links the plain way")):
                answers = [is_desktop_spare(self.project), is_desktop_spare(self.config / "spares" / "chat-1")]
            expect(answers).to(equal([False, True]))
