"""Comment On Any Window: the shared scenarios the Python tiers replay.

Scenarios: story_tests/review-generated-work-in-file-viewer/review-files-in-files-app/review_files_in_files_app_story.test.md.
Realizations: .context/review-work-in-board-files-scenario-realization.md, written for the board's files
panel when these scenarios lived there; the session operations they name are the ones the Files app calls.
Map: .context/story-map.md, (E) Review Generated Work In File Viewer. Moved here from
space/kanban/review-files-in-viewer.story.shared.py on 2026-11-14, when the Files app became the one place files are viewed.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`, `world.Chat`), so the domain spec
and the cdd tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the Files app's own specs (`harness/files_app/app/files/*.spec.ts`), not here, because only the page shows them: the source
view drawing Python, a comment marker beside a line, opening a comment from its marker, a toast, the practice toggles,
and the page showing a file again once its comment is processed. The Thens below check what the session answers for
each: the file's text and language, the comments and their state, and the chat's queue.
"""

from __future__ import annotations


from expects import contain, equal, expect

from space.kanban.session_board_examples import (
    CHECKOUT_CHAT,
    CHECKOUT_FLOW_IN_SRC_CHECKOUT,
    EDITED_LINE_14,
    EMPTY_CART_COMMENT,
    EMPTY_CART_FILL,
    LINE_30_COMMENT,
    LINE_40_COMMENT,
    ORDER_FILE,
    ORDER_TEXT,
    PLACE_LINES,
    seed_checkout_flow,
    seed_comment_shown_in_chat,
    seed_connected_chat,
    seed_file_comments,
)
from space.kanban.story_test import SharedStories, expect_refused, refusal_of
from harness.chat.chat import ChatNotConnectedError

shared_stories = SharedStories("Comment On Any Window")

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Interaction: the words a person changes a comment to.
EDITED_COMMENT = "say which cart is empty and why"


def states_on_order(world) -> dict[str, str]:
    return {held["anchor"]: held["state"] for held in world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.on(path=ORDER_FILE))}


def queued_fills(world) -> list[str]:
    """The fills sent to checkout-chat, oldest first."""
    newest_first = world.data_of(world.Chat.load(CHECKOUT_CHAT).messages())
    return [message["text"] for message in reversed(newest_first) if message["kind"] == "fill"]


# --- Toggle Practice In Files App ---------------------------------------------------------------------------------


ADDED_LINES = ("            # a cart needs one item", "            # to be placed")


def changes_on_order(world) -> list[tuple[str, int, int, list[str]]]:
    """The changes the viewer marks on order.py: each one's kind, its lines, and the lines it removed."""
    opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE))
    return [(change["kind"], change["range"]["start_line"], change["range"]["end_line"], change["removed"]) for change in opened["changes"]]


def chat_turn_writes(world, text: str) -> None:
    """The chat's turn writes order.py as text; the comment it worked on is processed once the turn ends."""
    world.project.seed_file(ORDER_FILE, text)


@shared_stories.scenario("Add Comment To Node Or Edge In Any Window", "Mark a comment beside the selection's first line")  # id:st-fpcp4a id:sc-aypwm2
def _(s):
    @s.given("the viewer shows order.py of checkout-flow")
    def _(world):
        seed_checkout_flow(world)

    @s.and_("the Person has selected lines 12 to 14")
    def _(world):
        world.selection = EMPTY_CART_COMMENT

    @s.when("the Person adds the file comment an empty cart should say which cart and why to the selection")
    def _(world):
        selection = world.selection
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.add(path=selection.path, start_line=selection.start_line, end_line=selection.end_line, text=selection.text)

    @s.then("a comment marker shows beside line 12, not sent")
    def _(world):
        expect(states_on_order(world)).to(equal({EMPTY_CART_COMMENT.anchor: "not_sent"}))

    @s.and_("checkout-flow's file comments hold order.py:L12-L14 with that comment")
    def _(world):
        held = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.on(path=ORDER_FILE))[0]
        expect((held["range"]["start_line"], held["range"]["end_line"], held["range"]["content"], held["text"])).to(equal((12, 14, EMPTY_CART_COMMENT.selected_text, EMPTY_CART_COMMENT.text)))


@shared_stories.scenario("Edit And Delete Comment On Node Or Edge", "Open a file comment from its marker")  # id:st-filwwe id:sc-a670is
def _(s):
    @s.given("checkout-flow's file comments hold order.py:L12-L14, an empty cart should say which cart and why")
    def _(world):
        seed_checkout_flow(world)
        seed_file_comments(world, EMPTY_CART_COMMENT)

    @s.when("the Person opens the comment at the marker beside line 12")
    def _(world):
        world.opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.on(path=ORDER_FILE))

    @s.then("the viewer shows an empty cart should say which cart and why under lines 12 to 14")
    def _(world):
        expect([(held["range"]["start_line"], held["range"]["end_line"], held["text"]) for held in world.opened]).to(equal([(12, 14, EMPTY_CART_COMMENT.text)]))


@shared_stories.scenario("Edit And Delete Comment On Node Or Edge", "Edit a file comment")  # id:st-filwwe id:sc-70lm3t
def _(s):
    @s.given("checkout-flow's file comments hold order.py:L12-L14, an empty cart should say which cart and why, not sent")
    def _(world):
        seed_checkout_flow(world)
        seed_file_comments(world, EMPTY_CART_COMMENT)

    @s.when("the Person edits that comment to read say which cart is empty and why")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.edit(anchor=EMPTY_CART_COMMENT.anchor, text=EDITED_COMMENT)

    @s.then("checkout-flow's file comments hold order.py:L12-L14 reading say which cart is empty and why, not sent")
    def _(world):
        held = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.on(path=ORDER_FILE))
        expect([(comment["anchor"], comment["text"], comment["state"]) for comment in held]).to(equal([(EMPTY_CART_COMMENT.anchor, EDITED_COMMENT, "not_sent")]))


@shared_stories.scenario("Edit And Delete Comment On Node Or Edge", "Delete a file comment")  # id:st-filwwe id:sc-snaaj7
def _(s):
    @s.given("checkout-flow's file comments hold order.py:L12-L14, not sent")
    def _(world):
        seed_checkout_flow(world)
        seed_file_comments(world, EMPTY_CART_COMMENT)

    @s.when("the Person deletes that comment")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.remove(anchor=EMPTY_CART_COMMENT.anchor)

    @s.then("checkout-flow's file comments no longer hold order.py:L12-L14")
    def _(world):
        expect(states_on_order(world)).to(equal({}))


@shared_stories.scenario("Add Comment To Node Or Edge In Any Window", "Keep file comments when the page reloads")  # id:st-fpcp4a id:sc-edbzm9
def _(s):
    @s.given("checkout-flow's file comments hold order.py:L12-L14")
    def _(world):
        seed_checkout_flow(world)
        seed_file_comments(world, EMPTY_CART_COMMENT)

    @s.when("the Person views order.py again after the board reloads")
    def _(world):
        # A reload reads the session again from its folder.
        world.reloaded = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.on(path=ORDER_FILE))

    @s.then("the comment marker still shows beside line 12")
    def _(world):
        expect([held["anchor"] for held in world.reloaded]).to(equal([EMPTY_CART_COMMENT.anchor]))


# --- Send File Comments To Chat -----------------------------------------------------------------------------------


@shared_stories.scenario("Send Comments To Chat As Draft", "Add a comment to the chat's queue")  # id:st-f36j3p id:sc-90azje
def _(s):
    @s.given("ticket checkout-flow is assigned the chat checkout-chat, which has checked in")
    def _(world):
        seed_checkout_flow(world)
        seed_connected_chat(world)

    @s.and_("checkout-flow's file comments hold order.py:L12-L14, an empty cart should say which cart and why, not sent")
    def _(world):
        seed_file_comments(world, EMPTY_CART_COMMENT)

    @s.when("the Person sends that comment to the chat")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.send(anchor=EMPTY_CART_COMMENT.anchor, chat=CHECKOUT_CHAT)

    @s.then("the checkout-chat queue holds a fill that reads")
    def _(world):
        expect(queued_fills(world)).to(equal([EMPTY_CART_FILL]))

    @s.and_("the comment marker beside line 12 shows the comment as sent")
    def _(world):
        expect(states_on_order(world)).to(equal({EMPTY_CART_COMMENT.anchor: "sent"}))


@shared_stories.scenario("Send Comments To Chat As Draft", "Send every open comment at once")  # id:st-f36j3p id:sc-ztkakv
def _(s):
    @s.given("ticket checkout-flow is assigned the chat checkout-chat, which has checked in")
    def _(world):
        seed_checkout_flow(world)
        seed_connected_chat(world)

    @s.and_("checkout-flow's file comments hold order.py:L12-L14 and order.py:L30-L31, both not sent")
    def _(world):
        seed_file_comments(world, EMPTY_CART_COMMENT, LINE_30_COMMENT)

    @s.and_("order.py:L40-L41 already sent")
    def _(world):
        seed_file_comments(world, LINE_40_COMMENT, sent_to=CHECKOUT_CHAT)

    @s.when("the Person sends checkout-flow's open file comments to the chat")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.send_open(chat=CHECKOUT_CHAT)

    @s.then("the checkout-chat queue holds one fill naming order.py:12-14 and order.py:30-31, each with its lines and comment")
    def _(world):
        latest = queued_fills(world)[-1]
        expect(latest).to(contain(f"{ORDER_FILE}:12-14: {EMPTY_CART_COMMENT.text}"))
        expect(latest).to(contain(f"{ORDER_FILE}:30-31: {LINE_30_COMMENT.text}"))

    @s.and_("the markers beside lines 12 and 30 show their comments as sent")
    def _(world):
        states = states_on_order(world)
        expect((states[EMPTY_CART_COMMENT.anchor], states[LINE_30_COMMENT.anchor])).to(equal(("sent", "sent")))

    @s.but_("order.py:L40-L41 is not sent again")
    def _(world):
        expect([fill for fill in queued_fills(world) if LINE_40_COMMENT.text in fill]).to(equal([queued_fills(world)[0]]))


@shared_stories.scenario("Send Comments To Chat As Draft", "Keep the comment unsent when the chat is not connected")  # id:st-f36j3p id:sc-jcqvch
def _(s):
    @s.given("ticket checkout-flow is assigned the chat checkout-chat")
    def _(world):
        seed_checkout_flow(world)
        world.Ticket.load(CHECKOUT_FLOW.name).assign_chat(chat=CHECKOUT_CHAT)

    @s.and_("checkout-flow's file comments hold order.py:L12-L14, not sent")
    def _(world):
        seed_file_comments(world, EMPTY_CART_COMMENT)

    @s.but_("checkout-chat has not checked in")
    def _(world):
        # A chat checks in only from its own mod; this scenario's chat never did.
        pass

    @s.when("the Person sends the comment order.py:L12-L14 to the chat")
    def _(world):
        world.refusal = refusal_of(lambda: world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.send(anchor=EMPTY_CART_COMMENT.anchor, chat=CHECKOUT_CHAT))

    @s.then("a toast says chat 'checkout-chat' is not connected: is the cdd-board mod loaded in it?")
    def _(world):
        expect_refused(world.refusal, ChatNotConnectedError, "chat 'checkout-chat' is not connected: is the cdd-board mod loaded in it?")

    @s.and_("the comment marker beside line 12 shows the comment as not sent")
    def _(world):
        expect(states_on_order(world)).to(equal({EMPTY_CART_COMMENT.anchor: "not_sent"}))


# --- Mark File Comment Processed ----------------------------------------------------------------------------------


@shared_stories.scenario("Mark Comment Processed", "Mark a comment processed once the chat has worked on it")  # id:st-wrldrn id:sc-cusfz2
def _(s):
    @s.given("checkout-flow's file comment order.py:L12-L14 is sent, as a message to checkout-chat")
    def _(world):
        seed_comment_shown_in_chat(world)

    @s.and_("checkout-chat has shown that message and its turn is working on it")
    def _(world):
        # Seeded with the comment: the chat took the fill, showed it, and checked in busy.
        pass

    @s.when("checkout-chat's turn ends")
    def _(world):
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)

    @s.then("checkout-flow's file comments show order.py:L12-L14 as processed")
    def _(world):
        expect(states_on_order(world)).to(equal({EMPTY_CART_COMMENT.anchor: "processed"}))


@shared_stories.scenario("Mark Comment Processed", "Keep a comment sent while the chat still works on it")  # id:st-wrldrn id:sc-b6866b
def _(s):
    @s.given("checkout-flow's file comment order.py:L12-L14 is sent, as a message to checkout-chat")
    def _(world):
        seed_comment_shown_in_chat(world)

    @s.but_("checkout-chat's turn has not ended")
    def _(world):
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=True)

    @s.when("the Person views order.py")
    def _(world):
        world.states = states_on_order(world)

    @s.then("the comment marker beside line 12 shows the comment as sent")
    def _(world):
        expect(world.states).to(equal({EMPTY_CART_COMMENT.anchor: "sent"}))


# --- Show Changed File In Viewer ----------------------------------------------------------------------------------


@shared_stories.scenario("Show Changed File After Comment", "Show the agent's change to the open file")  # id:st-atlvbw id:sc-axfaq3
def _(s):
    @s.given("the viewer shows order.py of checkout-flow, read-only")
    def _(world):
        seed_comment_shown_in_chat(world)

    @s.and_('the chat\'s turn changed line 14 of order.py to raise EmptyCartError(cart.id, "a cart needs one item to be placed")')
    def _(world):
        world.project.seed_file(ORDER_FILE, ORDER_TEXT.replace(PLACE_LINES[2], EDITED_LINE_14))

    @s.when("the file comment order.py:L12-L14 is marked processed")
    def _(world):
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        world.opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=ORDER_FILE))

    @s.then('the viewer shows line 14 as raise EmptyCartError(cart.id, "a cart needs one item to be placed")')
    def _(world):
        expect(world.opened["text"].splitlines()[13]).to(equal(EDITED_LINE_14))

    @s.and_("the comment marker still shows beside line 12, processed")
    def _(world):
        expect(states_on_order(world)).to(equal({EMPTY_CART_COMMENT.anchor: "processed"}))


# --- Show AI Changes As Diff --------------------------------------------------------------------------------------

@shared_stories.scenario("Show AI Changes As Diff", "Mark the line the chat changed, with the line it replaced")  # id:st-rcbyo1 id:sc-xh0618
def _(s):
    @s.given("checkout-flow's file comment order.py:L12-L14 was sent while line 14 read raise EmptyCartError(cart.id)")
    def _(world):
        seed_comment_shown_in_chat(world)

    @s.and_('the chat\'s turn changed line 14 to raise EmptyCartError(cart.id, "a cart needs one item to be placed")')
    def _(world):
        chat_turn_writes(world, ORDER_TEXT.replace(PLACE_LINES[2], EDITED_LINE_14))

    @s.when("the file comment order.py:L12-L14 is marked processed")
    def _(world):
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)

    @s.then("the viewer marks line 14 as changed by the chat")
    def _(world):
        expect([change[:3] for change in changes_on_order(world)]).to(equal([("changed", 14, 14)]))

    @s.and_("shows the line it replaced, raise EmptyCartError(cart.id), as removed above it")
    def _(world):
        expect(changes_on_order(world)[0][3]).to(equal([PLACE_LINES[2]]))


@shared_stories.scenario("Show AI Changes As Diff", "Mark the lines the chat added")  # id:st-rcbyo1 id:sc-vhe43i
def _(s):
    @s.given("checkout-flow's file comment order.py:L12-L14 was sent")
    def _(world):
        seed_comment_shown_in_chat(world)

    @s.and_("the chat's turn added two lines after line 14")
    def _(world):
        chat_turn_writes(world, ORDER_TEXT.replace(f"{PLACE_LINES[2]}\n", "".join(f"{line}\n" for line in (PLACE_LINES[2], *ADDED_LINES))))

    @s.when("the file comment order.py:L12-L14 is marked processed")
    def _(world):
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)

    @s.then("the viewer marks lines 15 and 16 as added by the chat")
    def _(world):
        expect(changes_on_order(world)).to(equal([("added", 15, 16, [])]))

    @s.but_("marks no line before them as changed")
    def _(world):
        expect([change for change in changes_on_order(world) if change[1] < 15]).to(equal([]))


@shared_stories.scenario("Show AI Changes As Diff", "Mark nothing when the chat left the file as it was")  # id:st-rcbyo1 id:sc-qlsqxj
def _(s):
    @s.given("checkout-flow's file comment order.py:L12-L14 was sent")
    def _(world):
        seed_comment_shown_in_chat(world)

    @s.and_("the chat's turn changed no line of order.py")
    def _(world):
        # The turn ends without writing order.py.
        pass

    @s.when("the file comment order.py:L12-L14 is marked processed")
    def _(world):
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)

    @s.then("the viewer marks no line of order.py as changed")
    def _(world):
        expect(changes_on_order(world)).to(equal([]))


@shared_stories.scenario("Show AI Changes As Diff", "Stop marking the changes once the processed comment is cleared")  # id:st-rcbyo1 id:sc-kvbeda
def _(s):
    @s.given("the viewer marks line 14 of order.py as changed by the chat for the processed comment order.py:L12-L14")
    def _(world):
        seed_comment_shown_in_chat(world)
        chat_turn_writes(world, ORDER_TEXT.replace(PLACE_LINES[2], EDITED_LINE_14))
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)

    @s.when("the Person clears checkout-flow's processed file comments")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.clear_processed()

    @s.then("the viewer marks no line of order.py as changed")
    def _(world):
        expect(changes_on_order(world)).to(equal([]))

    @s.and_('line 14 still reads raise EmptyCartError(cart.id, "a cart needs one item to be placed")')
    def _(world):
        expect((world.project.root / ORDER_FILE).read_text(encoding="utf-8").splitlines()[13]).to(equal(EDITED_LINE_14))


# --- Clear Processed File Comments --------------------------------------------------------------------------------


@shared_stories.scenario("Clear Processed Comments", "Clear the processed comments, keeping the rest")  # id:st-y2fzxj id:sc-ah1pga
def _(s):
    @s.given("checkout-flow's file comments hold order.py:L12-L14 processed, order.py:L30-L31 sent, and order.py:L40-L41 not sent")
    def _(world):
        seed_comment_shown_in_chat(world)
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        seed_file_comments(world, LINE_30_COMMENT, sent_to=CHECKOUT_CHAT)
        seed_file_comments(world, LINE_40_COMMENT)

    @s.when("the Person clears checkout-flow's processed file comments")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.clear_processed()

    @s.then("the markers beside lines 30 and 40 still show, sent and not sent")
    def _(world):
        expect(states_on_order(world)).to(equal({LINE_30_COMMENT.anchor: "sent", LINE_40_COMMENT.anchor: "not_sent"}))

# --- Add File Or Selection To Chat Context ------------------------------------------------------------------------
