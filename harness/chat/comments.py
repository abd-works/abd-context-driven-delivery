"""The comments a person wrote for one chat, on any pane: lines selected in the Files app, a node of the knowledge graph, a
violation in a report, a ticket. Each comment is on a knowledge graph node, kept in the chat's own folder, and sent to
the chat for its agent to act on. A comment is not sent, then sent, then processed once the chat's turn that worked on it
has ended; its state is read from the chat's message, never kept on the comment."""

from __future__ import annotations

from contextlib import AbstractContextManager
import threading
import time
import zlib
from typing import TYPE_CHECKING, Literal, TypedDict

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.tool_call import SESSION_OPENING, SessionOpening
from harness.chat.chat import DONE, FAILED, Chat, ChatNotConnectedError
from harness.chat.file_range import LineSpan, Range
from harness.installation.data_class import data_field, identity, language_adapter
from harness.installation.json_file import JsonFile
from harness.mcp.mcp_annotations import idempotent, long_call, mcp, waits_for_news
from harness.process.whole_path import whole_path

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.guidance.worked_session import WorkedSession

COMMENTS_FILE = "comments.json"
# How long a page's waiting read of the comments is held before it is answered with them unchanged, and how often it
# looks whether another process wrote them while it waits; a write this server makes wakes it at once.
COMMENTS_WAIT_SECONDS = 25.0
COMMENTS_CHECK_SECONDS = 1.0
_COMMENTS_WRITTEN = threading.Condition()
# What parts the fixes of two broken places on the same lines in their one comment.
_BETWEEN_FIXES = "\n\n"
# A chat's message moves on once the chat is done with it; a failed one never reached the chat.
_UNDELIVERED = (FAILED,)


class CommentState:
    """The states a comment can be in."""

    NOT_SENT = "not_sent"
    SENT = "sent"
    PROCESSED = "processed"


CommentStateName = Literal["not_sent", "sent", "processed"]


class CommentRecord(TypedDict, total=False):
    """One comment as comments.json holds it: the node it is on, by its practice and path; its words; the lines it is on
    and what they held, or the subject it is about; and the message and file text it was sent with."""

    practice: str
    node: str
    text: str
    path: str
    start_line: int
    end_line: int
    selected_text: str
    subject: str
    about: str
    message: str
    sent_text: str


class CommentNotFoundError(LookupError):
    """A comment asked for that the chat's comments no longer hold, such as one deleted on another page."""

    def __init__(self, anchor: str) -> None:
        super().__init__(f"no comment at {anchor}")
        self.anchor = anchor


class FileCommentNoLongerOnItsLinesError(LookupError):
    """A comment on lines of a file sent once the file no longer holds the text it was written on, anywhere: sending it
    would point the chat at lines that say something else, so the person comments again on the file as it reads now."""

    def __init__(self, anchor: str, path: str) -> None:
        super().__init__(f"{anchor} is on {path}, which no longer holds its lines; comment on the file as it reads now")
        self.anchor = anchor
        self.path = path


class NoNodeAtPathError(LookupError):
    """A comment asked for on a path no node of the practice is at now, such as a node removed since the pane drew it:
    a comment on no node would be sent to the chat about nothing."""

    def __init__(self, practice: str, path: str) -> None:
        super().__init__(f"no node of {practice} is at {path}, so the comment was not kept")
        self.practice = practice
        self.path = path


class NoNodeOnLinesError(LookupError):
    """A comment asked for on lines no practice reads a node from, such as plain notes: those lines have no node, and a
    comment is always on one."""

    def __init__(self, anchor: str) -> None:
        super().__init__(f"no node of any practice is on {anchor}, so the comment was not kept")
        self.anchor = anchor


class NodeRequiredError(ValueError):
    """A comment asked for on no node that is not about a ticket: every comment but a ticket's is on a node, so the
    chat is told where to act."""

    def __init__(self, subject: str) -> None:
        super().__init__(f"a comment on no node must be about a ticket, not {subject or 'nothing'}")
        self.subject = subject


class SelectionAndSubjectError(ValueError):
    """A comment asked for on a text selection and about a subject at once: a comment is on lines or about a subject on
    its node, never both."""

    def __init__(self, anchor: str, subject: str) -> None:
        super().__init__(f"a comment is on lines ({anchor}) or about a subject ({subject}), not both")
        self.anchor = anchor
        self.subject = subject


class CommentSubject:
    """What a SubjectComment is about, such as a violation in a report on its node, or a ticket on the board, which is
    on no node: the anchor that names it, one comment to each, and the words that tell the chat what it is, which the
    object it names writes."""

    # How a ticket's anchor starts: a comment about a ticket is the one comment on no node.
    TICKET = "ticket "

    def __init__(self, anchor: str, about: str) -> None:
        self._anchor = anchor
        self._about = about

    @classmethod
    def of_ticket(cls, name: str, about: str) -> CommentSubject:
        """What a comment about the ticket called name is on, and about, the words that tell the chat what it is."""
        return cls(f"{cls.TICKET}{name}", about)

    @property
    def is_ticket(self) -> bool:
        """Whether the subject is a ticket, which a comment may be about on no node."""
        return self._anchor.startswith(self.TICKET)

    @property
    @data_field
    def anchor(self) -> str:
        """What the comment is about, such as ticket checkout-flow."""
        return self._anchor

    @property
    @data_field
    def about(self) -> str:
        """What the chat is told the subject is, a line at a time."""
        return self._about

    @classmethod
    def from_node(cls, node: Node, written_in: str) -> CommentSubject:
        """The words of a comment on node alone: its path, and its practice, kind, name and written_in, the file it is
        written in named from the project, when it is written in one."""
        where = f", in {written_in}" if written_in else ""
        return cls(node.path, f"{node.practice_key} {node.type_label} {node.name}{where}")


class _Sending:
    """Where a comment was sent: the message it went in, in its chat's mailbox, and the whole file's text as it read
    then; empty before it is sent."""

    def __init__(self, message: str = "", sent_text: str = "") -> None:
        self.message = message
        self.sent_text = sent_text


@agent_toolset
class Comment:
    """Its kinds, FileComment and SubjectComment, give its anchor, prompt and record; Comment is not abstract in Python, because the tools it publishes make a blank one when they are installed. One comment for the chat, always on a knowledge graph node, kept by the node's practice and path and asked of the
    graph each time it is read."""

    def __init__(self, comments: Comments, node: Node | None, text: str) -> None:
        self._comments = comments
        self._practice = node.practice_key if node is not None else ""
        self._node_path = node.path if node is not None else ""
        self._text = text
        self._sending = _Sending()

    @classmethod
    @tool_subject
    def load(cls, chat: str, anchor: str) -> FileComment | SubjectComment:
        """The comment of chat, a chat's id, at anchor."""
        return Chat.load(chat).comments.at(anchor)

    @property
    def comments(self) -> Comments:
        return self._comments

    @property
    def node(self) -> Node | None:
        """The node the comment is on, as the graph holds it now; none for a comment about a ticket, which is on no
        node; refused once no node is at its path."""
        if not self._node_path:
            return None
        found = self._comments.session.session_graph.node_at(self._practice, self._node_path)
        if found is None:
            raise NoNodeAtPathError(self._practice, self._node_path)
        return found

    @property
    @data_field
    def node_path(self) -> str:
        """The path of the node the comment is on, which every pane names it by; empty for a comment about a ticket."""
        return self._node_path

    @property
    @data_field
    def practice(self) -> str:
        """The practice of the node the comment is on."""
        return self._practice

    @property
    @data_field
    def text(self) -> str:
        return self._text

    @property
    def anchor(self) -> str:
        raise NotImplementedError(type(self).__name__)

    @property
    def prompt(self) -> str:
        raise NotImplementedError(type(self).__name__)

    @property
    def path(self) -> str:
        """The file the comment is on, named from the project; empty for a comment on no lines."""
        return ""

    @property
    @data_field
    def state(self) -> CommentStateName:
        """Not sent until the chat has its message; then sent, until the chat's turn that worked on it ended, or the
        chat forgot it once handled; a message the chat could not show leaves the comment not sent."""
        if not self._sending.message:
            return CommentState.NOT_SENT
        sent = self._comments.chat.mailbox.message(self._sending.message)
        if sent is None or sent.state == DONE:
            return CommentState.PROCESSED
        return CommentState.NOT_SENT if sent.state in _UNDELIVERED else CommentState.SENT

    @mcp
    @agent_tool
    @noSessionLog
    def send(self) -> FileComment | SubjectComment:
        """Send this comment to its chat in one message holding its prompt and the session it was written in, for the person to review; refused while the chat is not connected, and the comment stays not sent. A comment on lines moves with them when lines are added or removed above it, and is refused once its file no longer holds them. Returns the comment as sent."""
        with self._comments.changing():
            self._comments.sent([self._comments.at(self.anchor)])
        return self._comments.at(self.anchor)

    @mcp
    @agent_tool
    @noSessionLog
    def edit(self, text: str) -> FileComment | SubjectComment:
        """Change the words of this comment to text, keeping its node and lines; the edited comment is not sent, so the chat is sent the new words. Returns the comment as edited."""
        with self._comments.changing():
            held = self._comments.at(self.anchor)
            self._comments.save([held._reworded(text) if comment.anchor == held.anchor else comment for comment in self._comments.every])
        return self._comments.at(self.anchor)

    @mcp
    @agent_tool
    @noSessionLog
    def delete(self) -> Comments:
        """Delete this comment from its chat's comments. Returns the comments left."""
        with self._comments.changing():
            anchor = self._comments.at(self.anchor).anchor
            self._comments.save([comment for comment in self._comments.every if comment.anchor != anchor])
        return self._comments

    def _reworded(self, text: str) -> FileComment | SubjectComment:
        """This comment on the same node and place, saying text, not sent."""
        raise NotImplementedError(type(self).__name__)

    def _sent_in(self, sending: _Sending) -> FileComment | SubjectComment:
        """This comment, sent as sending says."""
        raise NotImplementedError(type(self).__name__)

    @property
    def _record(self) -> CommentRecord:
        raise NotImplementedError(type(self).__name__)

    def _copied(self, into: Comment, sending: _Sending) -> Comment:
        into._comments = self._comments
        into._practice = self._practice
        into._node_path = self._node_path
        into._sending = sending
        return into

    @property
    def _kept_record(self) -> CommentRecord:
        return {
            "practice": self._practice,
            "node": self._node_path,
            "text": self._text,
            "message": self._sending.message,
            "sent_text": self._sending.sent_text,
        }

    @staticmethod
    def _from_record(comments: Comments, record: CommentRecord) -> FileComment | SubjectComment:
        """The comment record holds: on lines of a file when it names a file, else on its node."""
        sending = _Sending(record.get("message", ""), record.get("sent_text", ""))
        place = _NodePlace(record["practice"], record["node"])
        if "path" in record:
            range = Range(record["path"], LineSpan(record["start_line"], record["end_line"]), record["selected_text"])
            return FileComment(comments, place, record["text"], range)._sent_in(sending)
        subject = CommentSubject(record["subject"], record.get("about", "")) if "subject" in record else None
        return SubjectComment(comments, place, record["text"], subject)._sent_in(sending)


class _NodePlace:
    """A node as a kept comment names it, by its practice and path, until the graph is asked for it."""

    def __init__(self, practice_key: str, path: str) -> None:
        self.practice_key = practice_key
        self.path = path


class FileComment(Comment):
    """A comment on a text selection: a range of lines of a file, with the text those lines held when it was written,
    on the innermost node whose lines hold that range."""

    def __init__(self, comments: Comments, node: Node, text: str, range: Range) -> None:
        super().__init__(comments, node, text)
        self._range = range

    @property
    @data_field
    def anchor(self) -> str:
        """The lines the comment is on, such as src/checkout/order.py:L12-L14: one comment per range of a file."""
        return self._range.anchor

    @property
    @data_field
    def range(self) -> Range:
        return self._range

    @property
    def path(self) -> str:
        return self._range.path

    @property
    @data_field
    def on(self) -> str:
        """What a person reads the comment as being on: the lines it is on."""
        return self.anchor

    @property
    def prompt(self) -> str:
        """The file and lines with the comment, then each line of the range marked >."""
        return "\n".join([f"{self.path}:{self._range.start_line}-{self._range.end_line}: {self._text}", *self._range.quoted])

    @property
    def sent_text(self) -> str:
        """The whole file's text as it read when the comment was sent; empty before."""
        return self._sending.sent_text

    def found_in(self, text: str | None) -> FileComment | None:
        """This comment on the lines of its file as it reads now, text, that hold what it was written on: moved with
        them when lines were added or removed above it; none once the file is gone (text none) or holds it nowhere."""
        found = self._range.found_in(text) if text is not None else None
        if found is None:
            return None
        return self._copied(FileComment(self._comments, _NodePlace(self._practice, self._node_path), self._text, found), self._sending)

    def _reworded(self, text: str) -> FileComment:
        return FileComment(self._comments, _NodePlace(self._practice, self._node_path), text, self._range)

    def _sent_in(self, sending: _Sending) -> FileComment:
        return self._copied(FileComment(self._comments, _NodePlace(self._practice, self._node_path), self._text, self._range), sending)

    @property
    def _record(self) -> CommentRecord:
        return {
            **self._kept_record,
            "path": self.path,
            "start_line": self._range.start_line,
            "end_line": self._range.end_line,
            "selected_text": self._range.content,
        }


class SubjectComment(Comment):
    """A comment on a node of any practice, as a pane names it by its path, about a subject on that node when it has
    one, a violation; or about a ticket, on no node."""

    def __init__(self, comments: Comments, node: Node | None, text: str, subject: CommentSubject | None = None) -> None:
        super().__init__(comments, node, text)
        self._subject = subject

    @property
    @data_field
    def subject(self) -> CommentSubject | None:
        return self._subject

    @property
    @data_field
    def anchor(self) -> str:
        """Its subject's anchor when it has one, else its node's path."""
        return self._subject.anchor if self._subject is not None else self._node_path

    @property
    @data_field
    def on(self) -> str:
        """What a person reads the comment as being on: what its subject says it is, or its anchor."""
        return (self._subject.about if self._subject is not None else "") or self.anchor

    @property
    def prompt(self) -> str:
        """The comment on its anchor, then what its subject is, or what its node is."""
        about = self._subject.about if self._subject is not None else self._node_about
        return "\n".join(line for line in [f"Comment on {self.anchor}: {self._text}", about] if line)

    @property
    def _node_about(self) -> str:
        node = self.node
        written = node.written_files
        written_in = self._comments.session.paths.from_project(written[0]) if written else ""
        return CommentSubject.from_node(node, written_in).about

    def _reworded(self, text: str) -> SubjectComment:
        return SubjectComment(self._comments, _NodePlace(self._practice, self._node_path), text, self._subject)

    def _sent_in(self, sending: _Sending) -> SubjectComment:
        return self._copied(SubjectComment(self._comments, _NodePlace(self._practice, self._node_path), self._text, self._subject), sending)

    @property
    def _record(self) -> CommentRecord:
        subject: CommentRecord = {"subject": self._subject.anchor, "about": self._subject.about} if self._subject is not None else {}
        return {**self._kept_record, **subject}


@identity("chat_id")
@language_adapter(language="typescript")
@agent_toolset
class Comments:
    """The comments a person wrote for one chat, kept in the chat's own folder, so they stay when a page reloads. A
    comment's file and node are read through the session the chat's folder has open."""

    # How a chat's folder finds the session it has open; a spec opens its own.
    opening: SessionOpening = SESSION_OPENING

    def __init__(self, chat: Chat, keeping: Literal["every", "not_sent", "processed"] = "every") -> None:
        self._chat = chat
        self._keeping = keeping

    @classmethod
    @tool_subject
    def load(cls, chat: str) -> Comments:
        """The comments of chat, a chat's id."""
        return Chat.load(chat).comments

    @property
    def chat(self) -> Chat:
        return self._chat

    @property
    @data_field
    def chat_id(self) -> str:
        return self._chat.id

    @property
    def session(self) -> WorkedSession:
        """The session the chat's folder has open; a chat that has not checked in has no folder, and is refused."""
        folder = self._chat.folder
        session = self.opening.saved_in(folder) if folder else None
        if session is None:
            raise ChatNotConnectedError(self._chat.id)
        return session  # type: ignore[return-value]

    # Keeping the Comments

    @property
    @data_field
    def every(self) -> list[FileComment | SubjectComment]:
        """Every comment, in the order written; a comment on lines on the lines that hold its text now, or where it was
        written once its file no longer holds it."""
        kept = self._kept()
        if self._keeping == "every":
            return kept
        return [comment for comment in kept if comment.state == self._keeping]

    def __getitem__(self, index: int) -> FileComment | SubjectComment:
        return self.every[index]

    @property
    @data_field
    def count(self) -> int:
        return len(self.every)

    def at(self, anchor: str) -> FileComment | SubjectComment:
        """The comment at anchor; refused once none is."""
        found = next((comment for comment in self._kept() if comment.anchor == anchor), None)
        if found is None:
            raise CommentNotFoundError(anchor)
        return found

    def add_on(self, node: Node | None, text: str, selection: Range | None = None, subject: CommentSubject | None = None) -> FileComment | SubjectComment:
        """A comment on node: on the lines selection names, when given, else on node about subject, when given. A new
        comment on the same lines, or the same node and subject, replaces the one there. Refused for a selection and a
        subject together, and for no node unless subject is a ticket."""
        if selection is not None and subject is not None:
            raise SelectionAndSubjectError(selection.anchor, subject.anchor)
        if node is None and (subject is None or not subject.is_ticket):
            raise NodeRequiredError(subject.anchor if subject is not None else "")
        added: FileComment | SubjectComment = FileComment(self, node, text, selection) if selection is not None else SubjectComment(self, node, text, subject)
        with self.changing():
            self.save([*(comment for comment in self._kept() if comment.anchor != added.anchor), added])
        return added

    @mcp
    @agent_tool
    @noSessionLog
    def add(self, practice: str, path: str, text: str, start_line: int = 0, end_line: int = 0, subject: str = "", about: str = "") -> Comments:
        """Comment text for the chat. With start_line and end_line, on those lines of path, a file named from the project, keeping what they hold now, on the innermost node whose lines hold them; lines no practice reads a node from are refused (*NoNodeOnLines*). Without them, on the node of practice at path, as any pane draws it, such as stories at sell-books/fill-cart/add-book-to-cart, refused when no node is at it now (*NoNodeAtPath*); with subject, about that subject on the node, such as a violation, about saying what it is. A ticket's comment, such as subject ticket checkout-flow, is on no node: leave practice and path empty; any other comment on no path is refused (*NodeRequired*). Lines and a subject together are refused. A new comment on the same lines, or the same node and subject, replaces the one there. Returns every comment, the new one last."""
        session = self.session
        if start_line or end_line:
            if subject:
                raise SelectionAndSubjectError(f"{path}:L{start_line}-L{end_line}", subject)
            selection = Range.of_text(path, session.session_files.read(path).text, LineSpan(start_line, end_line))
            self.add_on(self._node_on(selection), text, selection)
            return self
        named = CommentSubject(subject, about) if subject else None
        if not path:
            self.add_on(None, text, subject=named)
            return self
        node = session.session_graph.node_at(practice, path)
        if node is None:
            raise NoNodeAtPathError(practice, path)
        self.add_on(node, text, subject=named)
        return self

    @property
    @data_field
    def version(self) -> int:
        """What the comments read as now, as one number that changes whenever they do; 0 while there are none."""
        every = self.every
        return zlib.crc32(repr([(comment.anchor, comment.text, comment.state) for comment in every]).encode("utf-8")) if every else 0

    @idempotent
    @waits_for_news
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def show_after(self, version: int, wait_seconds: float = COMMENTS_WAIT_SECONDS) -> Comments:
        """Return the chat's comments once they read other than at version: at once when they already do, else as soon as they change, looked at again each second and at once on a write this server makes, else after wait_seconds with them unchanged. A page holds one such call open while a comment is with the chat, in place of reading them on a timer. The thread holds no interpreter while it waits."""
        deadline = time.monotonic() + wait_seconds
        while self.version == version and time.monotonic() < deadline:
            with THREAD_WAITS.waiting(), _COMMENTS_WRITTEN:
                _COMMENTS_WRITTEN.wait(min(COMMENTS_CHECK_SECONDS, max(0.0, deadline - time.monotonic())))
        return self

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def show(self) -> Comments:
        """Return every comment of the chat, on lines of files and on nodes, each with whether it is not sent, sent, or processed."""
        return self

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def on(self, path: str) -> list[FileComment]:
        """List the comments on lines of path, a file named from the project, each with the lines it is on and whether it is not sent, sent, or processed."""
        return [comment for comment in self.every if isinstance(comment, FileComment) and comment.path == path]

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def about(self, subject: str) -> list[SubjectComment]:
        """List the comments about subject, such as ticket checkout-flow, as its comment_subject names it, or on the node at subject when it is a node's path, each with whether it is not sent, sent, or processed."""
        return [comment for comment in self.every if isinstance(comment, SubjectComment) and comment.anchor == subject]

    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def fix(self, path: str, rule: str = "", cross_file: bool = False) -> Comments:
        """Comment on each place in path, a file named from the project, that a rule breaks, in the words Fix this one comments with, then send those comments to the chat in one prompt for the person to review: only the places of rule when one is named, else every broken place. Places on the same lines share one comment. With cross_file, the rules only the whole working copy finds count too. Nothing is sent when no such place is broken. Returns every comment."""
        broken = [found for found in self.session.file(path, rules=True, cross_file=cross_file).violations if not rule or found.violation.rule == rule]
        by_lines: dict[tuple[int, int], tuple[Range, list[str]]] = {}
        for found in broken:
            by_lines.setdefault((found.range.start_line, found.range.end_line), (found.range, []))[1].append(found.correction_comment)
        fixes = [FileComment(self, self._node_on(range), _BETWEEN_FIXES.join(words), range) for range, words in by_lines.values()]
        if not fixes:
            return self
        anchors = {fix.anchor for fix in fixes}
        with self.changing():
            self.save([*(comment for comment in self._kept() if comment.anchor not in anchors), *fixes])
            self.sent([self.at(anchor) for anchor in anchors])
        return self

    # Sending Them

    @property
    def not_sent(self) -> Comments:
        """The comments no chat has been sent yet: what Send all sends."""
        return Comments(self._chat, CommentState.NOT_SENT)

    @mcp
    @agent_tool
    @noSessionLog
    def send_all(self) -> Comments:
        """Send every comment not sent yet to the chat in one prompt; the comments already sent are not sent again. Returns every comment."""
        with self.changing():
            not_sent = [comment for comment in self._kept() if comment.state == CommentState.NOT_SENT]
            if not_sent:
                self.sent(not_sent)
        return Comments(self._chat)

    # Clearing the Processed

    @property
    def processed(self) -> Comments:
        """The comments the chat has worked on: what Clear processed deletes."""
        return Comments(self._chat, CommentState.PROCESSED)

    @mcp
    @agent_tool
    @noSessionLog
    def clear(self) -> Comments:
        """Delete the comments the chat has processed, keeping the ones not sent or still sent. Returns every comment left."""
        with self.changing():
            self.save([comment for comment in self._kept() if comment.state != CommentState.PROCESSED])
        return Comments(self._chat)

    # Kept in the chat's folder

    def sent(self, sending: list[FileComment | SubjectComment]) -> None:
        """Put the comments in one message in the chat's mailbox, then keep each as sent in it, with its file's text as it
        reads now; a chat that is not connected refuses the message, and the comments stay not sent. A comment on lines
        its file no longer holds is refused before anything is put."""
        session = self.session
        texts = self._texts_of(sending)
        lost = next((comment for comment in sending if isinstance(comment, FileComment) and comment.found_in(texts[comment.path]) is None), None)
        if lost is not None:
            raise FileCommentNoLongerOnItsLinesError(lost.anchor, lost.path)
        prompt = "\n\n".join([*(comment.prompt for comment in sending), f"session={session.session_file_from_project}"])
        message = self._chat.mailbox.put(session.sessions.fix_sending.kind, prompt).message
        anchors = {comment.anchor for comment in sending}
        self.save([comment._sent_in(_Sending(message, texts.get(comment.path) or "")) if comment.anchor in anchors else comment for comment in self._kept()])

    def changing(self) -> AbstractContextManager[None]:
        """Hold the chat's comments for one change, from its read to its write: the board, the Files app and an agent's
        fix change one chat's comments from several processes."""
        return self._file.held()

    def save(self, comments: list[FileComment | SubjectComment]) -> None:
        self._file.write({"comments": [comment._record for comment in comments]})
        with _COMMENTS_WRITTEN:
            _COMMENTS_WRITTEN.notify_all()

    def _kept(self) -> list[FileComment | SubjectComment]:
        records = self._file.read().get("comments", []) if self._file.path.is_file() else []
        written = [Comment._from_record(self, record) for record in records]
        if not any(isinstance(comment, FileComment) for comment in written):
            return written
        texts = self._texts_of(written)
        return [(comment.found_in(texts[comment.path]) or comment) if isinstance(comment, FileComment) else comment for comment in written]

    def _texts_of(self, comments: list[FileComment | SubjectComment]) -> dict[str, str | None]:
        """Each file the comments are on as it reads now, read once however many comments are on it; none for a file
        that is gone."""
        paths = {comment.path for comment in comments if comment.path}
        if not paths:
            return {}
        files = self.session.session_files
        return {path: (read.text if read.exists else None) for path in paths for read in [files.read(path)]}

    def _node_on(self, selection: Range) -> Node:
        """The innermost node whose lines hold selection, in the session's graph; refused when no node is on them."""
        session = self.session
        file = whole_path(session.paths.path_named(selection.path))
        holding = [
            node for node in session.graph.nodes()
            if node.source is not None and node.written_files and whole_path(node.written_files[0]) == file
            and node.source.start_line <= selection.start_line and selection.end_line <= node.source.end_line
        ]
        if not holding:
            raise NoNodeOnLinesError(selection.anchor)
        return min(holding, key=lambda node: node.source.end_line - node.source.start_line)

    @property
    def _file(self) -> JsonFile:
        return JsonFile(self._chat.own_folder / COMMENTS_FILE)
