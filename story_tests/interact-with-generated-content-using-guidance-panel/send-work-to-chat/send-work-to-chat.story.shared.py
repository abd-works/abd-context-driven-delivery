"""Send Work To Chat: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md.
Realizations: .context/review-work-in-board-files-scenario-realization.md, written for the board's files
panel when these scenarios lived there; the session operations they name are the ones the Files app calls.
Map: .context/story-map.md, (E) Review Generated Work In File Viewer. Moved here from
space/kanban/review-files-in-viewer.story.shared.py on 2026-11-14, when the Files app became the one place files are viewed.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`, `world.Chat`), so the domain spec
and the cdd tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the guidance page's own specs (`space/guidance_panel/app/shared/files/*.spec.ts`), not here, because only the page shows them: the source
view drawing Python, a comment marker beside a line, opening a comment from its marker, a toast, the practice toggles,
and the page showing a file again once its comment is processed. The Thens below check what the session answers for
each: the file's text and language, the comments and their state, and the chat's queue.
"""

from __future__ import annotations


from expects import equal, expect

from space.kanban.session_board_examples import (
    ORDER_CONTEXT_FILL,
    CHECKOUT_CHAT,
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    ORDER_FILE,
    PLACE_CONTEXT_FILL,
    seed_checkout_flow,
    seed_connected_chat,
)
from space.kanban.story_test import SharedStories, expect_refused, refusal_of
from harness.chat.chat import ChatNotConnectedError

shared_stories = SharedStories("Send Work To Chat")

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Interaction: the words a person changes a comment to.
def queued_fills(world) -> list[str]:
    """The fills sent to checkout-chat, oldest first."""
    newest_first = world.data_of(world.Chat.load(CHECKOUT_CHAT).messages())
    return [message["text"] for message in reversed(newest_first) if message["kind"] == "fill"]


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
