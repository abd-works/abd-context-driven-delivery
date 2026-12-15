"""FixSending: the repository's one switch for how a fix or a comment reaches a chat, which the CDD Kanban's Send fixes
directly and the Files app's switch both turn, and which the session's file comments are sent by. The page's own
switch is proved by space/guidance_panel/app/shared/files/fix-sending.spec.ts, and both apps on their real servers by
story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-stage-and-fidelity/show-only-chosen-stages-and-fidelities-in-every-open-ui/comment-in-rendered-view.story.ui_e2e_spec.py."""

import json

from expects import equal, expect
from mamba import after, before, context, description, it

from space.kanban.session_board_examples import CHECKOUT_CHAT, CHECKOUT_FLOW_IN_SRC_CHECKOUT, EMPTY_CART_COMMENT, seed_checkout_flow, seed_connected_chat, seed_file_comments
from space.kanban.session_board_tiers import DomainTier
from space.session.fix_sending import FixSending

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Seed: what the board's file already keeps beside the switch, a stage's WIP limit.
WIP_LIMITS = {"implementation": 2}


def _kinds_queued(world) -> list[str]:
    return [message["kind"] for message in world.data_of(world.Chat.load(CHECKOUT_CHAT).messages())]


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
            self.world.Board.load().set_sends_fixes_directly(sends=True)

        with after.all:
            DomainTier().close(self.world)

        with it("should send a fix straight to the chat"):
            expect(self.world.sessions.fix_sending.kind).to(equal("command"))

        with it("should keep what else the board's file holds"):
            expect(json.loads(self.world.sessions.board_file.read_text(encoding="utf-8"))["wip_limits"]).to(equal(WIP_LIMITS))

    with context("that is turned on in the Files app"):
        with before.all:
            self.world = DomainTier().open()
            FixSending(self.world.sessions.board_file).set_sends_directly(True)

        with after.all:
            DomainTier().close(self.world)

        with it("should show on the CDD Kanban as turned on"):
            expect(self.world.Board.load().sends_fixes_directly).to(equal(True))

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
            self.world.Board.load().set_sends_fixes_directly(sends=True)
            self.kinds = _comment_sent(self.world)

        with after.all:
            DomainTier().close(self.world)

        with it("should send the comment straight to the chat"):
            expect(self.kinds).to(equal(["command"]))
