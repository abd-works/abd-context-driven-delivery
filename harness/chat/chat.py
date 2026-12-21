"""A Claude Code chat the cdd-board mod connects: who it is, whether a turn is running, and the commands waiting for it."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
import zlib
from pathlib import Path
from typing import TYPE_CHECKING, Literal, Protocol, TypedDict
from urllib.parse import quote

from harness.agent_tools import agent_toolset
from harness.agent_tools.news_wait import NEWS_WAITS, News, NewsWait
from harness.agent_tools.agent_tools import agent_tool, noSessionLog, tool_subject
from harness.installation.data_class import data_field, identity, language_adapter
from harness.installation.json_file import JsonFile, JsonFileUnreadable
from harness.mcp.mcp_annotations import idempotent, long_call, mcp, waits_for_news
from harness.process.lock_file import LockFile
from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall

if TYPE_CHECKING:
    from harness.chat.comments import Comments

# An idle chat's mod checks in this often; one that works checks in every second.
IDLE_CHECK_IN_SECONDS = 5
# A chat silent for this long has gone. A cdd server restarting, as a repin restarts it, drops the check-ins made while
# it is down, so a chat whose mod is still loaded can miss two idle check-ins; it stays connected through them, and a
# send in the gap waits for its next check-in, which its mod makes every second until one is answered again.
CHAT_GONE_SECONDS = IDLE_CHECK_IN_SECONDS * 3
# A person can rename a chat at any time, so its title is read again this often.
TITLE_READ_SECONDS = 30
NANOSECONDS_PER_SECOND = 1_000_000_000
TITLE_MARK = "custom-title"
STATE_FILE = "chat.json"
# The folder, beside the chats' own, that holds one empty file for each chat that checked in lately, its modified time
# the chat's last check-in, so the live chats are found without looking into every chat folder ever made (#212).
CHECKED_IN_FOLDER = ".checked-in"
# A chat silent this long is no longer marked as checked in; its next check-in marks it again.
FORGOTTEN_SECONDS = 24 * 60 * 60
# How long a chat's state file is read or written again while Windows refuses it, as it does for the moment another
# process renames it, before the check-in is refused: it is read under the chat's check-in lock, which the chat's next
# check-in, a second later, waits on.
STATE_HELD_SECONDS = 0.5
# A message waits until the chat takes it, then the chat says whether it showed it or why it could not. Each state is a
# folder, and a message moves from one to the next.
WAITING = "waiting"
TAKEN = "taken"
SHOWN = "shown"
DONE = "done"
FAILED = "failed"
MESSAGE_STATES = (WAITING, TAKEN, SHOWN, DONE, FAILED)
# The lock file in a chat's folder a sender holds from choosing its message's name to writing it, and how long a send
# waits for another sender to let go: the board, the Files app and a chat's own tools send from several processes.
SENDING_LOCK = "sending.lock"
SENDING_WAIT_SECONDS = 10
# How long the chat may still be showing a command it took: its mod holds a taken command up to three seconds while a
# turn runs before it confirms it, and checks in once a second. A taken command is resent only after this.
SHOWING_SECONDS = 10
# A message the chat refused, such as a fill its prompt box would not take because a turn had just started, waits
# again and is delivered at the chat's first idle check-in this long after: a turn that runs keeps it waiting longer.
REDELIVER_SECONDS = 5
# How often a message may be refused before it fails, naming the last refusal: one refused this often will not show.
MOST_REFUSALS = 3
# Why a message not yet shown failed once its chat stopped checking in; it is still delivered if the chat comes back.
GONE_REASON = (
    f"the chat has gone: it has not checked in for {CHAT_GONE_SECONDS} seconds, as when it was closed; the message is "
    "delivered if the chat checks in again"
)
# The board shows a chat's latest messages; older ones are not worth keeping.
KEPT_MESSAGES = 20
# How long a page's waiting read of a chat's messages waits for a change before answering them unchanged, and how often it
# looks again for a change another process makes, such as the chat's mod taking, showing or finishing a message.
MESSAGES_WAIT_SECONDS = 25.0
MESSAGES_CHECK_SECONDS = 1.0
# Wakes every waiting read of messages when this process sends, moves or removes one, so a page shows it at once rather
# than at the next look.
_MESSAGES_CHANGED = News()
# The Claude app opens a new chat on a folder from this link, with its prompt filled in for the person to send.
NEW_CHAT_LINK = "claude://code/new"
# How long the system may take to hand a link to the app registered for its scheme.
OPEN_LINK_SECONDS = 30
# A file that keeps every link a new chat was opened with instead of opening the Claude app, as a test run names it.
OPENED_CHATS_VARIABLE = "CDD_OPENED_CHATS"

CommandKind = Literal["submit", "fill", "command", "open_file", "refresh", "failure"]
MessageState = Literal["waiting", "taken", "shown", "done", "failed"]


class SentCommand(TypedDict, total=False):
    """A command as its file holds it: its kind and text, when it was sent, when the chat took it, why the chat could
    not show it, and whether the chat has been busy with it since it showed it."""

    kind: str
    text: str
    sent_at: float
    reason: str
    taken_at: float
    is_worked_on: bool
    refusals: int
    refused_at: float


class ChatCheckIn(TypedDict, total=False):
    """What a chat's mod last said at check-in, as the chat's state file holds it, with the title read for the chat and
    the transcript it was read from."""

    name: str
    is_busy: bool
    seen: float
    folder: str
    title: str
    title_read: float
    transcript: str
    title_read_to: int


class FileToOpen:
    """A file a chat is asked to show in its chat bar's file viewer, as an open_file message's text names it: its path,
    the checkout whose Files page opens it, and the session it is read in there. The sender names the checkout and the
    session the asking call works in, so the file opens there whichever checkout the receiving chat works in: a bar that
    opened it in its own checkout, as a chat of a second worktree of the same repository is, read it in a session whose
    roots do not hold it, and the Files app refused it (issue 305)."""

    def __init__(self, path: str, project: Path | str, session: str) -> None:
        self._path = path
        self._project = str(project)
        self._session = session

    @classmethod
    def in_session(cls, path: str, session: SessionShowingFiles) -> FileToOpen:
        """path, read in session, opened by a Files page of the checkout session works in."""
        return cls(path, session.checkout.root, session.name)

    @property
    def text(self) -> str:
        """The open_file message's text: a JSON object with the path, the project and the session."""
        return json.dumps({"path": self._path, "project": self._project, "session": self._session})


class CheckoutOfSession(Protocol):
    """The checkout a session works in: its top folder."""

    @property
    def root(self) -> Path: ...


class SessionShowingFiles(Protocol):
    """A session a file is shown in: its name, which the Files page opens, and the checkout it works in."""

    @property
    def name(self) -> str: ...

    @property
    def checkout(self) -> CheckoutOfSession: ...


class ChatCommand:
    """A command a chat takes at its check-in: the message it came in, and what to do with its text."""

    def __init__(self, message: str, kind: str, text: str) -> None:
        self._message = message
        self._kind = kind
        self._text = text

    @property
    @data_field
    def message(self) -> str:
        return self._message

    @property
    @data_field
    def kind(self) -> str:
        return self._kind

    @property
    @data_field
    def text(self) -> str:
        return self._text


class ChatMessage(ChatCommand):
    """A message sent to a chat, as the board lists it: when it was sent, where it stands, and why it failed."""

    def __init__(self, message: str, sent: SentCommand, state: MessageState) -> None:
        super().__init__(message, sent["kind"], sent["text"])
        self._sent_at = sent.get("sent_at", 0.0)
        self._state = state
        self._reason = sent.get("reason", "")

    @property
    @data_field
    def sent_at(self) -> float:
        return self._sent_at

    @property
    @data_field
    def state(self) -> MessageState:
        return self._state

    @property
    @data_field
    def reason(self) -> str:
        return self._reason


class ChatMessages:
    """The latest messages sent to a chat, as a page waiting on them reads them, with what they read as then: one number
    that changes whenever a message is sent, moves on, or is removed, or the chat stops or starts checking in."""

    def __init__(self, messages: list[ChatMessage], version: int) -> None:
        self._messages = messages
        self._version = version

    @property
    @data_field
    def messages(self) -> list[ChatMessage]:
        return self._messages

    @property
    @data_field
    def version(self) -> int:
        return self._version


class ChatNotConnectedError(LookupError):
    """Raised when a command is sent to a chat whose mod has not checked in lately: it says how long ago the chat last
    checked in, or that it never did, and what to do, so the sender can tell a chat whose mod stopped from one that has
    gone."""

    def __init__(self, chat: str, silent_seconds: float | None = None) -> None:
        super().__init__(f"chat {chat!r} is not connected: {_silence(silent_seconds)}")


def _silence(silent_seconds: float | None) -> str:
    """Why a chat is not connected, from how long it has been silent: none when it never checked in."""
    if silent_seconds is None:
        return "it has never checked in, so its cdd-board mod is not loaded: if the chat is open, run /reload-plugins in it"
    return (
        f"it last checked in {silent_seconds:.0f} seconds ago, and a chat silent for {CHAT_GONE_SECONDS} seconds has gone. "
        "If the chat is still open, its cdd-board mod stopped checking in: run /reload-plugins in that chat. A cdd server "
        "that has just restarted, or is too busy to answer check-ins, can miss them for a few seconds, so try once more first"
    )


class ChatMessageMayBeShowing(RuntimeError):
    """Raised when a message the chat took moments ago is resent: the chat may still be showing it, and would show it
    twice."""

    def __init__(self, chat: str, message: str) -> None:
        super().__init__(
            f"message {message} of chat {chat!r} was taken by the chat less than {SHOWING_SECONDS} seconds ago and may still be "
            "showing: resend it once it has failed, or once the chat has had time to show it"
        )


class ChatsFolder:
    """The folder that holds every chat's own folder: the one ``CDD_CHATS_FOLDER`` names, as a test run does, else the
    user's. It is read each time, so a run that names its own folder reaches only its own chats."""

    @property
    def path(self) -> Path:
        return Path(os.environ.get("CDD_CHATS_FOLDER") or Path.home() / ".claude" / "cdd-chats")


CHATS_FOLDER = ChatsFolder()


class ChatOpener:
    """Opens a new chat in the Claude app by handing its link to the system, which passes it to the app registered for
    its scheme. A page in the app's Browser pane cannot, so the board opens a ticket's chat through the cdd server."""

    def open(self, link: str) -> None:
        """Hand link to the app registered for its scheme."""
        if sys.platform == "win32":
            os.startfile(link)  # noqa: S606 - the link names the desktop app's own scheme
        else:
            subprocess.run(["open" if sys.platform == "darwin" else "xdg-open", link], check=True, timeout=OPEN_LINK_SECONDS)

    @staticmethod
    def from_environment() -> ChatOpener:
        """What a new chat's link is handed to: the system's, unless the run names a file to keep the links in."""
        kept = os.environ.get(OPENED_CHATS_VARIABLE)
        return RecordedChatOpener(Path(kept)) if kept else ChatOpener()


class RecordedChatOpener(ChatOpener):
    """Keeps each link in a file, one a line, instead of opening the Claude app: a test run's chats open through it, so
    no spec opens a chat on this machine, and the spec reads the links back from that file."""

    def __init__(self, file: Path) -> None:
        self._file = file

    def open(self, link: str) -> None:
        self._file.parent.mkdir(parents=True, exist_ok=True)
        with self._file.open("a", encoding="utf-8") as kept:
            kept.write(f"{link}\n")


class NewChat:
    """*NewChat* is one new chat to open in the Claude app: on folder, with prompt filled in for the person to send,
    opened from the chat that asked for it when one did. Its link holds the prompt and what keeps the new chat on its
    folder and beside the chat that opened it; ``open`` hands the link to the opener."""

    def __init__(self, folder: str, prompt: str, opened_from: Chat | None, opener: ChatOpener) -> None:
        self.folder = folder
        self.prompt = prompt
        self.opened_from = opened_from
        self._opener = opener

    @property
    def link(self) -> str:
        """The link that opens the new chat on its folder with its prompt filled in. The app files a new chat under its
        repository's name; when a titled chat asked for it, the prompt also has the new chat join that chat's sidebar
        section."""
        prompt = " ".join(part for part in (self.prompt, self._stay_in(), self._join_opener_section()) if part)
        return f"{NEW_CHAT_LINK}?folder={quote(self.folder, safe='')}&q={quote(prompt, safe='')}"

    def open(self) -> str:
        """Open the new chat in the Claude app, and answer the link it opened."""
        link = self.link
        self._opener.open(link)
        return link

    def _stay_in(self) -> str:
        """What keeps a new chat on its own repository: the Claude app can open it in another folder than the link
        names, such as the one last used, and a chat working on there would change that repository's sessions and
        branches."""
        folder = self.folder
        return (
            f"This chat was opened for the folder {folder}. Before anything else, check the folder this chat works in. "
            "If it is another folder, stop: do not create, switch or change any session, ticket, branch or file there, "
            f"and tell the person this chat opened in the wrong folder and should be started again in {folder}."
        )

    def _join_opener_section(self) -> str:
        """What a new chat is told so it lands beside the chat that opened it: the app knows that chat by its title and
        folder, not by the transcript id cdd has, so the new chat finds it by those. Empty when no titled chat asked."""
        opener = self.opened_from
        if opener is None or not opener.title:
            return ""
        return (
            f'This chat was opened from the chat titled "{opener.title}" in {opener.folder}. When list_sessions shows that '
            'chat filed under a sidebar section, move this chat into the same section with move_sessions and session "self"; '
            "otherwise leave it where the app put it."
        )


@language_adapter(language="typescript")
@agent_toolset
class Chats:
    """The Claude Code chats on this machine: open a new one in the Claude app; *Chat* lists the ones connected now
    (``Chat.every``).

    Every chat runs its own cdd server and the board runs another, so the chats are folders every process can read,
    one a chat; a new chat's link is handed to the opener the chats hold, and a new chat is opened beside the chat that
    asked, when one did.
    """

    def __init__(self, folder: Path, opener: ChatOpener, asking: str = "") -> None:
        self._folder = folder
        self._opener = opener
        # The id of the chat whose call asks for new chats; empty for a call that names none.
        self._asking = asking

    @classmethod
    @tool_subject
    def load(cls, call: ToolCall | None = None) -> Chats:
        """The chats in the folder every process reads, opening new ones through the run's opener beside the chat call
        came from."""
        return cls(CHATS_FOLDER.path, ChatOpener.from_environment(), call.chat_id if call is not None else "")

    def new_chat(self, folder: str, prompt: str) -> NewChat:
        """A new chat on folder with prompt filled in, opened from the chat that asked, when one did."""
        opened_from = Chat(self._folder / self._asking) if self._asking else None
        return NewChat(folder, prompt, opened_from, self._opener)

    @mcp
    @agent_tool
    def open(self, folder: str, prompt: str) -> str:
        """Open a new chat in the Claude app on folder, with prompt filled in; the app asks the person to confirm the folder and send. Answers the link it opened."""
        return self.new_chat(folder, prompt).open()


class CheckIns:
    """The chats that checked in lately, one empty file each in the chats folder's ``CHECKED_IN_FOLDER``, named by the
    chat and modified at its last check-in, on the chats' clock. Listing them reads one folder that holds only the
    chats seen within FORGOTTEN_SECONDS, whatever the number of chats ever made; a mark older than that is removed as it
    is read, and the chat's next check-in marks it again."""

    def __init__(self, chats: Path) -> None:
        self._folder = chats / CHECKED_IN_FOLDER

    def mark(self, chat: str, at: float) -> None:
        """Mark chat as checked in at the time at."""
        self._folder.mkdir(parents=True, exist_ok=True)
        marked = self._folder / chat
        marked.touch()
        os.utime(marked, (at, at))

    def since(self, since: float) -> list[str]:
        """The chats that checked in at since or later, by name, in order."""
        if not self._folder.is_dir():
            return []
        forgotten = Chat.clock() - FORGOTTEN_SECONDS
        with os.scandir(self._folder) as entries:
            # A directory entry carries its modified time on Windows, so no look at each file is made there.
            marks = {entry.name: entry.stat().st_mtime for entry in entries if entry.is_file()}
        for chat in [chat for chat, at in marks.items() if at < forgotten]:
            (self._folder / chat).unlink(missing_ok=True)
        return sorted(chat for chat, at in marks.items() if at >= since)


@identity("id")
@language_adapter(language="typescript")
@agent_toolset
class Chat:
    """Reach a Claude Code chat from outside it and send it a command; it checks in, takes the commands, and says
    which it showed and finished.

    The chat alone writes its state when it checks in, and a sender adds one file per command to its waiting folder.
    """

    # Seconds since the epoch; a spec sets its own.
    clock = staticmethod(time.time)
    # How many of the latest messages a chat keeps and lists; a spec keeps fewer, so it sends fewer to pass the limit.
    kept_messages = KEPT_MESSAGES
    # How long the chat's state file is tried again while another process holds it; a spec waits less.
    state_held_seconds = STATE_HELD_SECONDS

    def __init__(self, folder: Path) -> None:
        self._folder = folder
        # What the chat's mod last said at check-in: its name, whether a turn runs, its folder, and its title.
        self._state_file = ChatStateFile(self, JsonFile(folder / STATE_FILE, held_seconds=self.state_held_seconds))
        # The messages sent to the chat, one file each in the folder of the state it is in.
        self.mailbox = ChatMailbox(self, folder)

    @classmethod
    @tool_subject
    def load(cls, chat: str) -> Chat:
        return cls(CHATS_FOLDER.path / chat)

    @classmethod
    @mcp
    @agent_tool
    @noSessionLog
    def every(cls) -> list[Chat]:
        """List the live chats, those whose cdd-board mod has checked in within the last CHAT_GONE_SECONDS: each one's id, the title the app shows for it, whether a turn is running, and the folder it works in. A chat closed in the Claude app stops checking in and leaves the list, freeing any ticket it worked on, though the app may keep its process running."""
        return [chat for chat in (cls(folder) for folder in cls._checked_in_lately()) if chat.is_connected]

    @classmethod
    def _checked_in_lately(cls) -> list[Path]:
        """The folders of the chats that checked in within the time a chat may go without checking in. The folder keeps
        one for every chat that ever checked in, thousands on a machine used for weeks, so each check-in marks its chat
        in the folder of recent check-ins instead (*CheckIns*), which holds only the chats seen within a day: a busy
        disk makes each look at a file slow, and one look per chat ever made held the board for seconds (#137, #212)."""
        chats = CHATS_FOLDER.path
        return [chats / chat for chat in CheckIns(chats).since(cls.clock() - CHAT_GONE_SECONDS)]

    @mcp
    @agent_tool
    @noSessionLog
    def send(self, kind: CommandKind, text: str) -> Chat:
        """Put a message in chat's mailbox, whose receipt chat.messages then lists, so the sender follows it to shown or to the failure that names why: a fill puts text in its prompt for the person to review, a submit sends it, a command runs a slash command, an open_file shows a file in its chat bar's file viewer, text a JSON object (FileToOpen) with its path, from the project or absolute, the checkout whose Files page opens it and the session it is read in, a refresh has its chat bar read the board again, as after a page such as the Files app changed the session, and a failure shows a page's failure on its chat bar as the bar shows its own, text a JSON object with the failure and the context it happened in. A fill waits until the chat's turn has ended, and a message the chat refuses, such as a fill its prompt box would not take as a turn started, waits again for the turn to end and fails only after MOST_REFUSALS refusals. A chat that is not live refuses it."""
        self.mailbox.put(kind, text)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def messages(self) -> list[ChatMessage]:
        """List the latest messages sent to chat, newest first, each the receipt its sender reads: what it said, when it was sent, whether it waits, was taken, was shown in the chat, or failed, and why: the chat refused it, the chat has gone while it was not yet shown, or the mailbox could not read it."""
        return self.mailbox.latest()

    @idempotent
    @waits_for_news
    @long_call
    @mcp
    @agent_tool
    @noSessionLog
    def messages_after(self, version: int, wait_seconds: float = MESSAGES_WAIT_SECONDS) -> ChatMessages:
        """Answer the latest messages sent to chat, as chat.messages lists them, once they read other than at version, as the page last read them: at once when they already do, else as soon as a message is sent, moved or removed in this server, else when a look each MESSAGES_CHECK_SECONDS finds one changed by another process, such as the chat's mod taking or showing it, or the chat going silent, else after wait_seconds with them unchanged. A page holds one such call open in place of reading the messages on a timer. It holds no worker thread of the cdd server while it waits (*NewsWaits*)."""
        NEWS_WAITS.wait(NewsWait(_MESSAGES_CHANGED, lambda: self.mailbox.version != version, MESSAGES_CHECK_SECONDS, wait_seconds))
        read = self.mailbox.version
        return ChatMessages(self.mailbox.latest(), read)

    @idempotent
    @mcp
    @agent_tool
    @noSessionLog
    def check_in(self, is_busy: bool = False, name: str = "", folder: str = "") -> list[ChatCommand]:
        """Check chat in, as its cdd-board mod does every second: say whether a turn is running, what to call the chat, and the folder it works in, and take the commands ready for it. A fill stays waiting while a turn runs, because one made during a turn can report success and show nothing."""
        with CHECK_IN_LOCKS.of(self._folder):
            return self._check_in(is_busy, name, folder)

    def _check_in(self, is_busy: bool, name: str, folder: str) -> list[ChatCommand]:
        self._folder.mkdir(parents=True, exist_ok=True)
        # A check-in naming no folder keeps the one named last: the chat's comments read the session open there.
        state: ChatCheckIn = {"name": name, "is_busy": is_busy, "seen": self.clock(), "folder": folder or self.folder}
        self._state_file.write({**state, **self._state_file.title_state()})
        CheckIns(self._folder.parent).mark(self._folder.name, state["seen"])
        self.mailbox.finish_worked_on(is_busy)
        return self.mailbox.take_ready(is_busy)

    @mcp
    @agent_tool
    @noSessionLog
    def show(self) -> Chat:
        """Answer chat as it last checked in: its name, whether a turn is running, and its folder."""
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def confirm(self, message: str, is_shown: bool, reason: str = "") -> Chat:
        """Say whether chat showed a message it took, as its cdd-board mod does once the message has entered the chat or been refused; reason says why it was refused."""
        self.mailbox.confirm(message, is_shown, reason)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def finish(self, message: str) -> Chat:
        """Say chat has finished working on a message it showed, as its cdd-board mod does once the chat's turn has ended."""
        self.mailbox.finish(message)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def resend(self, message: str) -> Chat:
        """Put a message chat took but did not show back in its queue, so the chat takes it again at its next check-in."""
        self.mailbox.resend(message)
        return self

    @mcp
    @agent_tool
    @noSessionLog
    def remove(self, message: str) -> Chat:
        """Remove a message sent to chat, whatever its state; one still waiting is never given to the chat."""
        self.mailbox.remove(message)
        return self

    @property
    @data_field
    def id(self) -> str:
        return self._folder.name

    @property
    @data_field
    def name(self) -> str:
        """The chat goes by the title the app shows for it, and by the name its mod sent until the app has given it one."""
        state = self._state
        return state.get("title") or state.get("name", "")

    @property
    def title(self) -> str:
        """The title the app shows for the chat in its sidebar; empty until the app has given it one."""
        return self._state.get("title", "")

    @property
    @data_field
    def is_busy(self) -> bool:
        return bool(self._state.get("is_busy", False))

    @property
    @data_field
    def folder(self) -> str:
        return self._state.get("folder", "")

    @property
    def is_connected(self) -> bool:
        return self.clock() - self._state.get("seen", 0) < CHAT_GONE_SECONDS

    @property
    def own_folder(self) -> Path:
        """The chat's own folder, where its state, its messages and its comments are kept."""
        return self._folder

    @property
    def comments(self) -> Comments:
        """The comments a person wrote for the chat, on any pane, kept in its own folder."""
        from harness.chat.comments import Comments

        return Comments(self)

    @property
    def silent_seconds(self) -> float | None:
        """How long ago the chat last checked in; none when it never did."""
        seen = self._state.get("seen")
        return self.clock() - seen if seen is not None else None

    @property
    def _state(self) -> ChatCheckIn:
        return self._state_file.read()



def _messages_changed() -> None:
    """Wake every read waiting on a chat's messages: one was sent, moved on, or removed in this process."""
    _MESSAGES_CHANGED.tell()


def _stat_of(path: Path) -> os.stat_result | None:
    """The file's modification time and size; none for a file moved or removed since it was listed."""
    try:
        return path.stat()
    except FileNotFoundError:
        return None


class ChatMailbox:
    """The messages sent to one chat, each its own file in the folder of the state it is in (waiting, taken, shown,
    done, or failed), so a sender never writes a file the chat is reading. A message moves from one folder to the next
    as the chat takes it, shows it, and finishes it."""

    def __init__(self, chat: Chat, folder: Path) -> None:
        self._chat = chat
        self._folder = folder

    def put(self, kind: CommandKind, text: str) -> ChatMessage:
        """Put a message in the mailbox, as ``chat.send`` does, and answer its receipt, the message it waits in, so the
        sender can follow it to done or to the failure that names why. A chat that is not live refuses it."""
        if not self._chat.is_connected:
            raise ChatNotConnectedError(self._chat.id, self._chat.silent_seconds)
        waiting = self._folder / WAITING
        waiting.mkdir(parents=True, exist_ok=True)
        # Two senders at once would choose one name from the clock, and the second would write over the first.
        with LockFile(self._folder / SENDING_LOCK, SENDING_WAIT_SECONDS).held():
            path = waiting / self._next_file_name()
            JsonFile(path).write({"kind": kind, "text": text, "sent_at": self._chat.clock()})
        _messages_changed()
        return self._message(path, WAITING)

    def message(self, message: str) -> ChatMessage | None:
        """The message sent to the chat with this id, in whatever state it is; none once it was removed or forgotten."""
        found = next(((path, state) for state in MESSAGE_STATES if (path := self._folder / state / f"{message}.json").is_file()), None)
        return self._message(*found) if found is not None else None

    @property
    def version(self) -> int:
        """What the messages read as now, from each message file's name, state, modification time and size, and whether
        the chat checks in, since a message not yet shown fails once it stops: a look reads no message whole."""
        stamps = [(state, path.name, stat.st_mtime_ns, stat.st_size) for state in MESSAGE_STATES for path in self._sent_in(state) if (stat := _stat_of(path)) is not None]
        return zlib.crc32(repr((self._chat.is_connected, stamps)).encode("utf-8"))

    def latest(self) -> list[ChatMessage]:
        """The latest messages sent to the chat, newest first, as many as it keeps."""
        sent = [(path, state) for state in MESSAGE_STATES for path in self._sent_in(state)]
        newest = sorted(sent, key=lambda entry: entry[0].name, reverse=True)[: self._chat.kept_messages]
        return [self._message(path, state) for path, state in newest]

    def confirm(self, message: str, is_shown: bool, reason: str) -> None:
        """A message the chat took was shown, or was refused for reason. One resent since waits again, and the chat's
        confirm still counts, so the chat is not given it a second time."""
        taken = next((path for state in (TAKEN, WAITING) if (path := self._folder / state / f"{message}.json").is_file()), None)
        if taken is None:
            return
        if is_shown:
            self._move(taken, SHOWN)
            return
        self._refused(taken, reason)

    # A refused message waits again, for the chat's first idle check-in REDELIVER_SECONDS on, so it is never typed into a
    # prompt box a turn has taken; one refused MOST_REFUSALS times fails, with the reason of the last refusal.
    def _refused(self, taken: Path, reason: str) -> None:
        record = JsonFile(taken)
        sent = record.read()
        refusals = sent.get("refusals", 0) + 1
        kept = {key: value for key, value in sent.items() if key != "taken_at"}
        record.write({**kept, "reason": reason, "refusals": refusals, "refused_at": self._chat.clock()})
        self._move(taken, FAILED if refusals >= MOST_REFUSALS else WAITING)

    def finish(self, message: str) -> None:
        """The chat has finished working on a message it showed."""
        shown = self._folder / SHOWN / f"{message}.json"
        if shown.is_file():
            self._move(shown, DONE)

    def resend(self, message: str) -> None:
        """A message the chat took but did not show waits again, for the chat to take at its next check-in. One taken
        moments ago may still be showing, so it is refused (*ChatMessageMayBeShowing*) until SHOWING_SECONDS pass."""
        for state in (TAKEN, FAILED):
            unshown = self._folder / state / f"{message}.json"
            if unshown.is_file():
                record = JsonFile(unshown)
                sent = record.read()
                if state == TAKEN and self._chat.clock() - sent.get("taken_at", 0.0) < SHOWING_SECONDS:
                    raise ChatMessageMayBeShowing(self._chat.id, message)
                record.write({key: value for key, value in sent.items() if key not in ("reason", "taken_at", "refusals", "refused_at")})
                self._move(unshown, WAITING)

    def remove(self, message: str) -> None:
        for state in MESSAGE_STATES:
            (self._folder / state / f"{message}.json").unlink(missing_ok=True)
        _messages_changed()

    # Oldest first. A taken command waits in the taken folder until the chat confirms it, so the board can show what the
    # chat never showed.
    def take_ready(self, is_busy: bool) -> list[ChatCommand]:
        """The commands ready for the chat, moved to taken; a fill waits while a turn runs, and so does a refused message,
        until REDELIVER_SECONDS after its refusal. A message whose file does not read fails, so its receipt says why."""
        taken: list[ChatCommand] = []
        for path in self._sent_in(WAITING):
            try:
                command = JsonFile(path).read()
            except JsonFileUnreadable:
                self._move(path, FAILED)
                continue
            if self._waits(command, is_busy):
                continue
            JsonFile(path).write({**command, "taken_at": self._chat.clock()})
            self._move(path, TAKEN)
            taken.append(ChatCommand(path.stem, command["kind"], command["text"]))
        self._forget_old_messages()
        return taken

    def _waits(self, command: SentCommand, is_busy: bool) -> bool:
        if "refused_at" in command:
            return is_busy or self._chat.clock() - command["refused_at"] < REDELIVER_SECONDS
        return command["kind"] == "fill" and is_busy

    # The mod finishes what it runs, but a mod that reloads mid-turn forgets it, so a shown message the chat has been busy
    # with is also done once the chat checks in idle.
    def finish_worked_on(self, is_busy: bool) -> None:
        for path in self._sent_in(SHOWN):
            record = JsonFile(path)
            sent = record.read()
            if is_busy and not sent.get("is_worked_on"):
                record.write({**sent, "is_worked_on": True})
            elif not is_busy and sent.get("is_worked_on"):
                self._move(path, DONE)

    # Windows' clock repeats within a quick burst of sends, so the name moves past every one already sent; it still
    # sorts in the order sent. Only a sender holding the chat's sending lock chooses one.
    def _next_file_name(self) -> str:
        latest = max((int(path.stem) for state in MESSAGE_STATES for path in self._sent_in(state)), default=0)
        return f"{max(int(self._chat.clock() * NANOSECONDS_PER_SECOND), latest + 1)}.json"

    def _sent_in(self, state: str) -> list[Path]:
        folder = self._folder / state
        return sorted(folder.glob("*.json")) if folder.is_dir() else []

    def _move(self, path: Path, state: str) -> None:
        folder = self._folder / state
        folder.mkdir(exist_ok=True)
        path.replace(folder / path.name)
        _messages_changed()

    # Only a done message is forgotten: a taken, shown, or failed one has not moved on, and its sender reads a forgotten
    # message as handled, so forgetting it would lose a message nobody saw through.
    def _forget_old_messages(self) -> None:
        for path in self._sent_in(DONE)[: -self._chat.kept_messages]:
            path.unlink()

    def _message(self, path: Path, state: MessageState) -> ChatMessage:
        """The message's receipt: as its file holds it, failed naming the file when the file does not read, and failed
        because the chat has gone when it is not yet shown and the chat has stopped checking in."""
        try:
            sent: SentCommand = JsonFile(path).read()
        except JsonFileUnreadable as unreadable:
            return ChatMessage(path.stem, {"kind": "", "text": "", "reason": f"the mailbox could not read it: {unreadable}"}, FAILED)
        if state in (WAITING, TAKEN) and not self._chat.is_connected:
            return ChatMessage(path.stem, {**sent, "reason": GONE_REASON}, FAILED)
        return ChatMessage(path.stem, sent, state)


class ChatStateFileHeld(PermissionError):
    """Another process held a chat's state file for longer than a check-in waits for it, so the check-in was refused; a
    cdd server left hung behind the front door held one open for 11 minutes (card b11a00a8e062)."""

    def __init__(self, path: Path, seconds: float) -> None:
        super().__init__(f"{path} is held open by another process, which did not let it go in {seconds:g} seconds; the chat's next check-in tries again")
        self.path = path


class ChatStateFile:
    """The file a chat's mod writes at each check-in, read and written for that one chat. Windows refuses a file another
    process is renaming, for a moment, so each read and write is tried again for the chat's ``state_held_seconds``, then
    refused naming the file (*ChatStateFileHeld*), since it is read under the chat's check-in lock and every later
    check-in waits on it; the file is swapped in whole, so a mod that reloads and checks in twice at once never reads
    half of it."""

    def __init__(self, chat: Chat, file: JsonFile) -> None:
        self._chat = chat
        self._file = file

    def read(self) -> ChatCheckIn:
        """The state a chat last wrote; none when it never checked in, or when two check-ins written over each other
        left a file that does not read, so the chat's next check-in writes it afresh."""
        try:
            return self._file.read()
        except JsonFileUnreadable as unreadable:
            if isinstance(unreadable.cause, PermissionError):
                raise self._held() from unreadable
            return {}

    def write(self, state: ChatCheckIn) -> None:
        try:
            self._file.write(state)
        except PermissionError as refused:
            raise self._held() from refused

    def title_state(self) -> ChatCheckIn:
        """The chat's title, when it was read, the transcript it was read from, and how far it was read: read again once
        the last read is older than TITLE_READ_SECONDS, from where the last read stopped (``title_read_to``), since a
        long chat's transcript grows to hundreds of megabytes, and reading it whole every half minute held a check-in
        for a minute on a busy server, long enough for the chat to look gone (card 1994f1f8d0bb). The transcript is
        found once and kept in the chat's state, so a later read does not search the Claude projects folder again."""
        state = self.read()
        if self._chat.clock() - state.get("title_read", 0) <= TITLE_READ_SECONDS:
            return {key: state[key] for key in ("title", "title_read", "transcript", "title_read_to") if key in state}
        transcript = self._transcript_kept_in(state)
        is_same = transcript is not None and str(transcript) == state.get("transcript")
        title, read_to = self._latest_title(transcript, state.get("title_read_to", 0) if is_same else 0, state.get("title", "") if is_same else "")
        return {"title": title, "title_read": self._chat.clock(), "transcript": str(transcript or ""), "title_read_to": read_to}

    def _transcript_kept_in(self, state: ChatCheckIn) -> Path | None:
        kept = Path(state["transcript"]) if state.get("transcript") else None
        if kept is not None and kept.is_file():
            return kept
        found = ChatPointer.from_claude_chat(self._chat.id)
        return found.transcript if found is not None else None

    def _held(self) -> ChatStateFileHeld:
        return ChatStateFileHeld(self._file.path, self._chat.state_held_seconds)

    def _latest_title(self, transcript: Path | None, read_to: int, title: str) -> tuple[str, int]:
        """The latest title in a transcript, title when the lines after read_to, the byte it was last read to, name none,
        and the byte this read stopped at: the end of its last whole line, so a line still being written is read whole
        next time. A renamed chat writes a new title line, so the last one counts. A transcript shorter than read_to was
        written afresh, and is read from its start."""
        if transcript is None:
            return "", 0
        with transcript.open("rb") as lines:
            if read_to > transcript.stat().st_size:
                read_to, title = 0, ""
            lines.seek(read_to)
            # Most lines are messages; only a line naming the title is parsed.
            for line in lines:
                if not line.endswith(b"\n"):
                    break
                read_to += len(line)
                if TITLE_MARK.encode() in line:
                    entry = json.loads(line.decode("utf-8", errors="replace"))
                    title = entry.get("customTitle", title) if entry.get("type") == TITLE_MARK else title
        return title, read_to


class CheckInLocks:
    """One lock for each chat's folder. A mod that reloads checks in twice at once, and one cdd server answers every
    chat, so both arrive in this process; each chat checks in one call at a time, so a waiting command is taken once and
    never moved while the other call reads it."""

    def __init__(self) -> None:
        self._locks: dict[Path, threading.Lock] = {}
        self._guard = threading.Lock()

    def of(self, folder: Path) -> threading.Lock:
        with self._guard:
            return self._locks.setdefault(folder.resolve(), threading.Lock())


CHECK_IN_LOCKS = CheckInLocks()
