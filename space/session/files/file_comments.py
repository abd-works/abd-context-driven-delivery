"""A session's comments: what a person wrote on lines of a file in the viewer, or on something the board shows, such as a
violation in a report or a ticket, kept in the session's work folder, and sent to a chat for the agent to act on. A
comment is not sent, then sent, then processed once the chat's turn that worked on it has ended."""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextlib import AbstractContextManager
import threading
import time
import zlib
from pathlib import Path
from typing import TYPE_CHECKING, Literal, TypedDict

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.thread_waits import THREAD_WAITS
from harness.agent_tools.agent_tools import noSessionLog, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.chat.chat import DONE, FAILED, Chat
from harness.installation.data_class import data_field, identity, language_adapter
from harness.installation.json_file import JsonFile
from harness.mcp.mcp_annotations import idempotent, long_call, mcp, waits_for_news
from space.session.files.file_range import LineSpan, Range

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from space.session.files.file_manager import FileText
    from space.session.files.session_file import FileViolation
    from space.session.session import Session

COMMENTS_FILE = "file-comments.json"
# How long a page's waiting read of the comments is held before it is answered with them unchanged, and how often it
# looks whether another process wrote them while it waits; a write this server makes wakes it at once.
COMMENTS_WAIT_SECONDS = 25.0
COMMENTS_CHECK_SECONDS = 1.0
_COMMENTS_WRITTEN = threading.Condition()
NOT_SENT = "not_sent"
SENT = "sent"
PROCESSED = "processed"
FileCommentState = Literal["not_sent", "sent", "processed"]


class CommentRecord(TypedDict, total=False):
    """One comment as file-comments.json holds it: the lines it is on and what they held, or the anchor and words of
    what else it is on, its words, and the chat, message, and file text it was sent with."""

    subject: str
    about: str
    path: str
    start_line: int
    end_line: int
    selected_text: str
    text: str
    chat: str
    message: str
    sent_text: str


# A chat's message moves on once the chat is done with it; a failed one never reached the chat.
_UNDELIVERED = (FAILED,)


class FileCommentNotFoundError(LookupError):
    """A comment named by an anchor the session's file comments do not hold, such as one deleted on another page."""

    def __init__(self, anchor: str) -> None:
        super().__init__(f"no file comment at {anchor}")
        self.anchor = anchor


class FileCommentNoLongerOnItsLinesError(LookupError):
    """A comment on lines of a file sent once the file no longer holds the text it was written on, anywhere: the file
    was renamed or deleted, or those lines were rewritten. Sending it would point the chat at lines that say something
    else, or at a file that is not there, so the person comments again on the file as it reads now."""

    def __init__(self, anchor: str, path: str) -> None:
        super().__init__(f"{anchor} is on {path}, which no longer holds its lines; comment on the file as it reads now")
        self.anchor = anchor
        self.path = path


class NoNodeAtPathError(LookupError):
    """A comment was asked for on a node at a path no node of the practice is at now, such as one removed since the
    pane drew it: a comment kept on a path no node is at would be sent to a chat about nothing."""

    def __init__(self, practice: str, path: str) -> None:
        super().__init__(f"no node of {practice} is at {path}, so the comment was not kept")
        self.practice = practice
        self.path = path


class CommentSending:
    """Where a comment was sent: the chat, the message it went in, and the whole file's text as it read then; empty
    before it is sent."""

    def __init__(self, chat: str = "", message: str = "", sent_text: str = "") -> None:
        self.chat = chat
        self.message = message
        self.sent_text = sent_text


class Comment(ABC):
    """What every comment holds, whatever it is on: its words, and the chat and message it was sent in once it is sent."""

    # A comment's state is read from the chat's message, never kept twice: sent until the chat is done with the message.

    def __init__(self, text: str, sending: CommentSending | None = None) -> None:
        self._text = text
        self._sending = sending or CommentSending()

    @classmethod
    def from_record(cls, record: CommentRecord) -> FileComment | SubjectComment:
        """The comment record holds: on a subject when it names one, else on lines of a file."""
        sending = CommentSending(record.get("chat", ""), record.get("message", ""), record.get("sent_text", ""))
        if "subject" in record:
            return SubjectComment(CommentSubject(record["subject"], record.get("about", "")), record["text"], sending)
        range = Range(record["path"], LineSpan(record["start_line"], record["end_line"]), record["selected_text"])
        return FileComment(range, record["text"], sending)

    @property
    @abstractmethod
    def anchor(self) -> str: ...

    @property
    def path(self) -> str:
        """The file the comment is on, named from the project; empty for a comment on no file."""
        return ""

    @property
    @abstractmethod
    def prompt(self) -> str: ...

    @property
    @abstractmethod
    def record(self) -> CommentRecord: ...

    @property
    @data_field
    def text(self) -> str:
        return self._text

    @property
    @data_field
    def state(self) -> FileCommentState:
        """Not sent until a chat queued it; then sent, until the chat's turn that worked on it ended, or the chat forgot
        it once handled; a message the chat could not show leaves the comment not sent."""
        sending = self._sending
        if not sending.message:
            return NOT_SENT
        sent = Chat.load(sending.chat).mailbox.message(sending.message)
        if sent is None or sent.state == DONE:
            return PROCESSED
        return NOT_SENT if sent.state in _UNDELIVERED else SENT

    @property
    def sent_text(self) -> str:
        """The whole file's text as it read when the comment was sent; empty before it is sent, and for a comment on no
        file. What the chat changed is told from it once the comment is processed."""
        return self._sending.sent_text

    @abstractmethod
    def reworded(self, text: str) -> FileComment | SubjectComment:
        """This comment on the same place, saying text instead, not sent: a chat that had the old words never had these."""

    @abstractmethod
    def sent_in(self, sending: CommentSending) -> FileComment | SubjectComment:
        """This comment, sent as sending says: to its chat, in its message, while its file read its text."""

    @property
    def _sending_record(self) -> CommentRecord:
        return {"text": self._text, "chat": self._sending.chat, "message": self._sending.message, "sent_text": self._sending.sent_text}


class FileComment(Comment):
    """One comment on a range of a file, with the text the range held when the comment was written; the chat and
    message it was sent in, and the whole file's text then, once it is sent."""

    def __init__(self, range: Range, text: str, sending: CommentSending | None = None) -> None:
        super().__init__(text, sending)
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
    def prompt(self) -> str:
        """What the chat reads: the file and lines with the comment, then each line of the range marked >, as the
        report's Fix marks the lines it names."""
        return "\n".join([f"{self.path}:{self._range.start_line}-{self._range.end_line}: {self._text}", *self._range.quoted])

    def reworded(self, text: str) -> FileComment:
        return FileComment(self._range, text)

    def found_in(self, file: FileText) -> FileComment | None:
        """This comment on the lines of file, its file as it reads now, that hold what it was written on: moved with
        them when lines were added or removed above it; none once the file is gone or holds that text nowhere."""
        found = self._range.found_in(file.text) if file.exists else None
        return FileComment(found, self._text, self._sending) if found is not None else None

    def sent_in(self, sending: CommentSending) -> FileComment:
        return FileComment(self._range, self._text, sending)

    @property
    def record(self) -> CommentRecord:
        return {
            "path": self.path,
            "start_line": self._range.start_line,
            "end_line": self._range.end_line,
            "selected_text": self._range.content,
            **self._sending_record,
        }

    @property
    @data_field
    def on(self) -> str:
        """What a person reads the comment as being on: the lines it is on, as its anchor names them."""
        return self.anchor


class CommentSubject:
    """Something a person comments on that is not lines of a file, such as a violation in a validation report or a
    ticket on the board: the anchor that names it, one comment to each, and the words that tell the chat what it is,
    which the object it names writes, since only that object knows its own context."""

    def __init__(self, anchor: str, about: str) -> None:
        self._anchor = anchor
        self._about = about

    @property
    @data_field
    def anchor(self) -> str:
        """What the comment is on, such as ticket checkout-flow."""
        return self._anchor

    @property
    @data_field
    def about(self) -> str:
        """What the chat is told the subject is, a line at a time: for a violation its rule, report, and place; for a
        ticket its title, stage, and text."""
        return self._about

    @classmethod
    def from_node(cls, node: Node, written_in: str) -> CommentSubject:
        """The subject of a comment on node: its path, which every pane names it by, and what the chat is told it is,
        its practice, its kind, its name and written_in, the file it is written in named from the project, when it is
        written in one."""
        where = f", in {written_in}" if written_in else ""
        return cls(node.path, f"{node.practice_key} {node.type_label} {node.name}{where}")


class SubjectComment(Comment):
    """One comment on a subject that is not lines of a file, with the words that say what the subject is as they read
    when the comment was written; the chat and message it was sent in, once it is sent."""

    def __init__(self, subject: CommentSubject, text: str, sending: CommentSending | None = None) -> None:
        super().__init__(text, sending)
        self._subject = subject

    @property
    @data_field
    def anchor(self) -> str:
        return self._subject.anchor

    @property
    @data_field
    def subject(self) -> CommentSubject:
        return self._subject

    @property
    def prompt(self) -> str:
        """What the chat reads: the comment on what its anchor names, then what the subject is."""
        return "\n".join([f"Comment on {self.anchor}: {self._text}", self._subject.about])

    def reworded(self, text: str) -> SubjectComment:
        return SubjectComment(self._subject, text)

    def sent_in(self, sending: CommentSending) -> SubjectComment:
        return SubjectComment(self._subject, self._text, sending)

    @property
    def record(self) -> CommentRecord:
        return {"subject": self.anchor, "about": self._subject.about, **self._sending_record}

    @property
    @data_field
    def on(self) -> str:
        """What a person reads the comment as being on: what its subject says it is, or its anchor when it says nothing."""
        return self._subject.about or self.anchor


@identity("session_file")
@language_adapter(language="typescript")
@agent_toolset
class FileComments:
    """Comment on lines of a session's files, send the comments to a chat, and clear the ones the chat has processed.
    The comments are kept in the session's work folder, so they stay when a page reloads."""

    def __init__(self, session: Session | None, named: str = "") -> None:
        self._session = session
        self._named = named

    @classmethod
    @tool_subject
    def load(cls, session: str, *, call: ToolCall) -> FileComments:
        """The file comments of the session whose session.json is session, a path from the project the call names; none
        for a ticket no session was made for yet, such as a backlog idea, whose comments show as none."""
        from space.session.session import SessionNotFoundError

        try:
            return call.session_named(session).file_comments
        except SessionNotFoundError:
            return cls(None, session)

    @property
    @data_field
    def session_file(self) -> str:
        return self._session.session_file_from_project if self._session is not None else self._named

    @property
    @data_field
    def comments(self) -> list[FileComment]:
        """Every comment on lines of a file, in the order written."""
        return [comment for comment in self._every if isinstance(comment, FileComment)]

    @property
    @data_field
    def subject_comments(self) -> list[SubjectComment]:
        """Every comment on a subject that is not lines of a file, such as a violation or a ticket, in the order written."""
        return [comment for comment in self._every if isinstance(comment, SubjectComment)]

    @property
    def _every(self) -> list[FileComment | SubjectComment]:
        """Every comment, on files and on subjects, in the order written; a comment on lines of a file on the lines that
        hold its text now, or where it was written once its file no longer holds it."""
        if self._session is None:
            return []
        written = [Comment.from_record(record) for record in self._file.read().get("comments", [])]
        files = self._files_of(written)
        return [(comment.found_in(files[comment.path]) or comment) if isinstance(comment, FileComment) else comment for comment in written]

    def _files_of(self, comments: list[FileComment | SubjectComment]) -> dict[str, FileText]:
        """Each file the comments are on as it reads now, read once however many comments are on it."""
        return {path: self._held_session.session_files.read(path) for path in {comment.path for comment in comments if comment.path}}

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def on(self, path: str) -> list[FileComment]:
        """List the comments on path, a file named from the project, each with the lines it is on and whether it is not sent, sent, or processed."""
        return [comment for comment in self.comments if comment.path == path]

    @property
    @data_field
    def version(self) -> int:
        """What the comments read as now, as one number that changes whenever they do: when one is written, edited or
        removed, and when a chat moves one along, such as a sent comment its turn has worked on, which is read from the
        chat and never written to the comments; 0 while there are none."""
        every = self._every if self._session is not None else []
        return zlib.crc32(repr([(comment.anchor, comment.text, comment.state) for comment in every]).encode("utf-8")) if every else 0

    @idempotent
    @waits_for_news
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def show_after(self, version: int, wait_seconds: float = COMMENTS_WAIT_SECONDS) -> FileComments:
        """Return every comment of the session once they read other than at version, as the page last read them, such as a comment a chat has worked on, now processed: at once when they already do, else as soon as they change, looked at again each second and at once on a write this server makes, else after wait_seconds with them unchanged. A page holds one such call open while a comment is with a chat, in place of reading them on a timer. The thread holds no interpreter while it waits."""
        deadline = time.monotonic() + wait_seconds
        while self.version == version and time.monotonic() < deadline:
            with THREAD_WAITS.waiting(), _COMMENTS_WRITTEN:
                _COMMENTS_WRITTEN.wait(min(COMMENTS_CHECK_SECONDS, max(0.0, deadline - time.monotonic())))
        return self

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def show(self) -> FileComments:
        """Return every comment of the session, on lines of files and on subjects such as violations and tickets, each with whether it is not sent, sent, or processed."""
        return self

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def about(self, subject: str) -> list[SubjectComment]:
        """List the comments on subject, something that is not lines of a file, such as ticket checkout-flow, as its comment_subject names it, each with whether it is not sent, sent, or processed."""
        return [comment for comment in self.subject_comments if comment.anchor == subject]

    @mcp
    @agent_tool
    @noSessionLog
    def add(self, path: str, start_line: int, end_line: int, text: str) -> FileComments:
        """Comment text on lines start_line to end_line of path, a file named from the project, keeping what those lines hold now; a new comment on the same lines replaces the one there. Returns every comment, the new one last."""
        return self._added(FileComment(self._held_session.file(path).range(start_line, end_line), text))

    @mcp
    @agent_tool
    @noSessionLog
    def add_about(self, subject: str, about: str, text: str) -> FileComments:
        """Comment text on subject, something that is not lines of a file, such as ticket checkout-flow or a violation in a report, as its comment_subject names it: the anchor subject and the words about, which say what it is and go to the chat with the comment. A new comment on the same subject replaces the one there. Returns every comment, the new one last among subject_comments."""
        return self._added(SubjectComment(CommentSubject(subject, about), text))

    def _added(self, added: FileComment | SubjectComment) -> FileComments:
        """Keep added last, in place of a comment on the same anchor."""
        with self._changing():
            self._save([*(comment for comment in self._every if comment.anchor != added.anchor), added])
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def edit(self, anchor: str, text: str) -> FileComments:
        """Change the words of the comment at anchor, such as src/checkout/order.py:L12-L14, to text, keeping its lines; the edited comment is not sent, so the chat is sent the new words. Returns every comment."""
        with self._changing():
            edited = self._held(anchor).reworded(text)
            self._save([edited if comment.anchor == anchor else comment for comment in self._every])
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def remove(self, anchor: str) -> FileComments:
        """Delete the comment at anchor, such as src/checkout/order.py:L12-L14."""
        with self._changing():
            self._save([comment for comment in self._every if comment.anchor != self._held(anchor).anchor])
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def send(self, anchor: str, chat: str) -> FileComments:
        """Send the comment at anchor to chat, a chat's id, in its prompt for the person to review, with the file, the lines, and the session; the comment is sent once the chat has it. A comment on lines moves with them when lines are added or removed above it, and is refused once its file no longer holds them (renamed, deleted, or rewritten). Returns every comment."""
        with self._changing():
            self._sent([self._held(anchor)], chat)
        return self

    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def fix(self, path: str, chat: str, rule: str = "", cross_file: bool = False) -> FileComments:
        """Comment on each place in path, a file named from the project, that a rule breaks, in the words Fix this one comments with, then send those comments to chat, a chat's id, in one prompt for the person to review: only the places of rule when one is named, as the Files app's Fix rule does, else every broken place, as its Fix all does. Places on the same lines share one comment, since a comment on lines replaces the one there. With cross_file, the rules only the whole working copy finds count too, as the file view reads them with it on. Nothing is sent when no such place is broken. Returns every comment."""
        broken = [found for found in self._held_session.file(path, rules=True, cross_file=cross_file).violations if not rule or found.violation.rule == rule]
        fixes = _fixes_by_lines(broken)
        if not fixes:
            return self
        anchors = {fix.anchor for fix in fixes}
        with self._changing():
            self._save([*(comment for comment in self._every if comment.anchor not in anchors), *fixes])
            self._sent(fixes, chat)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def send_open(self, chat: str) -> FileComments:
        """Send every comment not yet sent to chat, a chat's id, in one prompt; the comments already sent are not sent again."""
        with self._changing():
            open_comments = [comment for comment in self._every if comment.state == NOT_SENT]
            if open_comments:
                self._sent(open_comments, chat)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def clear_processed(self) -> FileComments:
        """Delete the comments the chat has processed, keeping the ones not sent or still sent."""
        with self._changing():
            self._save([comment for comment in self._every if comment.state != PROCESSED])
        return self

    def _sent(self, sending: list[FileComment | SubjectComment], chat: str) -> None:
        """Queue the comments for chat in one message, then keep each as sent in it, with its file's text as it reads
        now; a chat that is not connected refuses the message, and the comments stay not sent. The message goes into the
        chat's prompt for the person to edit and send, or straight to the chat once the repository sends fixes directly
        (*FixSending*, the guidance panel's Send directly). A comment on lines its file no longer holds is refused
        (*FileCommentNoLongerOnItsLines*) before anything is queued."""
        files = self._files_of(sending)
        lost = next((comment for comment in sending if isinstance(comment, FileComment) and comment.found_in(files[comment.path]) is None), None)
        if lost is not None:
            raise FileCommentNoLongerOnItsLinesError(lost.anchor, lost.path)
        prompt = "\n\n".join([*(comment.prompt for comment in sending), f"session={self.session_file}"])
        message = Chat.load(chat).mailbox.put(self._held_session.sessions.fix_sending.kind, prompt).message
        anchors = {comment.anchor for comment in sending}
        kept = [comment.sent_in(CommentSending(chat, message, files[comment.path].text if comment.path else "")) if comment.anchor in anchors else comment for comment in self._every]
        self._save(kept)

    def _held(self, anchor: str) -> FileComment | SubjectComment:
        found = next((comment for comment in self._every if comment.anchor == anchor), None)
        if found is None:
            raise FileCommentNotFoundError(anchor)
        return found

    def _changing(self) -> AbstractContextManager[None]:
        """Hold the session's comments for one change, from its read to its write: the board, the Files app and an
        agent's fix change one session's comments from several processes, and a change that read them before another
        wrote would write the other's comment away, or a sent comment back to not sent."""
        return self._file.held()

    def _save(self, comments: list[FileComment | SubjectComment]) -> None:
        self._file.write({"comments": [comment.record for comment in comments]})
        with _COMMENTS_WRITTEN:
            _COMMENTS_WRITTEN.notify_all()

    @property
    def _held_session(self) -> Session:
        """The session the comments are kept in; refused, by the session.json named, for a ticket with none yet."""
        if self._session is None:
            from space.session.session import SessionNotFoundError

            raise SessionNotFoundError(self._named)
        return self._session

    @property
    def _file(self) -> JsonFile:
        return JsonFile(Path(self._held_session.work_folder) / COMMENTS_FILE)

    @property
    @data_field
    def not_sent_count(self) -> int:
        """How many comments, on lines of files and on subjects, no chat has been sent yet: what Send all sends."""
        return self._counted(NOT_SENT)

    @property
    @data_field
    def processed_count(self) -> int:
        """How many comments the chat they were sent to has processed: what Clear processed deletes."""
        return self._counted(PROCESSED)

    def _counted(self, state: FileCommentState) -> int:
        return sum(1 for comment in self._every if comment.state == state)

    @mcp
    @agent_tool
    @noSessionLog
    def add_on_node(self, practice: str, path: str, text: str) -> FileComments:
        """Comment text on the node of practice at path, as any pane draws it, such as stories at sell-books/fill-cart/add-book-to-cart: the comment is kept on the path, and the chat is told what the node is, its practice, kind, name and file, from the session's graph. A path no node of the practice is at now, such as one removed since the pane drew it, is refused (*NoNodeAtPath*) and nothing is kept. A new comment on the same node replaces the one there. Returns every comment, the new one last among subject_comments."""
        node = self._held_session.session_graph.node_at(practice, path)
        if node is None:
            raise NoNodeAtPathError(practice, path)
        written = node.written_files
        written_in = self._held_session.paths.from_project(written[0]) if written else ""
        return self._added(SubjectComment(CommentSubject.from_node(node, written_in), text))


# What parts the fixes of two broken places on the same lines in their one comment.
_BETWEEN_FIXES = "\n\n"


def _fixes_by_lines(broken: list[FileViolation]) -> list[FileComment]:
    """A comment for each run of lines the broken places are on, holding the fix of each place on those lines in turn,
    in the order the places come."""
    by_lines: dict[tuple[int, int], tuple[Range, list[str]]] = {}
    for found in broken:
        lines = (found.range.start_line, found.range.end_line)
        by_lines.setdefault(lines, (found.range, []))[1].append(found.correction_comment)
    return [FileComment(range, _BETWEEN_FIXES.join(words)) for range, words in by_lines.values()]
