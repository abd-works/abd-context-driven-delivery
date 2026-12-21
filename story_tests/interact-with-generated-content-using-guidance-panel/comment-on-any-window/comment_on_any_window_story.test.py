from __future__ import annotations

from expects import contain, equal, expect

import time
from unittest.mock import patch

from harness.chat.chat import CHAT_GONE_SECONDS, Chat, ChatNotConnectedError
from harness.chat.comments import NoNodeAtPathError, NoNodeOnLinesError
from space.kanban.board_project_examples import open_board_project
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
    seed_commenting_chat,
    seed_connected_chat,
    seed_file_comments,
)
from space.kanban.story_test import expect_refused, refusal_of
from story_test import and_, but_, given, pending, scenario, story, then, when

# Sub-epic: Comment On Any Window
# The steps make the calls the guidance page's panes make on the comments of the chat chosen for messages
# (comments.load(chat), one comment by comment.load(chat, anchor)) and on the chat, on a throwaway copy of the board's fixture project; each scenario's chats are in a folder of their own
# (story_fixtures.py beside this file). What only the page shows, such as a marker beside a line, the comment box and
# how often the page asks, is proven by the page-tier tests in each story's folder and by
# panel/apps/guidance_panel/shared/files/files-page.spec.ts; the walk of 2026-12-19 is done in a real browser by the
# *.story.ui_e2e_spec.py files beside them.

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
# The lines the chat's turn adds after line 14 of order.py.
ADDED_LINES = ("            # a cart needs one item", "            # to be placed")
# Seed: a README at the project's top, which no practice reads.
README_FILE = "README.md"
README_LINES_4_TO_6 = "Run it with:\n\n    python -m checkout"
README_TEXT = f"# Checkout\n\nSells books.\n{README_LINES_4_TO_6}\n"
# Why a scenario runs only where the page draws it.
SHOWN_ONLY_BY_THE_PAGE = "Shown only by the page: proven by the page-tier test of its story and files-page.spec.ts, walked live on 2026-12-19"
# Why the scenarios that keep a comment on a node's lines wait: walked live on 2026-12-19 (card 693e8979e4f3), a node
# comment showed in the Knowledge Graph and the right panel but on no line of the story map, and a comment on lines of
# the story map stayed on the lines; neither is built (Comments.on lists only comments on lines of a file).
NODE_COMMENT_ON_ITS_LINES_NOT_BUILT = "Not built: a node comment is shown on no line of the file that writes the node, and a comment on lines of a practice's file is not kept on the node there; raised to the lead from the walk of card 693e8979e4f3"


def comments_of(world):
    """checkout-chat's comments, the chat chosen for messages, as every pane of the guidance page reads them."""
    return world.Comments.load(CHECKOUT_CHAT)


def comment_at(world, anchor: str):
    """checkout-chat's comment at anchor, as a pane edits, deletes or sends one."""
    return world.Comment.load(CHECKOUT_CHAT, anchor)


def every_comment(world) -> list[dict]:
    """Every comment of checkout-chat, on lines and on nodes, as the right panel lists them."""
    return world.data_of(comments_of(world).show())["every"]


def seed_add_book_to_cart(world) -> None:
    """Seed: checkout-flow's story map holding the story Add Book To Cart, at sell-books/fill-cart/add-book-to-cart."""
    world.project.seed_file(SELL_BOOKS_STORY_MAP_FILE, SELL_BOOKS_STORY_MAP)


def comment_on_add_book_to_cart(world) -> None:
    """The Person's comment split this by payment on the story Add Book To Cart, as any pane adds it on a node."""
    comments_of(world).add(practice="stories", path=ADD_BOOK_TO_CART, text=SPLIT_BY_PAYMENT)


def node_comment_states(world) -> dict[str, str]:
    """The state of each comment on a node, by the node's path, as every pane marks the node with it."""
    return {held["anchor"]: held["state"] for held in every_comment(world) if "range" not in held}


def comments_not_sent(world) -> int:
    """How many of the session's comments, on lines and on nodes, are not sent, as the guidance panel counts them."""
    return sum(1 for held in every_comment(world) if held["state"] == "not_sent")


def chat_works_and_ends_its_turn(world) -> None:
    """checkout-chat takes what was sent to it, shows it, works on it in a turn and ends that turn, so it is processed."""
    chat = world.Chat.load(CHECKOUT_CHAT)
    taken = world.data_of(chat.check_in(is_busy=False))
    chat.confirm(message=taken[0]["message"], is_shown=True)
    chat.check_in(is_busy=True)
    chat.check_in(is_busy=False)


def states_on_order(world) -> dict[str, str]:
    """The state of each comment on order.py, by its anchor, as the session lists them."""
    return {held["anchor"]: held["state"] for held in world.data_of(comments_of(world).on(path=ORDER_FILE))}


def marker_states_on_order(world) -> dict[str, str]:
    """The state of each comment marker on order.py, as the Content Viewer reads the file to draw them: the comments
    session.file answers with it, read alone, since its callouts read the session's graph, which no marker needs."""
    opened = world.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE)
    return {held["anchor"]: held["state"] for held in world.data_of(opened.comments)}


def sent_to_chat(world, kind: str) -> list[str]:
    """The messages of kind sent to checkout-chat, oldest first: a fill waits in its prompt, a command runs at once."""
    newest_first = world.data_of(world.Chat.load(CHECKOUT_CHAT).messages())
    return [message["text"] for message in reversed(newest_first) if message["kind"] == kind]


def changes_on_order(world) -> list[tuple[str, int, int, list[str]]]:
    """The changes the viewer marks on order.py: each one's kind, its lines, and the lines it removed."""
    opened = world.Ticket.load(CHECKOUT_FLOW.name).session.file(path=ORDER_FILE)
    return [(change["kind"], change["range"]["start_line"], change["range"]["end_line"], change["removed"]) for change in world.data_of(opened.changes)]


def chat_turn_writes(world, text: str) -> None:
    """The chat's turn writes order.py as text; the comment it worked on is processed once the turn ends."""
    world.project.seed_file(ORDER_FILE, text)


def checkout_flow(world) -> None:
    """checkout-flow working in src/checkout, holding order.py, on a throwaway copy of the board's fixture project."""
    open_board_project(world)
    seed_checkout_flow(world)
    seed_commenting_chat(world)


# Story: Add Comment To Node Or Edge In Any Window
# Actor: Person
with story("Add Comment To Node Or Edge In Any Window"):
    with scenario("Mark a comment beside the selection's first line"):
        with given("the Files app shows order.py of checkout-flow"):
            checkout_flow(self)
        with and_("the Person has selected lines 12 to 14"):
            self.selection = EMPTY_CART_COMMENT
        with when("the Person adds the file comment *an empty cart should say which cart and why* to the selection"):
            comments_of(self).add(practice="", path=self.selection.path, start_line=self.selection.start_line, end_line=self.selection.end_line, text=self.selection.text)
        with then("a comment marker shows beside line 12, not sent"):
            expect(marker_states_on_order(self)).to(equal({EMPTY_CART_COMMENT.anchor: "not_sent"}))
        with and_("checkout-flow's file comments hold order.py:L12-L14 with that comment"):
            held = self.data_of(comments_of(self).on(path=ORDER_FILE))[0]
            expect((held["range"]["start_line"], held["range"]["end_line"], held["range"]["content"], held["text"])).to(equal((12, 14, EMPTY_CART_COMMENT.selected_text, EMPTY_CART_COMMENT.text)))
        with and_("the Person can Send File Comments To Chat with it"):
            expect(comments_not_sent(self)).to(equal(1))

    with scenario("Comment on text selected in the rendered view"):
        with given("the Files app shows story-review's story map *review/.context/story-map.md* rendered as the page it describes"):
            pending(SHOWN_ONLY_BY_THE_PAGE)
        with and_("the Person has selected the text from *Handle Ticket Deletion* to *Delete Ticket*, drawn from lines 6 and 7"):
            pass
        with when("the Person adds the file comment *name these as person goals* to the selection"):
            pass
        with then("story-review's file comments hold *review/.context/story-map.md:L6-L7* with that comment, the same comment the source view keeps for those lines"):
            pass
        with and_("a comment marker shows beside *Handle Ticket Deletion* on the rendered page, not sent"):
            pass
        with and_("the Person can open, edit, delete and send it from that marker as from the source view's"):
            pass
        with but_("text selected inside a callout opened in place offers no comment, since it shows another file's lines"):
            pass

    with scenario("Keep file comments when the page reloads"):
        with given("checkout-flow's file comments hold order.py:L12-L14"):
            checkout_flow(self)
            seed_file_comments(self, EMPTY_CART_COMMENT)
        with when("the Person views *order.py* again after the Files app reloads"):
            # A reload reads the session again from its folder.
            self.reloaded = marker_states_on_order(self)
        with then("the comment marker still shows beside line 12"):
            expect(list(self.reloaded)).to(equal([EMPTY_CART_COMMENT.anchor]))

    with scenario("Comment on a node in the Knowledge Graph"):
        with given("the Knowledge Graph shows the story *Add Book To Cart* of checkout-flow, at *sell-books/fill-cart/add-book-to-cart*"):
            checkout_flow(self)
            seed_add_book_to_cart(self)
        with when("the Person adds the comment *split this by payment* to *Add Book To Cart*"):
            comment_on_add_book_to_cart(self)
        with then("checkout-flow's comments hold *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, not sent"):
            held = self.data_of(comments_of(self).about(subject=ADD_BOOK_TO_CART))
            expect([(comment["anchor"], comment["text"], comment["state"]) for comment in held]).to(equal([(ADD_BOOK_TO_CART, SPLIT_BY_PAYMENT, "not_sent")]))
        with and_("the Knowledge Graph marks *Add Book To Cart* with *split this by payment*, not sent"):
            expect(node_comment_states(self)).to(equal({ADD_BOOK_TO_CART: "not_sent"}))
        with and_("the guidance panel counts 1 comment not sent"):
            expect(comments_not_sent(self)).to(equal(1))

    with scenario("A node with no path takes no comment"):
        with given("the Knowledge Graph shows the area *Stories* of checkout-flow, which the graph gives no path"):
            pending(SHOWN_ONLY_BY_THE_PAGE)
        with when("the Person right-clicks *Stories*"):
            pass
        with then("the page says *Stories takes no comment: a comment is kept on a node's path, and the graph gives it none*"):
            pass
        with then("checkout-flow's comments hold no comment"):
            pass

    with scenario("A comment on a node removed since the pane drew it is refused"):
        with given("the Knowledge Graph showed the story *Remove Book From Cart* of checkout-flow, at *sell-books/fill-cart/remove-book-from-cart*, and the story has been removed since"):
            # The story map holds Add Book To Cart alone: Remove Book From Cart is no longer on it.
            checkout_flow(self)
            seed_add_book_to_cart(self)
        with when("the Person adds the comment *split this by payment* to *Remove Book From Cart*"):
            self.refusal = refusal_of(lambda: comments_of(self).add(practice="stories", path=REMOVE_BOOK_FROM_CART, text=SPLIT_BY_PAYMENT))
        with then("the page says *no node of stories is at sell-books/fill-cart/remove-book-from-cart, so the comment was not kept*"):
            expect_refused(self.refusal, NoNodeAtPathError, f"no node of stories is at {REMOVE_BOOK_FROM_CART}, so the comment was not kept")
        with and_("checkout-flow's comments hold no comment"):
            expect(node_comment_states(self)).to(equal({}))


# Story: Edit And Delete Comment On Node Or Edge
# Actor: Person
with story("Edit And Delete Comment On Node Or Edge"):
    with scenario("Open a file comment from its marker"):
        with given("checkout-flow's file comments hold order.py:L12-L14, an empty cart should say which cart and why"):
            checkout_flow(self)
            seed_file_comments(self, EMPTY_CART_COMMENT)
        with when("the Person opens the comment at the marker beside line 12"):
            self.opened = self.data_of(comments_of(self).on(path=ORDER_FILE))
        with then("the Files app shows *an empty cart should say which cart and why* under lines 12 to 14, with its state"):
            expect([(held["range"]["start_line"], held["range"]["end_line"], held["text"], held["state"]) for held in self.opened]).to(equal([(12, 14, EMPTY_CART_COMMENT.text, "not_sent")]))

    with scenario("Edit a file comment"):
        with given("checkout-flow's file comments hold order.py:L12-L14, an empty cart should say which cart and why, not sent"):
            checkout_flow(self)
            seed_file_comments(self, EMPTY_CART_COMMENT)
        with when("the Person edits that comment to read say which cart is empty and why"):
            comment_at(self, EMPTY_CART_COMMENT.anchor).edit(text=EDITED_COMMENT)
        with then("checkout-flow's file comments hold order.py:L12-L14 reading say which cart is empty and why, not sent"):
            held = self.data_of(comments_of(self).on(path=ORDER_FILE))
            expect([(comment["anchor"], comment["text"], comment["state"]) for comment in held]).to(equal([(EMPTY_CART_COMMENT.anchor, EDITED_COMMENT, "not_sent")]))

    with scenario("Delete a file comment"):
        with given("checkout-flow's file comments hold order.py:L12-L14, not sent"):
            checkout_flow(self)
            seed_file_comments(self, EMPTY_CART_COMMENT)
        with when("the Person deletes that comment"):
            comment_at(self, EMPTY_CART_COMMENT.anchor).delete()
        with then("no comment marker shows beside line 12"):
            expect(marker_states_on_order(self)).to(equal({}))
        with and_("checkout-flow's file comments no longer hold order.py:L12-L14"):
            expect(states_on_order(self)).to(equal({}))

    with scenario("Open the session's comments in the right panel from the guidance panel's comment count"):
        with given("checkout-flow's comments hold *order.py:L12-L14*, made in the Content Viewer and not sent, and *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, made in the Knowledge Graph and processed"):
            checkout_flow(self)
            seed_connected_chat(self)
            seed_add_book_to_cart(self)
            comment_on_add_book_to_cart(self)
            comment_at(self, ADD_BOOK_TO_CART).send()
            chat_works_and_ends_its_turn(self)
            seed_file_comments(self, EMPTY_CART_COMMENT)
        with when("the Person presses the words of the guidance panel's comment count"):
            self.listed = every_comment(self)
        with then("the right panel lists checkout-flow's comments, *order.py:L12-L14* not sent and *split this by payment* on *Add Book To Cart* processed, each with what it is on and its state"):
            listed = [(held["on"], held["text"], held["state"]) for held in self.listed]
            expect(listed).to(equal([(ADD_BOOK_TO_CART, SPLIT_BY_PAYMENT, "processed"), (EMPTY_CART_COMMENT.anchor, EMPTY_CART_COMMENT.text, "not_sent")]))

    with scenario("The right panel never says there are no comments before they are read"):
        with given("checkout-flow's comments hold *order.py:L12-L14*, not sent, and the session has not yet answered the guidance panel's ask for them"):
            pending(SHOWN_ONLY_BY_THE_PAGE)
        with when("the Person presses the words of the guidance panel's comment count"):
            pass
        with then("the right panel says *Reading the session's comments…*, and not *No comments yet*"):
            pass
        with when("the session's answer fails with *the cdd server did not answer*"):
            pass
        with then("the right panel says *The session's comments were not read*, and not *No comments yet*"):
            pass
        with and_("the error icon holds *The session's comments were not read: the cdd server did not answer*, the reason the right panel leaves to it"):
            pass


# Story: Send Comments To Chat As Draft
# Actor: Person
with story("Send Comments To Chat As Draft"):
    with scenario("Add a comment to the chat's queue"):
        with given("the Files app was opened from the chat *checkout-chat*, which has checked in"):
            checkout_flow(self)
            seed_connected_chat(self)
        with and_("checkout-flow's file comments hold *order.py:L12-L14*, *an empty cart should say which cart and why*, not sent"):
            seed_file_comments(self, EMPTY_CART_COMMENT)
        with when("the Person sends that comment to the chat"):
            comment_at(self, EMPTY_CART_COMMENT.anchor).send()
        with then("the *checkout-chat* queue holds a fill that reads"):
            expect(sent_to_chat(self, "fill")).to(equal([EMPTY_CART_FILL]))
        with and_("the comment marker beside line 12 shows the comment as sent"):
            expect(marker_states_on_order(self)).to(equal({EMPTY_CART_COMMENT.anchor: "sent"}))
        with and_("the chat can Mark File Comment Processed once it has worked on it"):
            chat_works_and_ends_its_turn(self)
            expect(states_on_order(self)).to(equal({EMPTY_CART_COMMENT.anchor: "processed"}))

    with scenario("Send every open comment at once"):
        with given("the Files app was opened from *checkout-chat*, which has checked in"):
            checkout_flow(self)
            seed_connected_chat(self)
        with and_("checkout-flow's file comments hold *order.py:L12-L14* and *order.py:L30-L31*, both not sent"):
            seed_file_comments(self, EMPTY_CART_COMMENT, LINE_30_COMMENT)
        with and_("*order.py:L40-L41* already sent"):
            seed_file_comments(self, LINE_40_COMMENT, sent_to=CHECKOUT_CHAT)
        with when("the Person sends checkout-flow's open comments from the guidance panel"):
            comments_of(self).send_all()
        with then("the *checkout-chat* queue holds one fill naming *order.py:12-14* and *order.py:30-31*, each with its lines and comment"):
            latest = sent_to_chat(self, "fill")[-1]
            expect(latest).to(contain(f"{ORDER_FILE}:12-14: {EMPTY_CART_COMMENT.text}"))
            expect(latest).to(contain(f"{ORDER_FILE}:30-31: {LINE_30_COMMENT.text}"))
        with and_("the markers beside lines 12 and 30 show their comments as sent"):
            states = marker_states_on_order(self)
            expect((states[EMPTY_CART_COMMENT.anchor], states[LINE_30_COMMENT.anchor])).to(equal(("sent", "sent")))
        with but_("*order.py:L40-L41* is not sent again"):
            fills = sent_to_chat(self, "fill")
            expect([fill for fill in fills if LINE_40_COMMENT.text in fill]).to(equal([fills[0]]))

    with scenario("Send a comment straight to the chat while fixes send directly"):
        with given("the Files app was opened from *checkout-chat*, which has checked in"):
            checkout_flow(self)
            seed_connected_chat(self)
        with and_("the Person turned Send directly on in the guidance panel, which is one setting for the repository"):
            self.sessions.fix_sending.send_directly(is_on=True)
        with and_("checkout-flow's file comments hold *order.py:L12-L14*, not sent"):
            seed_file_comments(self, EMPTY_CART_COMMENT)
        with when("the Person sends that comment to the chat"):
            comment_at(self, EMPTY_CART_COMMENT.anchor).send()
        with then("the *checkout-chat* queue holds a command reading the comment's lines and words, sent to run without editing, not a fill"):
            expect((sent_to_chat(self, "command"), sent_to_chat(self, "fill"))).to(equal(([EMPTY_CART_FILL], [])))
        with and_("the comment marker beside line 12 shows the comment as sent"):
            expect(marker_states_on_order(self)).to(equal({EMPTY_CART_COMMENT.anchor: "sent"}))
        with but_("once the Person turns Send fixes directly off again, the next comment sent waits in *checkout-chat*'s prompt as a fill"):
            self.sessions.fix_sending.send_directly(is_on=False)
            seed_file_comments(self, LINE_30_COMMENT, sent_to=CHECKOUT_CHAT)
            expect([LINE_30_COMMENT.text in fill for fill in sent_to_chat(self, "fill")]).to(equal([True]))

    with scenario("Keep the comment unsent when the chat is not connected"):
        with given("the Files app was opened from *checkout-chat*"):
            checkout_flow(self)
            self.Ticket.load(CHECKOUT_FLOW.name).assign_chat(chat=CHECKOUT_CHAT)
        with and_("checkout-flow's file comments hold *order.py:L12-L14*, not sent"):
            seed_file_comments(self, EMPTY_CART_COMMENT)
        with but_("*checkout-chat* has stopped checking in"):
            # Its last check-in is older than a chat may go without checking in.
            long_ago = time.time() - CHAT_GONE_SECONDS - 1
            with patch.object(Chat, "clock", staticmethod(lambda: long_ago)):
                self.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        with when("the Person sends the comment *order.py:L12-L14* to the chat"):
            self.refusal = refusal_of(lambda: comment_at(self, EMPTY_CART_COMMENT.anchor).send())
        with then("a toast says *chat 'checkout-chat' is not connected*, how long ago it last checked in, and to run /reload-plugins in it if it is still open"):
            expect_refused(self.refusal, ChatNotConnectedError, str(ChatNotConnectedError(CHECKOUT_CHAT, CHAT_GONE_SECONDS + 1)))
        with and_("*checkout-chat*'s comments still hold *order.py:L12-L14* as not sent"):
            expect(states_on_order(self)).to(equal({EMPTY_CART_COMMENT.anchor: "not_sent"}))

    with scenario("Send the open comments of every pane from the guidance panel"):
        with given("the guidance panel was opened from *checkout-chat*, which has checked in"):
            checkout_flow(self)
            seed_connected_chat(self)
            seed_add_book_to_cart(self)
        with and_("checkout-flow's comments hold *order.py:L12-L14*, made in the Content Viewer, and *split this by payment* on *sell-books/fill-cart/add-book-to-cart*, made in the Knowledge Graph, both not sent"):
            seed_file_comments(self, EMPTY_CART_COMMENT)
            comment_on_add_book_to_cart(self)
        with when("the Person sends checkout-flow's open comments from the guidance panel"):
            comments_of(self).send_all()
        with then("checkout-flow's comments hold *order.py:L12-L14* and the comment on *sell-books/fill-cart/add-book-to-cart* as sent to *checkout-chat*"):
            latest = sent_to_chat(self, "fill")[-1]
            expect(latest).to(contain(f"{ORDER_FILE}:12-14: {EMPTY_CART_COMMENT.text}"))
            expect(latest).to(contain(f"Comment on {ADD_BOOK_TO_CART}: {SPLIT_BY_PAYMENT}"))
            expect(states_on_order(self)).to(equal({EMPTY_CART_COMMENT.anchor: "sent"}))
        with and_("the Knowledge Graph marks *Add Book To Cart* with its comment as sent"):
            expect(node_comment_states(self)).to(equal({ADD_BOOK_TO_CART: "sent"}))
        with and_("the guidance panel counts no comment not sent"):
            expect(comments_not_sent(self)).to(equal(0))


# Story: Mark Comment Processed
# Actor: Files App
with story("Mark Comment Processed"):
    with scenario("Mark a comment processed once the chat has worked on it"):
        with given("checkout-flow's file comment *order.py:L12-L14* is sent, as a message to *checkout-chat*"):
            open_board_project(self)
            seed_comment_shown_in_chat(self)
        with and_("*checkout-chat* has shown that message and its turn is working on it"):
            # Seeded with the comment: the chat took the fill, showed it, and checked in busy.
            pass
        with when("*checkout-chat*'s turn ends"):
            self.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        with then("checkout-flow's file comments show *order.py:L12-L14* as processed"):
            expect(states_on_order(self)).to(equal({EMPTY_CART_COMMENT.anchor: "processed"}))
        with and_("the comment marker beside line 12 shows the comment as processed"):
            expect(marker_states_on_order(self)).to(equal({EMPTY_CART_COMMENT.anchor: "processed"}))
        with and_("the Files app can Show Changed File After Comment"):
            expect(self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=ORDER_FILE))["text"]).to(equal(ORDER_TEXT))

    with scenario("Keep a comment sent while the chat still works on it"):
        with given("checkout-flow's file comment *order.py:L12-L14* is sent, as a message to *checkout-chat*"):
            open_board_project(self)
            seed_comment_shown_in_chat(self)
        with but_("*checkout-chat*'s turn has not ended"):
            self.Chat.load(CHECKOUT_CHAT).check_in(is_busy=True)
        with when("the Person views *order.py*"):
            self.states = marker_states_on_order(self)
        with then("the comment marker beside line 12 shows the comment as sent"):
            expect(self.states).to(equal({EMPTY_CART_COMMENT.anchor: "sent"}))

    with scenario("Ask for the comments once while none is sent"):
        with given("checkout-flow's comments hold *order.py:L12-L14*, not sent, and none sent"):
            pending(SHOWN_ONLY_BY_THE_PAGE)
        with when("the guidance panel shows checkout-flow's comments"):
            pass
        with then("the page asks the cdd server for checkout-flow's comments once, and not again while none is sent"):
            pass

    with scenario("Stop asking for the sent comments once the guidance page closes"):
        with given("checkout-flow's comment *order.py:L12-L14* is sent, as a message to *checkout-chat*"):
            pending(SHOWN_ONLY_BY_THE_PAGE)
        with given("the guidance panel waits on checkout-flow's comments with one ask held open while one is sent"):
            pass
        with when("the Person closes the guidance page while an ask is still on its way"):
            pass
        with then("the page asks the cdd server for checkout-flow's comments no more, even after that ask answers"):
            pass
        with and_("checkout-flow's comments stay as they were before the page closed, and nothing more is read"):
            pass

    with scenario("Say when the sent comments were not read, and ask again"):
        with given("checkout-flow's comment *order.py:L12-L14* is sent, as a message to *checkout-chat*"):
            pending(SHOWN_ONLY_BY_THE_PAGE)
        with given("the cdd server does not answer the next ask for checkout-flow's comments"):
            pass
        with when("the guidance panel asks for checkout-flow's comments again"):
            pass
        with then("the page says *The session's comments were not read*, with the server's reason"):
            pass
        with then("once the chat has processed the comment and the server answers again, the guidance panel shows it processed"):
            pass


# Story: Show Changed File After Comment
# Actor: Files App
with story("Show Changed File After Comment"):
    with scenario("Show the agent's change to the open file"):
        with given("the Files app shows *order.py* of checkout-flow, read-only"):
            open_board_project(self)
            seed_comment_shown_in_chat(self)
        with and_('the chat\'s turn changed line 14 of order.py to raise EmptyCartError(cart.id, "a cart needs one item to be placed")'):
            self.project.seed_file(ORDER_FILE, ORDER_TEXT.replace(PLACE_LINES[2], EDITED_LINE_14))
        with when("the file comment *order.py:L12-L14* is marked processed"):
            self.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
            self.opened = self.data_of(self.Ticket.load(CHECKOUT_FLOW.name).session.read_file(path=ORDER_FILE))
        with then('the source view shows line 14 as raise EmptyCartError(cart.id, "a cart needs one item to be placed")'):
            expect(self.opened["text"].splitlines()[13]).to(equal(EDITED_LINE_14))
        with and_("the comment marker still shows beside line 12, processed"):
            expect(marker_states_on_order(self)).to(equal({EMPTY_CART_COMMENT.anchor: "processed"}))


# Story: Clear Processed Comments
# Actor: Person
with story("Clear Processed Comments"):
    with scenario("Clear the processed comments, keeping the rest"):
        with given("checkout-flow's file comments hold order.py:L12-L14 processed, order.py:L30-L31 sent, and order.py:L40-L41 not sent"):
            open_board_project(self)
            seed_comment_shown_in_chat(self)
            self.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
            seed_file_comments(self, LINE_30_COMMENT, sent_to=CHECKOUT_CHAT)
            seed_file_comments(self, LINE_40_COMMENT)
        with when("the Person clears checkout-flow's processed comments from the guidance panel"):
            comments_of(self).clear()
        with then("no comment marker shows beside line 12"):
            expect(list(marker_states_on_order(self))).not_to(contain(EMPTY_CART_COMMENT.anchor))
        with and_("the markers beside lines 30 and 40 still show, sent and not sent"):
            expect(marker_states_on_order(self)).to(equal({LINE_30_COMMENT.anchor: "sent", LINE_40_COMMENT.anchor: "not_sent"}))


# Story: Show AI Changes As Diff
# Actor: Files App
with story("Show AI Changes As Diff"):
    with scenario("Mark the line the chat changed, with the line it replaced"):
        with given("checkout-flow's file comment *order.py:L12-L14* was sent while line 14 read *raise EmptyCartError(cart.id)*"):
            open_board_project(self)
            seed_comment_shown_in_chat(self)
        with and_('the chat\'s turn changed line 14 to raise EmptyCartError(cart.id, "a cart needs one item to be placed")'):
            chat_turn_writes(self, ORDER_TEXT.replace(PLACE_LINES[2], EDITED_LINE_14))
        with when("the file comment order.py:L12-L14 is marked processed"):
            self.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        with then("the source view marks line 14 as changed by the chat"):
            expect([change[:3] for change in changes_on_order(self)]).to(equal([("changed", 14, 14)]))
        with and_("shows the line it replaced, raise EmptyCartError(cart.id), as removed above it"):
            expect(changes_on_order(self)[0][3]).to(equal([PLACE_LINES[2]]))

    with scenario("Mark the lines the chat added"):
        with given("checkout-flow's file comment *order.py:L12-L14* was sent"):
            open_board_project(self)
            seed_comment_shown_in_chat(self)
        with and_("the chat's turn added two lines after line 14"):
            chat_turn_writes(self, ORDER_TEXT.replace(f"{PLACE_LINES[2]}\n", "".join(f"{line}\n" for line in (PLACE_LINES[2], *ADDED_LINES))))
        with when("the file comment order.py:L12-L14 is marked processed"):
            self.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        with then("the source view marks lines 15 and 16 as added by the chat"):
            expect(changes_on_order(self)).to(equal([("added", 15, 16, [])]))
        with but_("marks no line before them as changed"):
            expect([change for change in changes_on_order(self) if change[1] < 15]).to(equal([]))

    with scenario("Mark nothing when the chat left the file as it was"):
        with given("checkout-flow's file comment *order.py:L12-L14* was sent"):
            open_board_project(self)
            seed_comment_shown_in_chat(self)
        with and_("the chat's turn changed no line of order.py"):
            # The turn ends without writing order.py.
            pass
        with when("the file comment order.py:L12-L14 is marked processed"):
            self.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        with then("the source view marks no line of order.py as changed"):
            expect(changes_on_order(self)).to(equal([]))

    with scenario("Stop marking the changes once the processed comment is cleared"):
        with given("the source view marks line 14 of order.py as changed by the chat for the processed comment order.py:L12-L14"):
            open_board_project(self)
            seed_comment_shown_in_chat(self)
            chat_turn_writes(self, ORDER_TEXT.replace(PLACE_LINES[2], EDITED_LINE_14))
            self.Chat.load(CHECKOUT_CHAT).check_in(is_busy=False)
        with when("the Person clears checkout-flow's processed file comments"):
            comments_of(self).clear()
        with then("the source view marks no line of order.py as changed"):
            expect(changes_on_order(self)).to(equal([]))
        with and_('line 14 still reads raise EmptyCartError(cart.id, "a cart needs one item to be placed")'):
            expect((self.project.root / ORDER_FILE).read_text(encoding="utf-8").splitlines()[13]).to(equal(EDITED_LINE_14))


# Story: Keep A Node Comment When Its Lines Move
# Actor: Person
with story("Keep A Node Comment When Its Lines Move"):
    with scenario("A comment on a story is kept on the story in every pane"):
        with given("the Story Explorer shows the story *Add Book To Cart*"):
            checkout_flow(self)
            seed_add_book_to_cart(self)
        with when("the Person comments *split this by payment* on it"):
            comment_on_add_book_to_cart(self)
        with then("the story carries the comment, not sent"):
            expect(node_comment_states(self)).to(equal({ADD_BOOK_TO_CART: "not_sent"}))
        with and_("the Content Viewer shows it on the story's line of the story map"):
            pending(NODE_COMMENT_ON_ITS_LINES_NOT_BUILT)
        with and_("the Knowledge Graph shows it on the story's node"):
            expect(node_comment_states(self)).to(equal({ADD_BOOK_TO_CART: "not_sent"}))

    with scenario("A node comment stays on its node when lines above it are added"):
        with given("the story *Add Book To Cart* carries the comment *split this by payment*"):
            pending(NODE_COMMENT_ON_ITS_LINES_NOT_BUILT)
        with and_("a story was added above it, moving it down 3 lines"):
            pass
        with when("the Content Viewer shows *.context/story-map.md*"):
            pass
        with then("the comment sits on the story's new line"):
            pass

    with scenario("A comment on a node the graph no longer holds is refused"):
        with given("the story *Add Book To Cart* carries a comment"):
            pending(NODE_COMMENT_ON_ITS_LINES_NOT_BUILT)
        with and_("the story was removed from the map"):
            pass
        with when("the Content Viewer shows *.context/story-map.md*"):
            pass
        with then("the comment is listed as naming no node, with the path it was made on"):
            pass
        with but_("it sits on no line"):
            pass


# Story: Comment On Lines Of A Plain File
# Actor: Person
with story("Comment On Lines Of A Plain File"):
    with scenario("A comment on lines of a file no practice reads is refused"):
        with given("*README.md*, which no practice reads"):
            checkout_flow(self)
            self.project.seed_file(README_FILE, README_TEXT)
        with when("the Person comments *say how to install* on lines 4 to 6"):
            self.refusal = refusal_of(lambda: comments_of(self).add(practice="", path=README_FILE, start_line=4, end_line=6, text="say how to install"))
        with then("the page says *no node of any practice is on README.md:L4-L6, so the comment was not kept*"):
            expect_refused(self.refusal, NoNodeOnLinesError, f"no node of any practice is on {README_FILE}:L4-L6, so the comment was not kept")
        with and_("*checkout-chat*'s comments hold none on *README.md*"):
            expect(self.data_of(comments_of(self).on(path=README_FILE))).to(equal([]))

    with scenario("A comment on the lines of a file a practice reads is kept on the node there"):
        with given("*.context/story-map.md*, which the Stories practice reads, writes the story *Add Book To Cart* on line 120"):
            pending(NODE_COMMENT_ON_ITS_LINES_NOT_BUILT)
        with when("the Person comments *split this by payment* on line 120"):
            pass
        with then("the comment is kept on the story *Add Book To Cart*"):
            pass
        with and_("it moves with the story's line"):
            pass
