"""A chat's comments: each on a knowledge graph node, kept in the chat's own folder, read through the session its folder
has open. The session is faked at the seam the comments read it through (*WorkedSession*), so no graph is built. The
examples of space/session/files/file_comments_spec.py moved here with FileComments' behaviour (card a3aaf73b9434)."""

import os
import time
from pathlib import Path

from expects import be_none, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.chat.chat import KEPT_MESSAGES, MOST_REFUSALS, REDELIVER_SECONDS, Chat, ChatNotConnectedError
from harness.chat.comments import COMMENTS_FILE, Comment, Comments, CommentSubject, FileCommentNoLongerOnItsLinesError, NodeRequiredError, NoNodeAtPathError, NoNodeOnLinesError, SelectionAndSubjectError, SubjectComment
from harness.chat.file_range import LineSpan, Range
from harness.installation.data_class import data_of
from space.session.spec_support.spec_folders import SPEC_FOLDERS

CHAT = "c0ffee-comments-chat"
UNCHECKED_CHAT = "c0ffee-never-checked-in"
WORKTREE = "C:\\dev\\pets-checkout-flow"
ORDER_FILE = "src/checkout/order.py"
NOTES_FILE = "notes/ideas.md"
ORDER_TEXT = "\n".join(f"# order line {number}" for number in range(1, 21)) + "\n"
ORDER_CLASS = "src/checkout/order.py/Order"
PLACE_METHOD = "src/checkout/order.py/Order/place"
VIOLATION = CommentSubject("clean-engineering-code violation limit-comments on Order", "Rule: limit-comments")
TICKET = CommentSubject.of_ticket("checkout-flow", "Ticket checkout-flow, titled Checkout flow, in Discovery.")
# Interaction: the lines of order.py a person comments on, in place's body, and the words they write.
NAME_THE_CART = "name the cart"
ON_PLACE = f"{ORDER_FILE}:L6-L7"
# The two lines put above order.py's first, moving the commented lines down two.
TWO_LINES_ABOVE = "# added above\n# added above\n"
MOVED_ANCHOR = f"{ORDER_FILE}:L8-L9"


class _Source:
    def __init__(self, file: str, start_line: int, end_line: int) -> None:
        self.file = file
        self.start_line = start_line
        self.end_line = end_line


class _Node:
    """A code node read from lines of order.py."""

    def __init__(self, path: str, name: str, type_label: str, start_line: int, end_line: int, root: Path) -> None:
        self.path = path
        self.name = name
        self.type_label = type_label
        self.practice_key = "clean-engineering"
        self.source = _Source(ORDER_FILE, start_line, end_line)
        self.written_files = [root / ORDER_FILE]


class _FileText:
    def __init__(self, text: str, exists: bool) -> None:
        self.text = text
        self.exists = exists


class _Files:
    def __init__(self, texts: dict[str, str]) -> None:
        self.texts = texts

    def read(self, path: str) -> _FileText:
        return _FileText(self.texts.get(path, ""), path in self.texts)


class _Paths:
    def __init__(self, root: Path) -> None:
        self.root = root

    def path_named(self, named: str) -> Path:
        return self.root / named

    def from_project(self, path) -> str:
        return Path(path).relative_to(self.root).as_posix()


class _File:
    """One file of the session, as the comments ask it for the node on lines: the innermost code node holding them."""

    def __init__(self, path: str, nodes: list[_Node]) -> None:
        self._path = path
        self._nodes = nodes

    def node_holding(self, lines: Range) -> _Node | None:
        holding = [node for node in self._nodes if node.source.file == self._path and node.source.start_line <= lines.start_line and lines.end_line <= node.source.end_line]
        return min(holding, key=lambda node: node.source.end_line - node.source.start_line, default=None)


class _SessionGraph:
    def __init__(self, nodes: list[_Node]) -> None:
        self._nodes = nodes

    def node_at(self, practice: str, path: str) -> _Node | None:
        return next((node for node in self._nodes if node.practice_key == practice and node.path == path), None)


class _FixSending:
    kind = "fill"


class _Sessions:
    fix_sending = _FixSending()


class _Session:
    """checkout-flow as the comments read it: order.py with the class Order on lines 1 to 20 and its place method on
    lines 5 to 9, and notes no practice reads."""

    session_file_from_project = ".sessions/checkout-flow/session.json"
    sessions = _Sessions()

    def __init__(self, root: Path) -> None:
        nodes = [_Node(ORDER_CLASS, "Order", "class", 1, 20, root), _Node(PLACE_METHOD, "place", "operation", 5, 9, root)]
        self.session_files = _Files({ORDER_FILE: ORDER_TEXT, NOTES_FILE: "an idea\nanother\n"})
        self.paths = _Paths(root)
        self.session_graph = _SessionGraph(nodes)
        self._nodes = nodes

    def file(self, path: str, rules: bool = False, cross_file: bool = False) -> _File:
        return _File(path, self._nodes)


class _Opening:
    """The session each chat's folder has open: checkout-flow in the worktree, none elsewhere."""

    def __init__(self, session: _Session) -> None:
        self._session = session

    def saved_in(self, project):
        return self._session if str(project) == WORKTREE else None


with description("a chat's comments") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        os.environ["CDD_CHATS_FOLDER"] = SPEC_FOLDERS.made(prefix="chats-")
        self.root = Path(WORKTREE)
        self.session = _Session(self.root)
        Comments.opening = _Opening(self.session)
        Chat.load(CHAT).check_in(is_busy=False, name="checkout-flow", folder=WORKTREE)
        self.comments = Chat.load(CHAT).comments

    with after.each:
        from harness.agent_tools.tool_call import SESSION_OPENING

        Comments.opening = SESSION_OPENING
        os.environ.pop("CDD_CHATS_FOLDER", None)
        self.made.remove()

    with context("that a comment is added to on lines a node holds"):
        with before.each:
            self.comments.add(practice="", path=ORDER_FILE, text="name the cart", start_line=6, end_line=7)
            self.added = self.comments.every[0]

        with it("should put it on the innermost node whose lines hold them"):
            expect(self.added.node.path).to(equal(PLACE_METHOD))

        with it("should keep it in comments.json in the chat's own folder"):
            expect((Chat.load(CHAT).own_folder / COMMENTS_FILE).is_file()).to(equal(True))

        with it("should list it when the chat's comments are loaded again"):
            expect([comment.anchor for comment in Comments.load(CHAT).every]).to(equal([f"{ORDER_FILE}:L6-L7"]))

    with context("that a comment is added to on lines no practice reads a node from"):
        with it("should refuse it, naming the lines"):
            expect(lambda: self.comments.add(practice="", path=NOTES_FILE, text="keep this", start_line=1, end_line=1)).to(raise_error(NoNodeOnLinesError))

        with it("should keep nothing"):
            try:
                self.comments.add(practice="", path=NOTES_FILE, text="keep this", start_line=1, end_line=1)
            except NoNodeOnLinesError:
                pass
            expect(self.comments.count).to(equal(0))

    with context("that a comment is added to on lines and about a subject at once"):
        with it("should refuse it through the tool"):
            expect(lambda: self.comments.add(practice="", path=ORDER_FILE, text="both", start_line=6, end_line=7, subject=VIOLATION.anchor, about=VIOLATION.about)).to(raise_error(SelectionAndSubjectError))

        with it("should refuse it on the domain"):
            node = self.session.session_graph.node_at("clean-engineering", PLACE_METHOD)
            selection = Range.of_text(ORDER_FILE, ORDER_TEXT, LineSpan(6, 7))
            expect(lambda: self.comments.add_on(node, "both", selection, VIOLATION)).to(raise_error(SelectionAndSubjectError))

    with context("that a comment is added to on a node"):
        with before.each:
            self.comments.add(practice="clean-engineering", path=ORDER_CLASS, text="split this class")
            self.added = self.comments.every[0]

        with it("should be a subject comment"):
            expect(isinstance(self.added, SubjectComment)).to(equal(True))

        with it("should have its node"):
            expect(self.added.node.path).to(equal(ORDER_CLASS))

        with it("should have no subject"):
            expect(self.added.subject).to(be_none)

        with it("should tell the chat what the node is"):
            expect(self.added.prompt).to(equal(f"Comment on {ORDER_CLASS}: split this class\nclean-engineering class Order, in {ORDER_FILE}"))

    with context("that a comment is added to about a violation on a node"):
        with before.each:
            self.comments.add(practice="clean-engineering", path=ORDER_CLASS, text="drop the comment", subject=VIOLATION.anchor, about=VIOLATION.about)
            self.added = self.comments.every[0]

        with it("should still have its node"):
            expect(self.added.node.path).to(equal(ORDER_CLASS))

        with it("should be addressed by its subject"):
            expect(self.added.anchor).to(equal(VIOLATION.anchor))

    with context("that a comment is added to about a ticket, on no node"):
        with before.each:
            self.comments.add(practice="", path="", text="split this ticket", subject=TICKET.anchor, about=TICKET.about)
            self.added = self.comments.every[0]

        with it("should keep it with no node"):
            expect(self.added.node).to(be_none)

        with it("should be addressed by its ticket"):
            expect(self.added.anchor).to(equal(TICKET.anchor))

        with it("should tell the chat what the ticket is"):
            expect(self.added.prompt).to(equal(f"Comment on {TICKET.anchor}: split this ticket\n{TICKET.about}"))

    with context("that a comment is added to about a violation, on no node"):
        with it("should refuse it"):
            expect(lambda: self.comments.add(practice="", path="", text="x", subject=VIOLATION.anchor, about=VIOLATION.about)).to(raise_error(NodeRequiredError))

    with context("that a comment is added to on a path no node is at"):
        with it("should refuse it"):
            expect(lambda: self.comments.add(practice="clean-engineering", path="src/checkout/gone.py/Gone", text="x")).to(raise_error(NoNodeAtPathError))

    with context("that a comment is sent"):
        with before.each:
            self.comments.add(practice="", path=ORDER_FILE, text="name the cart", start_line=6, end_line=7)
            self.sent = self.comments.every[0].send()
            self.message = data_of(Chat.load(CHAT).messages())[0]

        with it("should be sent"):
            expect(self.sent.state).to(equal("sent"))

        with it("should send the chat its prompt and the session it was written in"):
            expect(self.message["text"].splitlines()[0]).to(equal(f"{ORDER_FILE}:6-7: name the cart"))

    with context("of a chat that has not checked in"):
        with it("should list no comment"):
            expect(Chat.load(UNCHECKED_CHAT).comments.every).to(equal([]))

        with it("should refuse a comment added to them"):
            expect(lambda: Chat.load(UNCHECKED_CHAT).comments.add(practice="clean-engineering", path=ORDER_CLASS, text="x")).to(raise_error(ChatNotConnectedError))

    with context("that a comment is added to on a path no node is at, once refused"):
        with it("should keep no comment on that path"):
            try:
                self.comments.add(practice="clean-engineering", path="src/checkout/gone.py/Gone", text="x")
            except NoNodeAtPathError:
                pass
            expect(self.comments.about("src/checkout/gone.py/Gone")).to(equal([]))

    with context("with a comment on lines whose file has lines added above them before it is sent"):
        with before.each:
            self.comments.add(practice="", path=ORDER_FILE, text=NAME_THE_CART, start_line=6, end_line=7)
            self.session.session_files.texts[ORDER_FILE] = TWO_LINES_ABOVE + ORDER_TEXT

        with it("should mark the lines that hold its text now"):
            expect([comment.anchor for comment in self.comments.on(ORDER_FILE)]).to(equal([MOVED_ANCHOR]))

        with it("should send the chat the lines that hold its text now"):
            Comment.load(CHAT, MOVED_ANCHOR).send()
            expect(data_of(Chat.load(CHAT).messages())[0]["text"].splitlines()[:2]).to(equal([f"{ORDER_FILE}:8-9: {NAME_THE_CART}", "> 8 | # order line 6"]))

    with context("with a comment on lines whose file is renamed before it is sent"):
        with before.each:
            self.comments.add(practice="", path=ORDER_FILE, text=NAME_THE_CART, start_line=6, end_line=7)
            del self.session.session_files.texts[ORDER_FILE]

        with it("should refuse to send it, naming the file it is on"):
            expect(lambda: Comment.load(CHAT, ON_PLACE).send()).to(raise_error(FileCommentNoLongerOnItsLinesError, f"{ON_PLACE} is on {ORDER_FILE}, which no longer holds its lines; comment on the file as it reads now"))

        with it("should refuse to send it with every comment not sent"):
            expect(lambda: self.comments.send_all()).to(raise_error(FileCommentNoLongerOnItsLinesError))

        with it("should keep it not sent"):
            try:
                self.comments.send_all()
            except FileCommentNoLongerOnItsLinesError:
                pass
            expect([comment.state for comment in self.comments.every]).to(equal(["not_sent"]))

    with context("with a comment on lines that are rewritten before it is sent"):
        with before.each:
            self.comments.add(practice="", path=ORDER_FILE, text=NAME_THE_CART, start_line=6, end_line=7)
            self.session.session_files.texts[ORDER_FILE] = ORDER_TEXT.replace("# order line 6\n", "# rewritten\n")

        with it("should refuse to send it"):
            expect(lambda: Comment.load(CHAT, ON_PLACE).send()).to(raise_error(FileCommentNoLongerOnItsLinesError))

    # A comment the chat refused, then followed by more messages than the chat keeps (ember-01): the refusal stays, so
    # the comment reads not sent and is never cleared as processed.
    with context("with a comment the chat refused, followed by more messages than the chat keeps"):
        with before.each:
            self.comments.add(practice="", path=ORDER_FILE, text=NAME_THE_CART, start_line=6, end_line=7)
            Comment.load(CHAT, ON_PLACE).send()
            Chat.kept_messages = 3
            # A refused message waits again for the chat's turn to end, and fails only once refused MOST_REFUSALS times.
            self.clock = [time.time()]
            Chat.clock = staticmethod(lambda: self.clock[0])
            chat = Chat.load(CHAT)
            refused = data_of(chat.check_in(is_busy=False))[0]["message"]
            for _ in range(MOST_REFUSALS):
                chat.confirm(message=refused, is_shown=False, reason="a Stop stands")
                self.clock[0] += REDELIVER_SECONDS
                chat.check_in(is_busy=False)
            for _ in range(chat.kept_messages + 1):
                chat.send(kind="refresh", text="practices")
                for taken in data_of(chat.check_in(is_busy=False)):
                    chat.confirm(message=taken["message"], is_shown=True)
                    chat.finish(message=taken["message"])
            chat.check_in(is_busy=False)

        with after.each:
            Chat.clock = staticmethod(time.time)
            Chat.kept_messages = KEPT_MESSAGES

        with it("should still read not sent"):
            expect([comment.state for comment in self.comments.every]).to(equal(["not_sent"]))

    # The guidance panel shows how many comments are not sent and how many the chat has processed, as Comments answers
    # them (card 992fec96083f), so no page counts them by itself.
    with context("with one comment processed and one not sent, counted for the guidance panel"):
        with before.each:
            self.comments.add(practice="", path=ORDER_FILE, text=NAME_THE_CART, start_line=6, end_line=7)
            Comment.load(CHAT, ON_PLACE).send()
            chat = Chat.load(CHAT)
            taken = data_of(chat.check_in(is_busy=False))
            chat.confirm(message=taken[0]["message"], is_shown=True)
            chat.check_in(is_busy=True)
            chat.check_in(is_busy=False)
            self.comments.add(practice="", path=ORDER_FILE, text="name the order", start_line=12, end_line=13)

        with it("should count the comment not sent yet"):
            expect(self.comments.not_sent.count).to(equal(1))

        with it("should count the comment the chat has processed"):
            expect(self.comments.processed.count).to(equal(1))

        with it("should say each comment on lines is on the lines its anchor names"):
            expect([comment.on for comment in self.comments.every]).to(equal([comment.anchor for comment in self.comments.every]))

        with it("should clear the processed one, keeping the one not sent"):
            expect([comment.anchor for comment in self.comments.clear().every]).to(equal([f"{ORDER_FILE}:L12-L13"]))

    # Card b4ff53a63098, step 5 (c): the Files app read the comments again every two seconds while one was with a chat;
    # it holds one waiting call instead, answered as soon as the comments change, as the guidance selection's is.
    with context("that a page waits on"):
        with before.each:
            self.comments.add(practice="", path=ORDER_FILE, text=NAME_THE_CART, start_line=6, end_line=7)
            self.read = self.comments.show().version

        with it("should say what they read as"):
            expect(self.read != 0).to(equal(True))

        with context("changed since the page read them"):
            with it("should answer at once with the comments as they read now"):
                self.comments.add(practice="", path="", text="split this", subject=TICKET.anchor, about=TICKET.about)
                started = time.monotonic()
                answered = self.comments.show_after(self.read)
                expect([time.monotonic() - started < 1, answered.version != self.read]).to(equal([True, True]))

        with context("not changed since the page read them"):
            with it("should answer with them unchanged once the wait ends"):
                started = time.monotonic()
                answered = self.comments.show_after(self.read, wait_seconds=0.05)
                expect([answered.version, time.monotonic() - started >= 0.05]).to(equal([self.read, True]))

        with context("with the comment sent and worked on by the chat"):
            with before.each:
                Comment.load(CHAT, ON_PLACE).send()
                self.read = self.comments.show().version
                chat = Chat.load(CHAT)
                taken = data_of(chat.check_in(is_busy=False))
                chat.confirm(message=taken[0]["message"], is_shown=True)
                chat.check_in(is_busy=True)
                chat.check_in(is_busy=False)
                self.answered = self.comments.show_after(self.read, wait_seconds=0.05)

            with it("should answer with the comment processed"):
                expect([comment.state for comment in self.answered.every]).to(equal(["processed"]))

            with it("should answer that they read as something new"):
                expect(self.answered.version != self.read).to(equal(True))
