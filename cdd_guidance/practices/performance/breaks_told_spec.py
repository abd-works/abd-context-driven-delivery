"""Who hears of a limit passed while the cdd server runs, and who is asked to find the cause."""
import json
import os
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]
for _root in (_REPO, _REPO / "tools"):
    if str(_root) not in sys.path:
        sys.path.insert(0, str(_root))

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.performance.breaks_told import BreaksTold
from harness.chat.chat import Chat, ChatNotConnectedError
from harness.metrics.limit_break import Break
from harness.metrics.measure_types import MEMORY, SPEED
from harness.metrics.target import Target
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.error_display.failure_fix import FIXED, FailureFixes
from tools.prompt_queue.prompt_queue import Queue

ASKING, CDD_CHAT = "ada-chat", "cdd-chat"
_BATCH = Target("sell-books/keep-catalogue/rename-books/step-3", SPEED, 3, "two-hundred-books", "story_tests/sell-books/books.md")
CAUSE = "it waited beside graph.synch"


def _batch_over(cause: str = CAUSE, figure: float = 8.31, count: int = 1) -> Break:
    return Break("node edits", cause, _BATCH, figure, figure, count, True, action="graph.batch of 12 edits", asked_by=ASKING, detail="Server process 51676.")


def _memory_over(figure: float, count: int = 1) -> Break:
    return Break("the cdd server's memory", "", Target("harness/mcp/server-watch/repository-memory", MEMORY, 500, "one-repository-of-250-mb"), figure, figure, count)


def _heard(chat: str) -> list[dict]:
    """Each failure chat was shown, with what is said of it to whoever fixes it."""
    return [json.loads(message.text) for message in Chat.load(chat).messages() if message.kind == "failure"]


with description("a limit passed, told") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.kept = {name: os.environ.get(name) for name in ("CDD_CHATS_FOLDER", "CDD_HOME", "CLAUDE_CONFIG_DIR")}
        for name in self.kept:
            os.environ[name] = SPEC_FOLDERS.made(prefix="told-")
        Chat.load(ASKING).check_in(is_busy=False, name="ada")
        self.tell = BreaksTold().tell

    with after.each:
        for name, value in self.kept.items():
            os.environ.pop(name) if value is None else os.environ.__setitem__(name, value)
        self.made.remove()

    with context("to a chat whose queue has no performance robot"):
        with it("should show the action with its size, how long it took and the limit, in the chat that asked"):
            self.tell(_batch_over())
            expect([each["failure"] for each in _heard(ASKING)]).to(equal(["graph.batch of 12 edits took 8.31 s and is still running; its limit is 3 s"]))

        with it("should say what slowed it, how many times and where the limit is written"):
            self.tell(_batch_over(count=4))
            expect(_heard(ASKING)[0]["context"]).to(contain("What slowed it: it waited beside graph.synch.", "4 times, at worst 8.31 s", "story_tests/sell-books/books.md", "Server process 51676."))

        with it("should leave the fix to that chat the first time"):
            self.tell(_batch_over())
            expect(FailureFixes().of(_heard(ASKING)[0]["failure"])).to(equal({}))

        with it("should ask for no second fix when it is told again, worse than before"):
            self.tell(_batch_over())
            self.tell(_batch_over(figure=20, count=5))
            worse = next(each["failure"] for each in _heard(ASKING) if "took 20 s" in each["failure"])
            expect(FailureFixes().of(worse)["state"]).to(equal("fixing"))

    with context("to a chat whose queue has a performance robot"):
        with before.each:
            self.queue = Queue.of_chat(ASKING)
            self.queue.switch_on()
            self.queue.new_bot("Story tests", "Stories", [{"text": "Write the tests", "title": "Write the tests"}])
            self.queue.new_bot("Performance", "speed and memory", [{"text": "Profile the search", "title": "Profile the search"}])

            def cards() -> list[tuple[str, str]]:
                return [(item.robot, item.title) for item in self.queue.prompts if not item.is_done]

            self.cards = cards

        with it("should put a card for the cause at the front, for that robot"):
            self.tell(_batch_over())
            expect(self.cards()[0]).to(equal(("Performance", "Over the limit in node edits: it waited beside graph.synch")))

        with it("should still show the person the break, as being fixed by that robot"):
            self.tell(_batch_over())
            fix = FailureFixes().of(_heard(ASKING)[0]["failure"])
            expect([fix["state"], fix["root_cause"]]).to(equal(["fixing", CAUSE]))
            expect(fix["note"]).to(contain("Performance"))

        with it("should keep one card for one cause, however often it is told"):
            self.tell(_batch_over())
            self.tell(_batch_over(figure=20, count=5))
            expect(len(self.cards())).to(equal(3))

        with it("should add a card for another cause"):
            self.tell(_batch_over())
            self.tell(_batch_over("the work of graph.batch itself"))
            expect(len(self.cards())).to(equal(4))

        with it("should add a card again for a cause that comes back once its card is done"):
            self.tell(_batch_over())
            self.queue.prompts[0].done()
            self.tell(_batch_over())
            expect(len(self.cards())).to(equal(3))

    with context("by a server that started again since it was told"):
        with before.each:
            self.now = 1_000_000.0
            self.server = lambda: BreaksTold(clock=lambda: self.now).tell
            self.server()(_batch_over())

        with it("should not be shown again"):
            self.server()(_batch_over(figure=9))
            expect(len(_heard(ASKING))).to(equal(1))

        with it("should be shown again once the chat said it was fixed"):
            FailureFixes().report(_heard(ASKING)[0]["failure"], FIXED, CAUSE, "")
            self.server()(_batch_over(figure=9))
            expect(len(_heard(ASKING))).to(equal(2))

        with it("should be shown again when it comes back after a day away"):
            self.now += 25 * 3600
            self.server()(_batch_over(figure=9))
            expect(len(_heard(ASKING))).to(equal(2))

    with context("of the server's own memory, which no chat asked for"):
        with before.each:
            Chat.load(CDD_CHAT).check_in(is_busy=False, name="cdd", folder=str(_REPO))

        with it("should be shown in a chat working on CDD's checkout"):
            self.tell(_memory_over(5352.4))
            expect([each["failure"] for each in _heard(CDD_CHAT)]).to(equal(["the cdd server's memory is at 5,352 MB; its limit is 500 MB"]))

        with it("should be shown once, however far it grows and however often the server starts again"):
            self.tell(_memory_over(900))
            self.tell(_memory_over(1900, count=2))
            BreaksTold().tell(_memory_over(4000))
            expect(len(_heard(CDD_CHAT))).to(equal(1))

    with context("with no chat live"):
        with it("should say so to the watch, which then tells the next one of that cause"):
            clock, Chat.clock = Chat.clock, staticmethod(lambda: 1e12)
            try:
                expect(lambda: self.tell(_batch_over())).to(raise_error(ChatNotConnectedError))
            finally:
                Chat.clock = staticmethod(clock)
