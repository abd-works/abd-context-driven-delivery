"""Comment On Any Window: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md.
Realizations: .context/review-work-in-board-files-scenario-realization.md, written for the board's files
panel when these scenarios lived there; the session operations they name are the ones the Files app calls.
Map: .context/story-map.md, (E) Review Generated Work In File Viewer. Moved here from
space/kanban/review-files-in-viewer.story.shared.py on 2026-11-14, when the Files app became the one place files are viewed.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`, `world.Chat`), so the domain spec
and the cdd tools spec replay the same steps. A file is named from the project, as the Files app names it.

Covered by the guidance page's own specs (`panel/apps/guidance_panel/shared/files/*.spec.ts`), not here, because only the page shows them: the source
view drawing Python, a comment marker beside a line, opening a comment from its marker, a toast, the practice toggles,
the page showing a file again once its comment is processed, a node with no path taking no comment, and how often
the page asks for the comments while one is sent (Mark Comment Processed's asking scenarios, in the page-tier story
tests beside each story). The Thens below check what the session answers for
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
from space.session.files.file_comments import NoNodeAtPathError

shared_stories = SharedStories("Comment On Any Window")

CHECKOUT_FLOW = CHECKOUT_FLOW_IN_SRC_CHECKOUT
# Interaction: the words a person changes a comment to.
EDITED_COMMENT = "say which cart is empty and why"


# Interaction: a comment on a node of the knowledge graph, kept on the node's path, as the Knowledge Graph pane adds it.
ADD_BOOK_TO_CART = "sell-books/fill-cart/add-book-to-cart"
REMOVE_BOOK_FROM_CART = "sell-books/fill-cart/remove-book-from-cart"
SPLIT_BY_PAYMENT = "split this by payment"
# checkout-flow's story map, in the folder it works in, holding the story every pane draws as Add Book To Cart.
SELL_BOOKS_STORY_MAP_FILE = "src/checkout/.context/story-map.md"
SELL_BOOKS_STORY_MAP = "# Sell Books\n\n## Fill Cart\n\n- Add Book To Cart\n"


def seed_add_book_to_cart(world) -> None:
    """Seed: checkout-flow's story map holding the story Add Book To Cart, at sell-books/fill-cart/add-book-to-cart."""
    world.project.seed_file(SELL_BOOKS_STORY_MAP_FILE, SELL_BOOKS_STORY_MAP)


def comment_on_add_book_to_cart(world) -> None:
    """The Person's comment split this by payment on the story Add Book To Cart, as any pane adds it on a node."""
    world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.add_on_node(practice="stories", path=ADD_BOOK_TO_CART, text=SPLIT_BY_PAYMENT)


def node_comment_states(world) -> dict[str, str]:
    """The state of each comment on a node, by the node's path, as every pane marks the node with it."""
    shown = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.show())
    return {held["anchor"]: held["state"] for held in shown["subject_comments"]}


def comments_not_sent(world) -> int:
    """How many of the session's comments, on lines and on nodes, are not sent, as the guidance panel counts them."""
    shown = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.show())
    return sum(1 for held in [*shown["comments"], *shown["subject_comments"]] if held["state"] == "not_sent")


def chat_works_and_ends_its_turn(world) -> None:
    """checkout-chat takes what was sent to it, shows it, works on it in a turn and ends that turn, so it is processed."""
    chat = world.Chat.load(CHECKOUT_CHAT)
    taken = world.data_of(chat.check_in(is_busy=False))
    chat.confirm(message=taken[0]["message"], is_shown=True)
    chat.check_in(is_busy=True)
    chat.check_in(is_busy=False)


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


@shared_stories.scenario("Add Comment To Node Or Edge In Any Window", "Mark a comment beside the selection's first line")
def _(s):
    @s.given("the viewer shows order.py of checkout-flow")
    def _(world):
        seed_checkout_flow(world)

    @s.and_("the Person has selected lines 12 to 14")
    def _(world):
        world.selection = EMPTY_CART_COMMENT

    @s.when("the Person adds the file comment *an empty cart should say which cart and why* to the selection")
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


@shared_stories.scenario("Edit And Delete Comment On Node Or Edge", "Open a file comment from its marker")
def _(s):
    @s.given("checkout-flow's file comments hold order.py:L12-L14, an empty cart should say which cart and why")
    def _(world):
        seed_checkout_flow(world)
        seed_file_comments(world, EMPTY_CART_COMMENT)

    @s.when("the Person opens the comment at the marker beside line 12")
    def _(world):
        world.opened = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.on(path=ORDER_FILE))

    @s.then("the Files app shows *an empty cart should say which cart and why* under lines 12 to 14, with its state")
    def _(world):
        expect([(held["range"]["start_line"], held["range"]["end_line"], held["text"]) for held in world.opened]).to(equal([(12, 14, EMPTY_CART_COMMENT.text)]))


@shared_stories.scenario("Edit And Delete Comment On Node Or Edge", "Edit a file comment")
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


@shared_stories.scenario("Edit And Delete Comment On Node Or Edge", "Delete a file comment")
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


@shared_stories.scenario("Edit And Delete Comment On Node Or Edge", "Open the session's comments in the right panel from the guidance panel's comment count")
def _(s):
    @s.given("checkout-flow's comments hold *order.py:L12-L14*, made in the Content Viewer and not sent, and *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, made in the Knowledge Graph and processed")
    def _(world):
        seed_checkout_flow(world)
        seed_connected_chat(world)
        seed_add_book_to_cart(world)
        comment_on_add_book_to_cart(world)
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.send(anchor=ADD_BOOK_TO_CART, chat=CHECKOUT_CHAT)
        chat_works_and_ends_its_turn(world)
        seed_file_comments(world, EMPTY_CART_COMMENT)

    @s.when("the Person presses the words of the guidance panel's comment count")
    def _(world):
        world.listed = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.show())

    @s.then("the right panel lists checkout-flow's comments, *order.py:L12-L14* not sent and *split this by payment* on *Add Book To Cart* processed, each with what it is on and its state")
    def _(world):
        on_lines = [(held["anchor"], held["text"], held["state"]) for held in world.listed["comments"]]
        on_nodes = [(held["subject"]["about"], held["text"], held["state"]) for held in world.listed["subject_comments"]]
        expect(on_lines).to(equal([(EMPTY_CART_COMMENT.anchor, EMPTY_CART_COMMENT.text, "not_sent")]))
        expect(on_nodes).to(equal([(f"stories Story Add Book To Cart, in {SELL_BOOKS_STORY_MAP_FILE}", SPLIT_BY_PAYMENT, "processed")]))


@shared_stories.scenario("Add Comment To Node Or Edge In Any Window", "Keep file comments when the page reloads")
def _(s):
    @s.given("checkout-flow's file comments hold order.py:L12-L14")
    def _(world):
        seed_checkout_flow(world)
        seed_file_comments(world, EMPTY_CART_COMMENT)

    @s.when("the Person views *order.py* again after the Files app reloads")
    def _(world):
        # A reload reads the session again from its folder.
        world.reloaded = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.on(path=ORDER_FILE))

    @s.then("the comment marker still shows beside line 12")
    def _(world):
        expect([held["anchor"] for held in world.reloaded]).to(equal([EMPTY_CART_COMMENT.anchor]))


@shared_stories.scenario("Add Comment To Node Or Edge In Any Window", "Comment on a node in the Knowledge Graph")
def _(s):
    @s.given("the Knowledge Graph shows the story *Add Book To Cart* of checkout-flow, at *sell-books/fill-cart/add-book-to-cart*")
    def _(world):
        seed_checkout_flow(world)
        seed_add_book_to_cart(world)

    @s.when("the Person adds the comment *split this by payment* to *Add Book To Cart*")
    def _(world):
        comment_on_add_book_to_cart(world)

    @s.then("checkout-flow's comments hold *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, not sent")
    def _(world):
        held = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.about(subject=ADD_BOOK_TO_CART))
        expect([(comment["anchor"], comment["text"], comment["state"]) for comment in held]).to(equal([(ADD_BOOK_TO_CART, SPLIT_BY_PAYMENT, "not_sent")]))

    @s.and_("the Knowledge Graph marks *Add Book To Cart* with *split this by payment*, not sent")
    def _(world):
        expect(node_comment_states(world)).to(equal({ADD_BOOK_TO_CART: "not_sent"}))

    @s.and_("the guidance panel counts 1 comment not sent")
    def _(world):
        expect(comments_not_sent(world)).to(equal(1))


@shared_stories.scenario("Add Comment To Node Or Edge In Any Window", "A comment on a node removed since the pane drew it is refused")
def _(s):
    @s.given("the Knowledge Graph showed the story *Remove Book From Cart* of checkout-flow, at *sell-books/fill-cart/remove-book-from-cart*, and the story has been removed since")
    def _(world):
        # The story map holds Add Book To Cart alone: Remove Book From Cart is no longer on it.
        seed_checkout_flow(world)
        seed_add_book_to_cart(world)

    @s.when("the Person adds the comment *split this by payment* to *Remove Book From Cart*")
    def _(world):
        world.refusal = refusal_of(lambda: world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.add_on_node(practice="stories", path=REMOVE_BOOK_FROM_CART, text=SPLIT_BY_PAYMENT))

    @s.then("the page says *no node of stories is at sell-books/fill-cart/remove-book-from-cart, so the comment was not kept*")
    def _(world):
        expect_refused(world.refusal, NoNodeAtPathError, f"no node of stories is at {REMOVE_BOOK_FROM_CART}, so the comment was not kept")

    @s.and_("checkout-flow's comments hold no comment")
    def _(world):
        expect(node_comment_states(world)).to(equal({}))


# --- Send File Comments To Chat -----------------------------------------------------------------------------------


@shared_stories.scenario("Send Comments To Chat As Draft", "Add a comment to the chat's queue")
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


@shared_stories.scenario("Send Comments To Chat As Draft", "Send every open comment at once")
def _(s):
    @s.given("the Files app was opened from *checkout-chat*, which has checked in")
    def _(world):
        seed_checkout_flow(world)
        seed_connected_chat(world)

    @s.and_("checkout-flow's file comments hold order.py:L12-L14 and order.py:L30-L31, both not sent")
    def _(world):
        seed_file_comments(world, EMPTY_CART_COMMENT, LINE_30_COMMENT)

    @s.and_("order.py:L40-L41 already sent")
    def _(world):
        seed_file_comments(world, LINE_40_COMMENT, sent_to=CHECKOUT_CHAT)

    @s.when("the Person sends checkout-flow's open comments from the guidance panel")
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


@shared_stories.scenario("Send Comments To Chat As Draft", "Keep the comment unsent when the chat is not connected")
def _(s):
    @s.given("the Files app was opened from *checkout-chat*")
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

    @s.then("a toast says *chat 'checkout-chat' is not connected: it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it*")
    def _(world):
        expect_refused(world.refusal, ChatNotConnectedError, "chat 'checkout-chat' is not connected: it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it")

    @s.and_("the comment marker beside line 12 shows the comment as not sent")
    def _(world):
        expect(states_on_order(world)).to(equal({EMPTY_CART_COMMENT.anchor: "not_sent"}))


@shared_stories.scenario("Send Comments To Chat As Draft", "Send the open comments of every pane from the guidance panel")
def _(s):
    @s.given("the guidance panel was opened from *checkout-chat*, which has checked in")
    def _(world):
        seed_checkout_flow(world)
        seed_connected_chat(world)
        seed_add_book_to_cart(world)

    @s.and_("checkout-flow's comments hold *order.py:L12-L14*, made in the Content Viewer, and *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, made in the Knowledge Graph, both not sent")
    def _(world):
        seed_file_comments(world, EMPTY_CART_COMMENT)
        comment_on_add_book_to_cart(world)

    @s.when("the Person sends checkout-flow's open comments from the guidance panel")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.send_open(chat=CHECKOUT_CHAT)

    @s.then("checkout-flow's comments hold *order.py:L12-L14* and the comment on *sell-books/fill-cart/add-book-to-cart* as sent to *checkout-chat*")
    def _(world):
        latest = queued_fills(world)[-1]
        expect(latest).to(contain(f"{ORDER_FILE}:12-14: {EMPTY_CART_COMMENT.text}"))
        expect(latest).to(contain(f"Comment on {ADD_BOOK_TO_CART}: {SPLIT_BY_PAYMENT}"))
        expect(states_on_order(world)).to(equal({EMPTY_CART_COMMENT.anchor: "sent"}))

    @s.and_("the Knowledge Graph marks *Add Book To Cart* with its comment as sent")
    def _(world):
        expect(node_comment_states(world)).to(equal({ADD_BOOK_TO_CART: "sent"}))

    @s.and_("the guidance panel counts no comment not sent")
    def _(world):
        expect(comments_not_sent(world)).to(equal(0))


# --- Mark File Comment Processed ----------------------------------------------------------------------------------


@shared_stories.scenario("Mark Comment Processed", "Mark a comment processed once the chat has worked on it")
def _(s):
    @s.given("checkout-flow's file comment *order.py:L12-L14* is sent, as a message to *checkout-chat*")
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


@shared_stories.scenario("Mark Comment Processed", "Keep a comment sent while the chat still works on it")
def _(s):
    @s.given("checkout-flow's file comment *order.py:L12-L14* is sent, as a message to *checkout-chat*")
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


@shared_stories.scenario("Show Changed File After Comment", "Show the agent's change to the open file")
def _(s):
    @s.given("the Files app shows *order.py* of checkout-flow, read-only")
    def _(world):
        seed_comment_shown_in_chat(world)

    @s.and_('the chat\'s turn changed line 14 of order.py to raise EmptyCartError(cart.id, "a cart needs one item to be placed")')
    def _(world):
        world.project.seed_file(ORDER_FILE, ORDER_TEXT.replace(PLACE_LINES[2], EDITED_LINE_14))

    @s.when("the file comment *order.py:L12-L14* is marked processed")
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

@shared_stories.scenario("Show AI Changes As Diff", "Mark the line the chat changed, with the line it replaced")
def _(s):
    @s.given("checkout-flow's file comment *order.py:L12-L14* was sent while line 14 read *raise EmptyCartError(cart.id)*")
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


@shared_stories.scenario("Show AI Changes As Diff", "Mark the lines the chat added")
def _(s):
    @s.given("checkout-flow's file comment *order.py:L12-L14* was sent")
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


@shared_stories.scenario("Show AI Changes As Diff", "Mark nothing when the chat left the file as it was")
def _(s):
    @s.given("checkout-flow's file comment *order.py:L12-L14* was sent")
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


@shared_stories.scenario("Show AI Changes As Diff", "Stop marking the changes once the processed comment is cleared")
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


@shared_stories.scenario("Clear Processed Comments", "Clear the processed comments, keeping the rest")
def _(s):
    @s.given("checkout-flow's file comments hold order.py:L12-L14 processed, order.py:L30-L31 sent, and order.py:L40-L41 not sent")
    def _(world):
        seed_comment_shown_in_chat(world)
        world.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        seed_file_comments(world, LINE_30_COMMENT, sent_to=CHECKOUT_CHAT)
        seed_file_comments(world, LINE_40_COMMENT)

    @s.when("the Person clears checkout-flow's processed comments from the guidance panel")
    def _(world):
        world.Ticket.load(CHECKOUT_FLOW.name).session.file_comments.clear_processed()

    @s.then("the markers beside lines 30 and 40 still show, sent and not sent")
    def _(world):
        expect(states_on_order(world)).to(equal({LINE_30_COMMENT.anchor: "sent", LINE_40_COMMENT.anchor: "not_sent"}))

# --- Add File Or Selection To Chat Context ------------------------------------------------------------------------
