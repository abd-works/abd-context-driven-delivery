"""FixSending: where every window's messages go, the chat chosen for them and whether each goes straight to it, which
the guidance panel and the CDD Kanban both read and turn, and which the session's file comments are sent by. The
scenarios are replayed by
story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send-work-to-chat.story.domain.spec.py;
the panel's view by space/session/app/fix-sending-view.spec.ts."""

import json
import threading
import time

from expects import equal, expect, raise_error
from mamba import after, before, context, description, it

from space.kanban.session_board_examples import CHECKOUT_CHAT, CHECKOUT_FLOW_IN_SRC_CHECKOUT, EMPTY_CART_COMMENT, seed_checkout_flow, seed_connected_chat, seed_file_comments
from space.kanban.session_board_tiers import DomainTier
from harness.agent_tools.tool_call import ToolCall
from space.session.fix_sending import ChatNotChosenRefused

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Seed: what the board's file already keeps beside the switch, a stage's WIP limit.
WIP_LIMITS = {"implementation": 2}


def _kinds_queued(world, chat: str = CHECKOUT_CHAT) -> list[str]:
    return [message["kind"] for message in world.data_of(world.Chat.load(chat).messages())]


def _texts_queued(world, chat: str = CHECKOUT_CHAT) -> list[str]:
    return [message["text"] for message in world.data_of(world.Chat.load(chat).messages())]


# A failure a page meets, and what the page was doing then.
PAGE_FAILURE = "board.show failed: the cdd server is not running"
PAGE_CONTEXT = "Reading the board, in the CDD Kanban"


def _world_with_comment():
    """A board whose checkout-flow has its connected chat and the empty-cart comment on order.py, not sent yet."""
    world = DomainTier().open()
    seed_checkout_flow(world)
    seed_connected_chat(world)
    seed_file_comments(world, EMPTY_CART_COMMENT)
    return world


def _comment_sent(world) -> list[str]:
    """The kinds of message the chat holds once checkout-flow's empty-cart comment is sent to it."""
    world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.send(anchor=EMPTY_CART_COMMENT.anchor, chat=CHECKOUT_CHAT)
    return _kinds_queued(world)


# Each context makes its board once and turns the switch once; its examples only read what that left.
with description("the repository's Send fixes directly") as self:
    with context("that no one has turned on"):
        with before.all:
            self.world = DomainTier().open()

        with after.all:
            DomainTier().close(self.world)

        with it("should put a fix in the chat's prompt to edit"):
            expect(self.world.sessions.fix_sending.kind).to(equal("fill"))

    with context("that is turned on in the CDD Kanban"):
        with before.all:
            self.world = DomainTier().open()
            board_file = self.world.sessions.board_file
            board_file.parent.mkdir(parents=True, exist_ok=True)
            board_file.write_text(json.dumps({"wip_limits": WIP_LIMITS}), encoding="utf-8")
            self.world.FixSending.load().send_directly(is_on=True)

        with after.all:
            DomainTier().close(self.world)

        with it("should send a fix straight to the chat"):
            expect(self.world.sessions.fix_sending.kind).to(equal("command"))

        with it("should keep what else the board's file holds"):
            expect(json.loads(self.world.sessions.board_file.read_text(encoding="utf-8"))["wip_limits"]).to(equal(WIP_LIMITS))

    with context("that is turned on while the CDD Kanban changes a WIP limit it read before"):
        with before.all:
            self.world = DomainTier().open()
            board = self.world.Board.load()
            board.column("Discovery").set_wip_limit(3)
            self.world.FixSending.load().send_directly(is_on=True).choose_chat(chat=CHECKOUT_CHAT)
            board.column("Discovery").set_wip_limit(5)

        with after.all:
            DomainTier().close(self.world)

        with it("should stay on"):
            expect(self.world.FixSending.load().sends_directly).to(equal(True))

        with it("should keep the chat chosen"):
            expect(json.loads(self.world.sessions.board_file.read_text(encoding="utf-8"))["chat_for_messages"]).to(equal(CHECKOUT_CHAT))

    with context("that is off while a file comment is sent to the chat"):
        with before.all:
            self.world = _world_with_comment()
            self.kinds = _comment_sent(self.world)

        with after.all:
            DomainTier().close(self.world)

        with it("should put the comment in the chat's prompt"):
            expect(self.kinds).to(equal(["fill"]))

    with context("that is on while a file comment is sent to the chat"):
        with before.all:
            self.world = _world_with_comment()
            self.world.FixSending.load().send_directly(is_on=True)
            self.kinds = _comment_sent(self.world)

        with after.all:
            DomainTier().close(self.world)

        with it("should send the comment straight to the chat"):
            expect(self.kinds).to(equal(["command"]))


with description("the chat chosen for messages") as self:
    with context("that a person chose before a page opened from another chat"):
        with before.all:
            self.world = DomainTier().open()
            self.world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
            self.world.Chat.load("billing-chat").check_in(is_busy=False)
            self.world.FixSending.load().choose_chat(chat="billing-chat").open_from(chat=CHECKOUT_CHAT)

        with after.all:
            DomainTier().close(self.world)

        with it("should stay the chat the person chose"):
            expect(self.world.FixSending.load().chat.id).to(equal("billing-chat"))

    with context("that is not chosen while a message is sent"):
        with before.all:
            self.world = DomainTier().open()
            self.world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)

        with after.all:
            DomainTier().close(self.world)

        with it("should refuse to send it"):
            expect(lambda: self.world.FixSending.load().send(text="/actions-sketch stories-story-map")).to(raise_error(ChatNotChosenRefused))

    with context("that is chosen while a message is sent with Send directly off"):
        with before.all:
            self.world = DomainTier().open()
            self.world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
            self.world.FixSending.load().choose_chat(chat=CHECKOUT_CHAT).send(text="/actions-sketch stories-story-map")

        with after.all:
            DomainTier().close(self.world)

        with it("should put it in the chat's prompt"):
            expect(_kinds_queued(self.world)).to(equal(["fill"]))

    # Card 8de4e8e7858c: a send that always put the message in the prompt passed every example before this one.
    with context("that is chosen while a message is sent with Send directly on"):
        with before.all:
            self.world = DomainTier().open()
            self.world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
            self.world.FixSending.load().choose_chat(chat=CHECKOUT_CHAT).send_directly(is_on=True).send(text="/actions-sketch stories-story-map")

        with after.all:
            DomainTier().close(self.world)

        with it("should send it straight to the chat"):
            expect(_kinds_queued(self.world)).to(equal(["command"]))


# Card 327a0824dc2a: a page's failures and the files it shows in the chat went to the chat in the page's ?chat= link,
# not the one chosen for messages.
with description("a page's failure") as self:
    with context("that a page another chat opened meets while a chat is chosen"):
        with before.all:
            self.world = DomainTier().open()
            self.world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
            self.world.Chat.load("billing-chat").check_in(is_busy=False)
            self.world.FixSending.load().choose_chat(chat=CHECKOUT_CHAT).tell_failure(failure=PAGE_FAILURE, context=PAGE_CONTEXT, opened_from="billing-chat")

        with after.all:
            DomainTier().close(self.world)

        with it("should show it on the chosen chat's bar"):
            expect(_kinds_queued(self.world)).to(equal(["failure"]))

        with it("should say what failed and what the page was doing"):
            expect([json.loads(text) for text in _texts_queued(self.world)]).to(equal([{"failure": PAGE_FAILURE, "context": PAGE_CONTEXT}]))

        with it("should not reach the chat that opened the page"):
            expect(_kinds_queued(self.world, "billing-chat")).to(equal([]))

    with context("that a page a chat opened meets while no chat is chosen"):
        with before.all:
            self.world = DomainTier().open()
            self.world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
            self.world.FixSending.load().tell_failure(failure=PAGE_FAILURE, context=PAGE_CONTEXT, opened_from=CHECKOUT_CHAT)

        with after.all:
            DomainTier().close(self.world)

        with it("should show it on the bar of the chat that opened the page"):
            expect(_kinds_queued(self.world)).to(equal(["failure"]))

        with it("should choose that chat for messages"):
            expect(self.world.FixSending.load().chat.id).to(equal(CHECKOUT_CHAT))

    with context("that a page no chat opened meets while no chat is chosen"):
        with before.all:
            self.world = DomainTier().open()

        with after.all:
            DomainTier().close(self.world)

        with it("should refuse to tell it"):
            expect(lambda: self.world.FixSending.load().tell_failure(failure=PAGE_FAILURE, context=PAGE_CONTEXT, opened_from="")).to(raise_error(ChatNotChosenRefused))


with description("a file a page shows in the chat") as self:
    with context("that a page another chat opened shows while a chat is chosen"):
        with before.all:
            self.world = DomainTier().open()
            self.world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
            self.world.Chat.load("billing-chat").check_in(is_busy=False)
            # The page's call, which names the page's project and works in the session open there.
            self.page = ToolCall({}, self.world.project.root)
            self.world.FixSending.load().choose_chat(chat=CHECKOUT_CHAT).show_file(path="story_tests/shop/add-book.story.test.ts", opened_from="billing-chat", call=self.page)

        with after.all:
            DomainTier().close(self.world)

        with it("should open it in the chosen chat's file viewer"):
            expect(_kinds_queued(self.world)).to(equal(["open_file"]))

        # Issue 305: the chat chosen for messages may work in another checkout of the repository, whose session's roots do
        # not hold the page's file, so the file names the page's checkout and session.
        with it("should name the checkout and the session the page works in, so the file opens in that checkout's Files page whichever checkout the chosen chat works in"):
            expect([json.loads(text) for text in _texts_queued(self.world)]).to(equal([{"path": "story_tests/shop/add-book.story.test.ts", "project": str(self.world.project.root), "session": "main"}]))

        with it("should not reach the chat that opened the page"):
            expect(_kinds_queued(self.world, "billing-chat")).to(equal([]))


# Card f322aa619945: the guidance panel read fix-sending.show every 2 s while the page sat still (31 calls in 63 s from
# one idle page); it holds one waiting call instead, answered as soon as where messages go changes, as the comments' is.
with description("where messages go, as a page waits on it") as self:
    with before.all:
        self.world = DomainTier().open()
        self.world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        self.read = self.world.FixSending.load().show().version

    with after.all:
        DomainTier().close(self.world)

    with it("should say what it reads as"):
        expect(self.read != 0).to(equal(True))

    with context("unchanged since the page read it"):
        with it("should answer it unchanged once the wait ends"):
            started = time.monotonic()
            answered = self.world.FixSending.load().show_after(self.read, wait_seconds=0.05)
            expect([answered.version, time.monotonic() - started >= 0.05]).to(equal([self.read, True]))

    with context("with a chat that checked in since the page read it"):
        with it("should answer at once with that chat among those a person can choose"):
            read = self.world.FixSending.load().show().version
            self.world.Chat.load("billing-chat").check_in(is_busy=False)
            started = time.monotonic()
            answered = self.world.FixSending.load().show_after(read, wait_seconds=5)
            expect([time.monotonic() - started < 1, sorted(chat.id for chat in answered.chats)]).to(equal([True, ["billing-chat", CHECKOUT_CHAT]]))

    with context("with a chat chosen in another window while the page waits"):
        with it("should answer as soon as it is chosen, with that chat"):
            read = self.world.FixSending.load().show().version
            answers: list = []
            waiting = threading.Thread(target=lambda: answers.append(self.world.FixSending.load().show_after(read, wait_seconds=5)))
            started = time.monotonic()
            waiting.start()
            time.sleep(0.02)
            self.world.FixSending.load().choose_chat(chat=CHECKOUT_CHAT)
            waiting.join(5)
            expect([time.monotonic() - started < 1, answers[0].chat.id if answers else None]).to(equal([True, CHECKOUT_CHAT]))
