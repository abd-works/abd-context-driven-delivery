"""Who hears of a limit passed while the cdd server runs, and who is asked to find the cause."""
import json
import os
import sys
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

_REPO = Path(__file__).resolve().parents[3]
for _root in (_REPO, _REPO / "tools"):
    if str(_root) not in sys.path:
        sys.path.insert(0, str(_root))

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.performance.breaks_told import BreaksTold
from harness.chat.chat import Chat, ChatNotConnectedError
import harness.metrics.watch as watch_module
from harness.metrics.limit_break import Break, WatchedWork
from harness.metrics.measure_types import MEMORY, SPEED
from harness.metrics.spec_support.fake_watch_clock import FakeWatchClock
from harness.metrics.target import Target
from harness.metrics.watch import Watch
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.error_display.failure_fix import FIXED, FailureFixes
from tools.prompt_queue.prompt_queue import Queue

ASKING, CDD_CHAT = "ada-chat", "cdd-chat"
_BATCH = Target("sell-books/keep-catalogue/rename-books/step-3", SPEED, 3, "two-hundred-books", "story_tests/sell-books/books.md")
_MEMORY = Target("harness/mcp/server-watch/repository-memory", MEMORY, 500, "one-repository-of-250-mb")
CAUSE = "the work of graph.synch"
SLOW_CALLS = "Calls that take 10 seconds or more"


def _batch_over(cause: str = CAUSE, figure: float = 41.31, count: int = 1) -> Break:
    return Break("node edits", cause, _BATCH, figure, figure, count, True, action="graph.batch of 12 edits", asked_by=ASKING, detail="Server process 51676.")


def _memory_over(figure: float, count: int = 1) -> Break:
    return Break("the cdd server's memory", "", _MEMORY, figure, figure, count)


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
            expect([each["failure"] for each in _heard(ASKING)]).to(equal(["graph.batch of 12 edits took 41.31 s and is still running; its limit is 3 s"]))

        with it("should say what slowed it, how many times and where the limit is written"):
            self.tell(_batch_over(count=4))
            expect(_heard(ASKING)[0]["context"]).to(contain("What slowed it: the work of graph.synch.", "4 times, at worst 41.31 s", "story_tests/sell-books/books.md", "Server process 51676."))

        with it("should ask that chat to use its open card about slow calls, and to make one only when there is none"):
            self.tell(_batch_over())
            expect(_heard(ASKING)[0]["context"]).to(contain("add this to it; make a card only when there is none"))

        with it("should leave the fix to that chat the first time"):
            self.tell(_batch_over())
            expect(FailureFixes().of(_heard(ASKING)[0]["failure"])).to(equal({}))

        with it("should not be shown again the same day, however much worse"):
            self.tell(_batch_over())
            self.tell(_batch_over(figure=120, count=5))
            expect(len(_heard(ASKING))).to(equal(1))

    with context("to a chat whose queue has a performance robot"):
        with before.each:
            self.queue = Queue.of_chat(ASKING)
            self.queue.switch_on()
            self.queue.new_bot("Story tests", "Stories", [{"text": "Write the tests", "title": "Write the tests"}])
            self.queue.new_bot("Performance", "speed and memory", [{"text": "Profile the search", "title": "Profile the search"}])

            def cards() -> list[tuple[str, str]]:
                return [(item.robot, item.title) for item in self.queue.prompts if not item.is_done]

            def causes() -> list[str]:
                return [step["title"] for item in self.queue.prompts if item.title == SLOW_CALLS and not item.is_done for step in item.steps.listed]

            self.cards, self.causes = cards, causes

        with it("should put a card about slow calls at the bottom, for that robot, with the cause as its step"):
            self.tell(_batch_over())
            expect([self.cards()[-1], self.causes()]).to(equal([("Performance", SLOW_CALLS), [f"Over the limit: {CAUSE}"]]))

        with it("should still show the person the break, as being fixed by that robot"):
            self.tell(_batch_over())
            fix = FailureFixes().of(_heard(ASKING)[0]["failure"])
            expect([fix["state"], fix["root_cause"]]).to(equal(["fixing", CAUSE]))
            expect(fix["note"]).to(contain("Performance"))

        with it("should keep one card for one cause, however often it is told"):
            self.tell(_batch_over())
            self.tell(_batch_over(figure=120, count=5))
            expect([len(self.cards()), len(self.causes())]).to(equal([3, 1]))

        # The person, 2026-12-15: "when a bot finds an error during a task fix the error, don't create a new item! we
        # will be adding items forever".
        with it("should put another cause on the open card about slow calls, as a step of its own"):
            self.tell(_batch_over())
            self.tell(_batch_over("the work of graph.batch"))
            expect([len(self.cards()), self.causes()]).to(equal([3, [f"Over the limit: {CAUSE}", "Over the limit: the work of graph.batch"]]))

        with it("should put it there when another chat asked, whose queue has no such robot"):
            self.tell(_batch_over())
            Chat.load(CDD_CHAT).check_in(is_busy=False, name="cdd")
            self.tell(replace(_batch_over("the work of graph.batch"), asked_by=CDD_CHAT))
            expect([len(self.causes()), Queue.of_chat(CDD_CHAT).prompts, len(_heard(CDD_CHAT))]).to(equal([2, [], 1]))

        with it("should put it there when the card was renamed"):
            self.tell(_batch_over())
            self.queue.item(self.queue.prompts[-1].id).set_title("Slow edits")
            self.tell(_batch_over("the work of graph.batch"))
            expect([self.cards()[-1][1], len(self.queue.prompts[-1].steps.listed)]).to(equal(["Slow edits", 2]))

        # The judge, 2026-12-15: an open card a robot had made was not seen, so a second one was.
        with it("should put it on the open card a person or a robot made and marked as about slow calls, whatever its title"):
            made = self.queue.new_item("Edits wait behind a read", title="Find why edits wait", about="slow-calls")
            self.tell(_batch_over())
            card = self.queue.item(made["id"])
            expect([len(self.cards()), [step["title"] for step in card.steps.listed]]).to(equal([3, [f"Over the limit: {CAUSE}"]]))

        with it("should put it on a card marked as about slow calls only since"):
            self.queue.item(self.queue.prompts[1].id).set_about("slow-calls")
            self.tell(_batch_over())
            expect([len(self.cards()), self.queue.prompts[1].steps.listed[-1]["title"]]).to(equal([2, f"Over the limit: {CAUSE}"]))

        with it("should keep one step for a long call and every call that waited behind it"):
            self.tell(_batch_over("the work of validate.validate"))
            waited = Break("the calls the cdd server answers", "the work of validate.validate", _BATCH, 31, 31, 1, True, action="board.show", asked_by=ASKING)
            self.tell(waited)
            expect([self.causes(), len(_heard(ASKING))]).to(equal([["Over the limit: the work of validate.validate"], 1]))

        with it("should tell of a cause that comes back once its card is done, on a new card"):
            self.tell(_batch_over())
            self.queue.prompts[-1].done()
            self.tell(_batch_over())
            expect([len(self.cards()), len(_heard(ASKING))]).to(equal([3, 2]))

        with it("should tell of a cause that comes back once its step is done, on the same card"):
            self.tell(_batch_over())
            self.tell(_batch_over("the work of graph.batch"))
            self.queue.item(self.queue.prompts[-1].id).step(1).done()
            self.tell(_batch_over())
            expect([len(self.cards()), len(self.causes()), len(_heard(ASKING))]).to(equal([3, 3, 3]))

        with it("should tell of a cause again once its card is gone from every queue"):
            self.tell(_batch_over())
            self.queue.item(self.queue.prompts[-1].id).remove()
            self.tell(_batch_over())
            expect([len(self.cards()), len(_heard(ASKING))]).to(equal([3, 2]))

        with it("should keep the server's memory on a card of its own"):
            self.tell(_batch_over())
            self.tell(replace(_memory_over(900), asked_by=ASKING))
            expect([title for _, title in self.cards()][2:]).to(equal([SLOW_CALLS, "The cdd server has no memory left"]))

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

    # The person, 2026-12-15: "if they are just over limits delete those cards".
    with context("by a watch that tells only what stops work"):
        with before.each:
            self.free = 9000.0
            self.queue = Queue.of_chat(ASKING)
            self.queue.switch_on()
            self.queue.new_bot("Performance", "speed and memory", [{"text": "Profile the search", "title": "Profile the search"}])
            told, self.clock = BreaksTold(free_megabytes=lambda: self.free), FakeWatchClock()
            self.watch = Watch([_BATCH, _MEMORY], self.clock)
            self.watch.tell_with(told.tell)
            self.watch.tells_from(told.told_from)

            def batch_taking(seconds: float) -> None:
                action = self.watch.action(WatchedWork(_BATCH.node_path, _BATCH.dataset, "node edits", CAUSE, "graph.batch of 12 edits", ASKING))
                self.clock.pass_seconds(seconds)
                action.end()
                self.clock.pass_seconds(0)

            self.batch_taking = batch_taking

        with it("should leave a call that ends just over its limit out of the queue and the chat"):
            with patch.object(watch_module, "logger"):
                self.batch_taking(3.2)
            expect([len(self.queue.prompts), _heard(ASKING)]).to(equal([1, []]))

        with it("should put a call that reaches 10 seconds on a card with the time it took"):
            self.batch_taking(47)
            card = self.queue.prompts[-1]
            expect([card.title, card.steps.listed[0]["title"], card.text.split("; ")[0]]).to(equal([SLOW_CALLS, f"Over the limit: {CAUSE}", "graph.batch of 12 edits took 10 s and is still running"]))

        with it("should leave memory over its limit out while the machine has some free"):
            self.watch.memory(WatchedWork(_MEMORY.node_path, _MEMORY.dataset, "the cdd server's memory"), lambda: 5352.0)
            with patch.object(watch_module, "logger"):
                self.clock.pass_seconds(600)
            expect([len(self.queue.prompts), _heard(ASKING)]).to(equal([1, []]))

        with it("should tell of memory over its limit once the machine has none left to give"):
            self.watch.memory(WatchedWork(_MEMORY.node_path, _MEMORY.dataset, "the cdd server's memory"), lambda: 5352.0)
            with patch.object(watch_module, "logger"):
                self.clock.pass_seconds(600)
            self.free = 120.0
            self.clock.pass_seconds(10)
            expect([self.queue.prompts[-1].title, len(_heard(ASKING))]).to(equal(["The cdd server has no memory left", 1]))
