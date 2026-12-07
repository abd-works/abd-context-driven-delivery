"""Live chats and their mailboxes, on the real clock and real files: a chat closed in the Claude app whose process still
runs, and a message refused by a chat whose turn had started. Heavy: real check-ins on disk, timed by the real clock."""
import json
import os
import sys
import tempfile
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_empty, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.chat.chat import CHAT_GONE_SECONDS, REDELIVER_SECONDS, Chat, ChatNotConnectedError, Chats

NO_COMPOSER = "the prompt box did not take it (no_composer)"
REAL_CLOCK = time.time


def _clock_moved(seconds: float) -> None:
    """The chats' clock seconds from now, as if that much time had passed."""
    Chat.clock = staticmethod(lambda: REAL_CLOCK() + seconds)


with description("live chats") as self:
    with before.each:
        self.chats = Path(tempfile.mkdtemp(prefix="cdd-chats-"))
        self.claude_config = Path(tempfile.mkdtemp(prefix="claude-config-"))
        (self.claude_config / "sessions").mkdir()
        os.environ["CDD_CHATS_FOLDER"] = str(self.chats)
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.claude_config)
        Chat.clock = staticmethod(REAL_CLOCK)

    with after.each:
        Chat.clock = staticmethod(REAL_CLOCK)
        os.environ.pop("CDD_CHATS_FOLDER", None)
        os.environ.pop("CLAUDE_CONFIG_DIR", None)

    # The desktop app keeps a closed chat's Claude Code process running, so its record in the sessions folder names a
    # process that runs, while its cdd-board mod has stopped checking in (#137).
    with context("with a chat closed in the Claude app whose process still runs"):
        with before.each:
            record = self.claude_config / "sessions" / f"{os.getpid()}-closed.json"
            record.write_text(json.dumps({"pid": os.getpid(), "sessionId": "closed"}), encoding="utf-8")
            Chat.load("closed").check_in(name="closed chat")
            Chat.load("open").check_in(name="open chat")
            _clock_moved(CHAT_GONE_SECONDS + 1)
            Chat.load("open").check_in(name="open chat")

        with it("should list only the chat still checking in"):
            expect([chat.id for chat in Chats.load().list()]).to(equal(["open"]))

        with it("should refuse a message to the closed chat"):
            expect(lambda: Chat.load("closed").send("fill", "a report")).to(raise_error(ChatNotConnectedError))

    with context("with a message to a chat whose turn started as it took it"):
        with before.each:
            self.chat = Chat.load("busy")
            self.chat.check_in(name="busy chat")
            self.receipt = self.chat.mailbox.put("fill", "a report from another chat")
            taken = self.chat.check_in()
            self.chat.check_in(is_busy=True)
            self.chat.confirm(taken[0].message, False, NO_COMPOSER)

        with it("should give the sender a receipt naming the message"):
            expect(self.receipt.text).to(equal("a report from another chat"))

        with it("should tell the sender the message waits for the chat's turn to end, and why"):
            message = self.chat.mailbox.message(self.receipt.message)
            expect((message.state, message.reason)).to(equal(("waiting", NO_COMPOSER)))

        with it("should keep it from the chat while its turn runs"):
            _clock_moved(REDELIVER_SECONDS + 1)
            expect(self.chat.check_in(is_busy=True)).to(be_empty)

        with it("should deliver it once the chat's turn has ended"):
            _clock_moved(REDELIVER_SECONDS + 1)
            expect([command.text for command in self.chat.check_in()]).to(equal(["a report from another chat"]))

        with context("that the chat then shows"):
            with before.each:
                _clock_moved(REDELIVER_SECONDS + 1)
                taken = self.chat.check_in()
                self.chat.confirm(taken[0].message, True)

            with it("should tell the sender it was delivered"):
                expect(self.chat.mailbox.message(self.receipt.message).state).to(equal("shown"))

        with context("whose chat then closes"):
            with before.each:
                _clock_moved(CHAT_GONE_SECONDS + 1)

            with it("should tell the sender it failed because the chat is gone"):
                message = self.chat.mailbox.message(self.receipt.message)
                expect(f"{message.state}: {message.reason}").to(contain("failed: the chat has gone"))

    with context("with a message whose file in the mailbox does not read"):
        with before.each:
            self.chat = Chat.load("reader")
            self.chat.check_in(name="reader")
            self.receipt = self.chat.mailbox.put("submit", "a report")
            (self.chats / "reader" / "waiting" / f"{self.receipt.message}.json").write_text("{not json", encoding="utf-8")
            self.taken = self.chat.check_in()

        with it("should give the chat none of it"):
            expect(self.taken).to(be_empty)

        with it("should tell the sender the mailbox could not read it"):
            message = self.chat.mailbox.message(self.receipt.message)
            expect(f"{message.state}: {message.reason}").to(contain("failed: the mailbox could not read"))

