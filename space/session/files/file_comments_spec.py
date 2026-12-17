"""The file comments of a ticket that has no session yet, such as a backlog idea the board shows: there is nothing to
show, so they are shown as none, and a comment added to them is refused by the session's name. And the file comments of
a file edited or renamed between the comment and its sending."""

import time

from expects import equal, expect, raise_error
from mamba import after, before, context, description, it

import space.session  # noqa: F401 - registers how a call opens the session it names
from harness.agent_tools.tool_call import ToolCall
from harness.chat.chat import KEPT_MESSAGES, MOST_REFUSALS, REDELIVER_SECONDS
from space.kanban.session_board_examples import CHECKOUT_CHAT, CHECKOUT_FLOW_IN_SRC_CHECKOUT, EMPTY_CART_COMMENT, LINE_30_COMMENT, ORDER_FILE, ORDER_TEXT, seed_checkout_flow, seed_comment_shown_in_chat, seed_connected_chat, seed_file_comments
from space.kanban.session_board_tiers import DomainTier
from space.session.files.file_comments import FileCommentNoLongerOnItsLinesError, FileComments
from space.session.session import SessionNotFoundError
from space.session.spec_support.attempts import attempted, raised
from space.session.spec_support.throwaway_project import ExampleHome, ThrowawayProject

# A ticket's session.json the board names before any session was made for it.
NO_SESSION = ".sessions/idea-only/session.json"

# The examples only ask, and the one that adds is refused, so one project serves them all.
with description("the file comments of a ticket with no session yet"):
    with before.all:
        self.home = ExampleHome()
        self.project = ThrowawayProject()
        self.comments = FileComments.load(NO_SESSION, call=ToolCall(project=self.project.root))

    with after.all:
        self.project.close()
        self.home.close()

    with context("that are shown"):
        with it("should show no comment on lines of a file"):
            expect(self.comments.show().comments).to(equal([]))

        with it("should show no comment on a subject"):
            expect(self.comments.show().subject_comments).to(equal([]))

        with it("should name the session.json the ticket names"):
            expect(self.comments.show().session_file).to(equal(NO_SESSION))

    with context("that a comment is added to"):
        with it("should refuse it, naming the session it has no session for"):
            expect(lambda: self.comments.add_about("ticket", "idea-only", "split this")).to(raise_error(SessionNotFoundError))


# A file a comment is on, edited or renamed between the comment and its sending (ember-03): what the comment marks and
# sends follows the lines it was written on, and a comment whose lines are gone is refused, not sent naming the wrong
# lines or a file that is not there.

# Two lines a person adds at the top of order.py after commenting on lines 12 to 14, which move them to 14 to 16.
TWO_LINES_ABOVE = "# a new first line\n# a new second line\n"
MOVED_ANCHOR = f"{ORDER_FILE}:L14-L16"
RENAMED_FILE = "src/checkout/placed_order.py"


def _comments(world) -> FileComments:
    return world.Ticket.load(CHECKOUT_FLOW_IN_SRC_CHECKOUT.name).session.file_comments


def _commented_world():
    """checkout-flow with its connected chat and the empty-cart comment on order.py, not sent yet: each context below
    makes one and changes its file once, and its examples read or send what that change left."""
    world = DomainTier().open()
    seed_checkout_flow(world)
    seed_connected_chat(world)
    seed_file_comments(world, EMPTY_CART_COMMENT)
    return world


with description("a file comment whose file changes before it is sent") as self:
    with context("that has lines added above the comment"):
        with before.all:
            self.world = _commented_world()
            self.world.project.seed_file(ORDER_FILE, TWO_LINES_ABOVE + ORDER_TEXT)
            self.marked = [comment.anchor for comment in _comments(self.world).on(ORDER_FILE)]
            _comments(self.world).send(anchor=MOVED_ANCHOR, chat=CHECKOUT_CHAT)
            self.sent = self.world.data_of(self.world.Chat.load(CHECKOUT_CHAT).messages())[0]["text"]

        with after.all:
            DomainTier().close(self.world)

        with it("should mark the lines that hold its text now"):
            expect(self.marked).to(equal([MOVED_ANCHOR]))

        with it("should send the chat the lines that hold its text now"):
            expect(self.sent.splitlines()[:2]).to(equal([f"{ORDER_FILE}:14-16: {EMPTY_CART_COMMENT.text}", "> 14 |     def place(self, cart: Cart) -> Order:"]))

    with context("that is renamed"):
        with before.all:
            self.world = _commented_world()
            self.world.project.seed_file(RENAMED_FILE, ORDER_TEXT)
            (self.world.project.root / ORDER_FILE).unlink()
            self.refused = raised(attempted(lambda: _comments(self.world).send(anchor=EMPTY_CART_COMMENT.anchor, chat=CHECKOUT_CHAT)))
            attempted(lambda: _comments(self.world).send_open(chat=CHECKOUT_CHAT))
            self.states = [comment.state for comment in _comments(self.world).comments]

        with after.all:
            DomainTier().close(self.world)

        with it("should refuse to send it, naming the file it is on"):
            expect(self.refused).to(raise_error(FileCommentNoLongerOnItsLinesError, f"{EMPTY_CART_COMMENT.anchor} is on {ORDER_FILE}, which no longer holds its lines; comment on the file as it reads now"))

        with it("should keep it not sent"):
            expect(self.states).to(equal(["not_sent"]))

    with context("whose commented lines are rewritten"):
        with before.all:
            self.world = _commented_world()
            self.world.project.seed_file(ORDER_FILE, ORDER_TEXT.replace("raise EmptyCartError(cart.id)", "return Order.empty()"))
            self.refused = raised(attempted(lambda: _comments(self.world).send(anchor=EMPTY_CART_COMMENT.anchor, chat=CHECKOUT_CHAT)))

        with after.all:
            DomainTier().close(self.world)

        with it("should refuse to send it"):
            expect(self.refused).to(raise_error(FileCommentNoLongerOnItsLinesError))


# A file comment the chat refused, then followed by more messages than the chat keeps (ember-01): the refusal stays,
# so the comment reads not sent and is never cleared as processed.
with description("a file comment the chat refused") as self:
    with before.all:
        self.world = DomainTier().open()
        seed_checkout_flow(self.world)
        seed_connected_chat(self.world)
        seed_file_comments(self.world, EMPTY_CART_COMMENT, sent_to=CHECKOUT_CHAT)
        self.world.Chat.kept_messages = 3
        # A refused message waits again for the chat's turn to end, and fails only once refused MOST_REFUSALS times.
        self.clock = [time.time()]
        self.world.Chat.clock = staticmethod(lambda: self.clock[0])
        chat = self.world.Chat.load(CHECKOUT_CHAT)
        refused = self.world.data_of(chat.check_in(is_busy=False))[0]["message"]
        for _ in range(MOST_REFUSALS):
            chat.confirm(message=refused, is_shown=False, reason="a Stop stands")
            self.clock[0] += REDELIVER_SECONDS
            chat.check_in(is_busy=False)

    with after.all:
        self.world.Chat.clock = staticmethod(time.time)
        self.world.Chat.kept_messages = KEPT_MESSAGES
        DomainTier().close(self.world)

    with context("that is followed by more messages than the chat keeps"):
        with before.all:
            chat = self.world.Chat.load(CHECKOUT_CHAT)
            for _ in range(chat.kept_messages + 1):
                chat.send(kind="refresh", text="practices")
                for taken in self.world.data_of(chat.check_in(is_busy=False)):
                    chat.confirm(message=taken["message"], is_shown=True)
                    chat.finish(message=taken["message"])
            chat.check_in(is_busy=False)

        with it("should still read not sent"):
            expect([comment.state for comment in _comments(self.world).comments]).to(equal(["not_sent"]))


# The guidance panel shows how many of the session's comments are not sent and how many the chat has processed, as
# FileComments answers them (card 992fec96083f), so no page counts them by itself.
with description("the comments of a session counted for the guidance panel") as self:
    with before.all:
        self.world = DomainTier().open()
        seed_comment_shown_in_chat(self.world)
        seed_file_comments(self.world, LINE_30_COMMENT)
        self.world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        self.counted = _comments(self.world).show()

    with after.all:
        DomainTier().close(self.world)

    with it("should count the comment not sent yet"):
        expect(self.counted.not_sent_count).to(equal(1))

    with it("should count the comment the chat has processed"):
        expect(self.counted.processed_count).to(equal(1))
