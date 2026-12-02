"""FixSending: the repository's one switch for how a fix or a comment reaches a chat, which the CDD Kanban's Send fixes
directly and the Files app's switch both turn, and which the session's file comments are sent by. The page's own
switch is proved by harness/files_app/app/files/fix-sending.spec.ts, and both apps on their real servers by
story_tests/review-generated-work-in-file-viewer/review-files-in-files-app/comment-in-rendered-view.story.ui_e2e_spec.py."""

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


with description("the repository's Send fixes directly") as self:
    with before.each:
        self.world = DomainTier().open()
        self.sessions = self.world.sessions

    with after.each:
        DomainTier().close(self.world)

    with context("that no one has turned on"):
        with it("should put a fix in the chat's prompt to edit"):
            expect(self.sessions.fix_sending.kind).to(equal("fill"))

    with context("that is turned on in the CDD Kanban"):
        with before.each:
            self.sessions.board_file.parent.mkdir(parents=True, exist_ok=True)
            self.sessions.board_file.write_text(json.dumps({"wip_limits": WIP_LIMITS}), encoding="utf-8")
            self.world.Board.load().set_sends_fixes_directly(sends=True)

        with it("should send a fix straight to the chat"):
            expect(self.sessions.fix_sending.kind).to(equal("command"))

        with it("should keep what else the board's file holds"):
            expect(json.loads(self.sessions.board_file.read_text(encoding="utf-8"))["wip_limits"]).to(equal(WIP_LIMITS))

    with context("that is turned on in the Files app"):
        with before.each:
            FixSending(self.sessions.board_file).set_sends_directly(True)

        with it("should show on the CDD Kanban as turned on"):
            expect(self.world.Board.load().sends_fixes_directly).to(equal(True))

    with context("that a file comment is sent to the chat"):
        with before.each:
            seed_checkout_flow(self.world)
            seed_connected_chat(self.world)
            seed_file_comments(self.world, EMPTY_CART_COMMENT)
            self.comments = self.world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments

        with it("should put the comment in the chat's prompt while the switch is off"):
            self.comments.send(anchor=EMPTY_CART_COMMENT.anchor, chat=CHECKOUT_CHAT)
            expect(_kinds_queued(self.world)).to(equal(["fill"]))

        with it("should send the comment straight to the chat while the switch is on"):
            self.world.Board.load().set_sends_fixes_directly(sends=True)
            self.comments.send(anchor=EMPTY_CART_COMMENT.anchor, chat=CHECKOUT_CHAT)
            expect(_kinds_queued(self.world)).to(equal(["command"]))
