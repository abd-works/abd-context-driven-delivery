"""Send Work To Chat: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/send-work-to-chat/send_work_to_chat_story.test.md.
Realizations: .context/review-work-in-board-files-scenario-realization.md, written for the board's files
panel when these scenarios lived there; the session operations they name are the ones the Files app calls.
Map: .context/story-map.md, (E) Review Generated Work In File Viewer. Moved here from
space/kanban/review-files-in-viewer.story.shared.py on 2026-11-14, when the Files app became the one place files are viewed.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`, `world.Chat`), so the domain spec
and the cdd tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the guidance page's own specs (`panel/apps/guidance_panel/shared/files/*.spec.ts`), not here, because only the page shows them: the source
view drawing Python, a comment marker beside a line, opening a comment from its marker, a toast, the practice toggles,
and the page showing a file again once its comment is processed. The Thens below check what the session answers for
each: the file's text and language, the comments and their state, and the chat's queue.
"""

from __future__ import annotations


import time
from unittest.mock import patch

from expects import be_true, equal, expect

from space.kanban.session_board_examples import (
    ORDER_CONTEXT_FILL,
    CHECKOUT_CHAT,
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    EMPTY_CART_COMMENT,
    ORDER_FILE,
    PLACE_CONTEXT_FILL,
    seed_checkout_flow,
    seed_connected_chat,
)
from space.kanban.story_test import SharedStories, expect_refused, refusal_of
from harness.chat.chat import CHAT_GONE_SECONDS, Chat, ChatNotConnectedError
from space.session.fix_sending import ChatNotChosenRefused

shared_stories = SharedStories("Send Work To Chat")

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Seed: the second chat a person can send to, beside checkout-chat.
BILLING_CHAT = "billing-chat"
# Interaction: the words a person changes a comment to.
def queued_fills(world) -> list[str]:
    """The fills sent to checkout-chat, oldest first."""
    newest_first = world.data_of(world.Chat.load(CHECKOUT_CHAT).messages())
    return [message["text"] for message in reversed(newest_first) if message["kind"] == "fill"]


def messages_of(world, chat: str) -> list[dict]:
    """The messages sent to chat, newest first, each with its kind and text."""
    return world.data_of(world.Chat.load(chat).messages())


def seed_two_chats(world) -> None:
    """Seed: checkout-flow open in the project, and the chats checkout-chat and billing-chat checked in from its
    folder, so either can take a comment."""
    seed_checkout_flow(world)
    world.project.seed_active(CHECKOUT_FLOW)
    world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False, folder=str(world.project.root))
    world.Chat.load(BILLING_CHAT).check_in(is_busy=False, folder=str(world.project.root))


def comment_sent_from_content_viewer(world) -> None:
    """The Content Viewer comments on order.py lines 12 to 14 for the chat chosen for messages, as it reads it from
    FixSending, and sends that comment."""
    chosen = world.FixSending.load().chosen_chat.id
    world.Comments.load(chosen).add(practice="", path=EMPTY_CART_COMMENT.path, start_line=EMPTY_CART_COMMENT.start_line, end_line=EMPTY_CART_COMMENT.end_line, text=EMPTY_CART_COMMENT.text)
    world.Comment.load(chosen, EMPTY_CART_COMMENT.anchor).send()


def comment_texts_of(world, chat: str) -> list[str]:
    return [message["text"] for message in messages_of(world, chat) if EMPTY_CART_COMMENT.text in message["text"]]


# --- Choose Chat For Messages ------------------------------------------------------------------------------------


@shared_stories.scenario("Choose Chat For Messages", "Send every window's messages to the chat chosen")
def _(s):
    @s.given("the chats checkout-chat and billing-chat have checked in")
    def _(world):
        seed_two_chats(world)

    @s.and_("the guidance panel was opened from checkout-chat")
    def _(world):
        world.FixSending.load().open_from(chat=CHECKOUT_CHAT)

    @s.when("the Person chooses billing-chat for messages in the guidance panel")
    def _(world):
        world.FixSending.load().choose_chat(chat=BILLING_CHAT)

    @s.then("the guidance panel shows billing-chat as the chat chosen")
    def _(world):
        expect(world.FixSending.load().chat.id).to(equal(BILLING_CHAT))

    @s.when("the Person sends a comment on order.py lines 12 to 14 from the Content Viewer")
    def _(world):
        comment_sent_from_content_viewer(world)

    @s.then("billing-chat's queue holds the comment")
    def _(world):
        expect(len(comment_texts_of(world, BILLING_CHAT))).to(equal(1))

    @s.but_("checkout-chat's queue does not")
    def _(world):
        expect(comment_texts_of(world, CHECKOUT_CHAT)).to(equal([]))


@shared_stories.scenario("Choose Chat For Messages", "Choose the chat that opened the page until the Person chooses another")
def _(s):
    @s.given("the chats checkout-chat and billing-chat have checked in")
    def _(world):
        seed_two_chats(world)

    @s.but_("no chat was chosen for messages")
    def _(world):
        # The board's file of a new project holds no chat chosen.
        pass

    @s.when("the Person opens the guidance panel from checkout-chat")
    def _(world):
        world.FixSending.load().open_from(chat=CHECKOUT_CHAT)

    @s.then("the guidance panel shows checkout-chat as the chat chosen")
    def _(world):
        expect(world.FixSending.load().chat.id).to(equal(CHECKOUT_CHAT))


@shared_stories.scenario("Choose Chat For Messages", "Hold the chat chosen in every open window")
def _(s):
    @s.given("two guidance pages are open on the repo abd-cdd, with *checkout-chat* chosen for messages")
    def _(world):
        seed_two_chats(world)
        world.panel = world.FixSending.load()
        world.panel.choose_chat(chat=CHECKOUT_CHAT)
        # The second page holds its own FixSending, read as it opened, before the first page's choice.
        world.second_page = world.FixSending.load()
        world.second_page_before = world.second_page.show().chat.id

    @s.when("the Person chooses *billing-chat* for messages in the first page's guidance panel")
    def _(world):
        world.panel.choose_chat(chat=BILLING_CHAT)

    @s.then("within a second, with no press on the second page, its guidance panel's chat picker shows *billing-chat*")
    def _(world):
        # The second page's FixSending, loaded before the choice, answers the first page's choice on its next show: it
        # keeps no copy of the repository's fix-sending file.
        expect([world.second_page_before, world.second_page.show().chat.id]).to(equal([CHECKOUT_CHAT, BILLING_CHAT]))


@shared_stories.scenario("Choose Chat For Messages", "Mark a chat that is running a turn")
def _(s):
    @s.given("billing-chat has checked in and is running a turn")
    def _(world):
        world.Chat.load(BILLING_CHAT).check_in(is_busy=True)

    @s.when("the Person opens the chat picker in the guidance panel")
    def _(world):
        world.picker = world.FixSending.load().chats

    @s.then("the picker lists billing-chat (busy)")
    def _(world):
        expect([chat.is_busy for chat in world.picker if chat.id == BILLING_CHAT]).to(equal([True]))


@shared_stories.scenario("Choose Chat For Messages", "Say no chat is connected")
def _(s):
    @s.given("no chat has checked in")
    def _(world):
        # A scenario's chats folder starts empty.
        pass

    @s.when("the Person opens the chat picker in the guidance panel")
    def _(world):
        world.picker = world.FixSending.load()

    @s.then("the guidance panel says No chat connected: load the cdd-board mod in a chat to send commands")
    def _(world):
        # The words are the page's (fix-sending-view.spec.ts); the panel says them while FixSending offers no chat.
        expect([world.picker.chats, world.picker.chat]).to(equal([[], None]))


@shared_stories.scenario("Choose Chat For Messages", "Choose a chat again when it reconnects")
def _(s):
    @s.given("billing-chat is chosen for messages")
    def _(world):
        seed_two_chats(world)
        world.FixSending.load().choose_chat(chat=BILLING_CHAT)

    @s.but_("billing-chat has stopped checking in")
    def _(world):
        # Its last check-in is older than a chat may go without checking in.
        long_ago = time.time() - CHAT_GONE_SECONDS - 1
        with patch.object(Chat, "clock", staticmethod(lambda: long_ago)):
            world.Chat.load(BILLING_CHAT).check_in(is_busy=False)

    @s.when("the Person sends a comment on order.py lines 12 to 14 from the Content Viewer")
    def _(world):
        world.refusal = refusal_of(lambda: comment_sent_from_content_viewer(world))

    @s.then("nothing is sent, and the guidance panel says Pick the chat to send to in the chat list first.")
    def _(world):
        expect_refused(world.refusal, ChatNotChosenRefused, "Pick the chat to send to in the chat list first.")
        expect(messages_of(world, BILLING_CHAT) + messages_of(world, CHECKOUT_CHAT)).to(equal([]))

    @s.when("billing-chat checks in again")
    def _(world):
        world.Chat.load(BILLING_CHAT).check_in(is_busy=False)

    @s.then("the guidance panel shows billing-chat as the chat chosen")
    def _(world):
        expect(world.FixSending.load().chat.id).to(equal(BILLING_CHAT))


# --- Send To Chat Directly Or To Prompt First ---------------------------------------------------------------------


@shared_stories.scenario("Send To Chat Directly Or To Prompt First", "Turn the switch once for every window")
def _(s):
    @s.given("the guidance panel and the Content Viewer are open, and a second guidance page is open on the same repo, with Send directly off")
    def _(world):
        seed_two_chats(world)
        world.FixSending.load().open_from(chat=CHECKOUT_CHAT)

    @s.when("the Person turns Send directly on in the guidance panel")
    def _(world):
        world.FixSending.load().send_directly(is_on=True)

    @s.then("the second guidance page's Send directly switch shows on")
    def _(world):
        expect(world.FixSending.load().sends_directly).to(be_true)

    @s.and_("a comment sent from the Content Viewer goes straight to the chat chosen")
    def _(world):
        comment_sent_from_content_viewer(world)
        expect([message["kind"] for message in messages_of(world, CHECKOUT_CHAT)]).to(equal(["command"]))

    @s.when("the Person reloads the guidance page")
    def _(world):
        world.reloaded = world.FixSending.load()

    @s.then("the guidance panel's Send directly switch shows on")
    def _(world):
        expect(world.reloaded.sends_directly).to(be_true)


# --- Toggle Practice In Files App ---------------------------------------------------------------------------------


@shared_stories.scenario("Add File Or Selection To Chat Context", "Add a file to the chat's context")
def _(s):
    @s.given("ticket checkout-flow is assigned the chat checkout-chat, which has checked in")
    def _(world):
        seed_checkout_flow(world)
        seed_connected_chat(world)

    @s.when("the Person adds order.py to the chat's context")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.add_to_chat_context(chat=CHECKOUT_CHAT, path=ORDER_FILE)

    @s.then("the checkout-chat queue holds a fill that reads @src/checkout/order.py, to go with the person's next prompt")
    def _(world):
        expect(queued_fills(world)).to(equal([ORDER_CONTEXT_FILL]))


@shared_stories.scenario("Add File Or Selection To Chat Context", "Add selected lines to the chat's context")
def _(s):
    @s.given("ticket checkout-flow is assigned the chat checkout-chat, which has checked in")
    def _(world):
        seed_checkout_flow(world)
        seed_connected_chat(world)

    @s.when("the Person adds lines 12 to 14 of order.py to the chat's context")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.add_to_chat_context(chat=CHECKOUT_CHAT, path=ORDER_FILE, start_line=12, end_line=14)

    @s.then("the checkout-chat queue holds a fill naming order.py:12-14, each line marked with its number")
    def _(world):
        expect(queued_fills(world)).to(equal([PLACE_CONTEXT_FILL]))


@shared_stories.scenario("Add File Or Selection To Chat Context", "Say so when the chat is not connected")
def _(s):
    @s.given("ticket checkout-flow is assigned the chat checkout-chat")
    def _(world):
        seed_checkout_flow(world)
        world.Ticket.load(CHECKOUT_FLOW.name).assign_chat(chat=CHECKOUT_CHAT)

    @s.but_("checkout-chat has not checked in")
    def _(world):
        # A chat checks in only from its own mod; this scenario's chat never did.
        pass

    @s.when("the Person adds order.py to the chat's context")
    def _(world):
        world.refusal = refusal_of(lambda: world.Ticket.load(CHECKOUT_FLOW.name).session.add_to_chat_context(chat=CHECKOUT_CHAT, path=ORDER_FILE))

    @s.then("a toast says *chat 'checkout-chat' is not connected: it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it*")
    def _(world):
        expect_refused(world.refusal, ChatNotConnectedError, "chat 'checkout-chat' is not connected: it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it")
