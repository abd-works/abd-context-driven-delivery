"""The chats the cdd-board mod connects, and the commands a person sends them, kept as a folder per chat."""
import json
import os
import sys
import threading
import time
from unittest.mock import patch
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

_REPO_ROOT = Path(__file__).resolve().parents[2]
for _root in (_REPO_ROOT, _REPO_ROOT / "tools"):
    if str(_root) not in sys.path:
        sys.path.insert(0, str(_root))

from expects import be_empty, contain, equal, expect, have_keys, raise_error, start_with
from mamba import after, before, context, description, it

from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from harness.installation.json_file import JsonFile
from harness.chat.chat import CHECKED_IN_FOLDER, FORGOTTEN_SECONDS, STATE_FILE, STATE_HELD_SECONDS, CHAT_GONE_SECONDS, IDLE_CHECK_IN_SECONDS, KEPT_MESSAGES, MOST_REFUSALS, REDELIVER_SECONDS, SHOWING_SECONDS, Chat, ChatMessageMayBeShowing, ChatNotConnectedError, ChatStateFileHeld, Chats, RecordedChatOpener
from harness.process import file_swap
from harness.installation.data_class import data_of
from space.session.spec_support.spec_folders import SPEC_FOLDERS

CHAT = "ad6c04ab-chat"
WORKTREE = "C:\\dev\\pets-checkout-flow"
NEW_CHAT_PROMPT = 'Title this session "checkout-flow". You are the chat of the session board\'s ticket checkout-flow; work on that ticket.'
CLOCK = [1000.0]
# Enough chats gone long ago that reading each one's state would show.
GONE_CHATS = 5
# How many chat folders long gone the busy disk holds, and how long each look at a file on it waits.
BUSY_DISK_GONE_CHATS = 40
BUSY_DISK_SECONDS = 0.005
# How long a check-in waits for a state file another process holds, in these examples: short, so each stays fast.
HELD_SECONDS_IN_SPECS = 0.02


def _noting_reads(read: list, real):
    """JsonFile.read, noting the chat folder of each state file read."""
    def reading(json_file, *args, **kwargs):
        read.append(json_file.path.parent.name)
        return real(json_file, *args, **kwargs)
    return reading


def _waiting_on_a_busy_disk(looked: list, chats: Path, real):
    """Path.stat on a disk so busy each look at a file under chats waits BUSY_DISK_SECONDS, noting the chat folder of
    each path looked at."""
    def stat(path, *args, **kwargs):
        if path.is_relative_to(chats) and path != chats:
            looked.append(path.relative_to(chats).parts[0])
            time.sleep(BUSY_DISK_SECONDS)
        return real(path, *args, **kwargs)
    return stat


class _HeldByAnotherProcess:
    """The operating system refusing every read and every rename of one file, as it does while another process holds
    the file open without sharing it, until the hold is let go."""

    def __init__(self, held: Path) -> None:
        self._held = held
        self._patches = [
            patch.object(JsonFile, "_read_letting_swaps", autospec=True, side_effect=self._refused_unless_let_go(JsonFile._read_letting_swaps, lambda file, *_, **__: file.path)),
            patch.object(file_swap, "_replace", self._refused_unless_let_go(file_swap._replace, lambda _, target, *__, **___: Path(target))),
        ]
        self._started = False

    def start(self) -> None:
        for held in self._patches:
            held.start()
        self._started = True

    def stop(self) -> None:
        if self._started:
            for held in self._patches:
                held.stop()
        self._started = False

    def _refused_unless_let_go(self, real, file_of):
        def refused(*arguments, **named):
            if file_of(*arguments, **named) == self._held:
                raise PermissionError(13, "Permission denied", str(self._held))
            return real(*arguments, **named)
        return refused


def _said(commands: list) -> list[tuple[str, str]]:
    return [(command.kind, command.text) for command in commands]


def _states() -> list[str]:
    return [message.state for message in Chat.load(CHAT).messages()]


def _titled(title: str) -> str:
    return json.dumps({"type": "custom-title", "customTitle": title, "sessionId": CHAT})


def _appended(transcript: Path, text: str) -> int:
    """Append text to transcript, and answer the byte its whole lines end at."""
    with transcript.open("a", encoding="utf-8", newline="") as lines:
        lines.write(text)
    return len(transcript.read_bytes().rsplit(b"\n", 1)[0]) + 1


def _read_to() -> int:
    """The byte the chat's title was last read to in its transcript, as its state keeps it."""
    return json.loads((Path(os.environ["CDD_CHATS_FOLDER"]) / CHAT / STATE_FILE).read_text(encoding="utf-8"))["title_read_to"]


def _refused_again(message: str, times: int) -> None:
    """The chat refuses message as often as times, taking it again after each refusal's wait; the first is taken already
    when the chat has taken it."""
    for _ in range(times):
        CLOCK[0] += REDELIVER_SECONDS
        Chat.load(CHAT).check_in(is_busy=False)
        Chat.load(CHAT).confirm(message, is_shown=False, reason="a Stop stands")


def _prompt_of(link: str) -> str:
    """The prompt a new chat's link fills in."""
    return parse_qs(urlsplit(link).query)["q"][0]


with description("a chat") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.chats = Path(SPEC_FOLDERS.made(prefix="chats-"))
        self.claude_config = Path(SPEC_FOLDERS.made(prefix="claude-config-"))
        self.projects = self.claude_config / "projects"
        self.projects.mkdir()
        os.environ["CDD_CHATS_FOLDER"] = str(self.chats)
        os.environ["CLAUDE_CONFIG_DIR"] = str(self.claude_config)
        CLOCK[0] = 1000.0
        Chat.clock = staticmethod(lambda: CLOCK[0])

    with after.each:
        Chat.kept_messages = KEPT_MESSAGES
        os.environ.pop("CDD_CHATS_FOLDER", None)
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    # #212: board.overview waited over 10 s on a busy disk while the live chats were found by checking the state file in
    # each of 226 chat folders, one at a time: the read must not grow with the chats ever made.
    with context("with many chat folders long gone beside one live, on a disk so busy each look at a file waits"):
        with before.each:
            Chat.load(CHAT).check_in(is_busy=False, name="repo · first words")
            for number in range(BUSY_DISK_GONE_CHATS):
                gone = self.chats / f"gone-{number}"
                gone.mkdir()
                (gone / STATE_FILE).write_text('{"name": "old words", "seen": 1.0}', encoding="utf-8")
            self.looked = []
            self.busy = patch.object(Path, "stat", _waiting_on_a_busy_disk(self.looked, self.chats, Path.stat))
            self.busy.start()
            self.listed = [chat.id for chat in Chat.every()]

        with after.each:
            self.busy.stop()

        with it("should list the live one, looking at no file of a chat long gone"):
            expect((self.listed, [folder for folder in self.looked if folder.startswith("gone-")])).to(equal(([CHAT], [])))

    with context("with a chat silent for over a day"):
        with before.each:
            Chat.load("silent").check_in(is_busy=False, name="old words")
            CLOCK[0] += FORGOTTEN_SECONDS + 1
            self.listed = Chat.every()

        with it("should no longer mark it as checked in"):
            expect((self.chats / CHECKED_IN_FOLDER / "silent").exists()).to(equal(False))

        with context("that checks in again"):
            with before.each:
                Chat.load("silent").check_in(is_busy=False, name="new words")

            with it("should list it again"):
                expect([chat.id for chat in Chat.every()]).to(equal(["silent"]))

    with context("with no chat checked in"):
        with it("should list no chats"):
            expect(Chat.every()).to(be_empty)

        with it("should refuse a command for a chat that is not connected"):
            expect(lambda: Chat.load(CHAT).send("command", "/actions-validate")).to(raise_error(ChatNotConnectedError))

        # Card 1994f1f8d0bb: the refusal asked whether the mod was loaded, and the sender could not tell what to do.
        with it("should say the chat never checked in, and to reload its plugins"):
            expect(lambda: Chat.load(CHAT).send("command", "/actions-validate")).to(raise_error(ChatNotConnectedError, contain("never checked in", "/reload-plugins")))

    # The board opens a ticket's new chat in the Claude app; the spec's chats keep each link instead of opening the app.
    with context("that a new chat is opened on a folder"):
        with before.each:
            self.opened = self.chats / "opened-chats.txt"
            self.link = Chats(self.chats, RecordedChatOpener(self.opened)).open(WORKTREE, NEW_CHAT_PROMPT)

        with it("should hand the Claude app one new-chat link"):
            expect(self.opened.read_text(encoding="utf-8").splitlines()).to(equal([self.link]))

        with it("should open it on the folder"):
            expect(parse_qs(urlsplit(self.link).query)["folder"]).to(equal([WORKTREE]))

        with it("should fill its prompt in for the person to send"):
            expect(parse_qs(urlsplit(self.link).query)["q"][0]).to(start_with(NEW_CHAT_PROMPT))

    # The app files a new chat under its repository's name; a chat that opens one has it join its own sidebar section.
    with context("that a titled chat opens a new chat"):
        with before.each:
            folder = self.projects / "C--dev-repo"
            folder.mkdir()
            (folder / f"{CHAT}.jsonl").write_text(_titled("main") + "\n", encoding="utf-8")
            CLOCK[0] += 31
            Chat.load(CHAT).check_in(is_busy=False, name="repo · first words", folder="C:\\dev\\repo")
            self.prompt = _prompt_of(Chats(self.chats, RecordedChatOpener(self.chats / "opened-chats.txt"), CHAT).open(WORKTREE, NEW_CHAT_PROMPT))

        with it("should keep its prompt first"):
            expect(self.prompt).to(start_with(NEW_CHAT_PROMPT))

        with it("should be opened from the chat a call to the chats came from"):
            expect(Chats.load(ToolCall(request=ToolRequest(ChatPointer(CHAT)))).new_chat(WORKTREE, NEW_CHAT_PROMPT).opened_from.id).to(equal(CHAT))

        with it("should have the new chat join the section of the chat that opened it"):
            expect(self.prompt).to(contain('opened from the chat titled "main" in C:\\dev\\repo', "move_sessions"))

    # Two check-ins written over each other left state files that no longer read, beside chats still checking in.
    with context("with a state file that does not read beside a chat that has checked in"):
        with before.each:
            Chat.load(CHAT).check_in(is_busy=False, name="repo · first words")
            damaged = self.chats / "damaged-chat"
            damaged.mkdir()
            (damaged / "chat.json").write_text('{"name": "old", "seen": 1000.0}}', encoding="utf-8")

        with it("should list the chat that reads"):
            expect([chat.id for chat in Chat.every()]).to(equal([CHAT]))

        with context("that has checked in again"):
            with before.each:
                Chat.load("damaged-chat").check_in(is_busy=False, name="repo · second words")

            with it("should list the chat again"):
                expect([chat.id for chat in Chat.every()]).to(equal([CHAT, "damaged-chat"]))

    # Card b11a00a8e062: a cdd server left hung behind the front door kept a chat's chat.json open, and each check-in on
    # the new server retried its read for about 100 s under the chat's check-in lock, so the check-ins arriving every
    # second took every worker thread and board.overview never answered.
    with context("with a state file another process holds open, refusing every read and rename of it"):
        with before.each:
            Chat.load(CHAT).check_in(is_busy=False, name="repo · first words")
            Chat.state_held_seconds = HELD_SECONDS_IN_SPECS
            self.held = _HeldByAnotherProcess(self.chats / CHAT / STATE_FILE)
            self.held.start()

        with after.each:
            self.held.stop()
            Chat.state_held_seconds = STATE_HELD_SECONDS

        with it("should refuse its check-in, naming the state file held"):
            expect(lambda: Chat.load(CHAT).check_in(is_busy=True)).to(raise_error(ChatStateFileHeld, contain(str(self.chats / CHAT / STATE_FILE))))

        with it("should take its next check-in once the file is let go"):
            try:
                Chat.load(CHAT).check_in(is_busy=True)
            except ChatStateFileHeld:
                pass
            self.held.stop()
            Chat.load(CHAT).check_in(is_busy=True)
            expect(Chat.every()[0].is_busy).to(equal(True))

    # #137: ~/.claude/cdd-chats keeps a folder for every chat that ever checked in, and every board reading parsed each
    # one's state to find the few open. A chat the person archived or closed has no Claude Code process any more.
    # A chat closed long ago keeps its folder; it last checked in an hour ago.
    with context("with many chats gone long ago, beside one live"):
        with before.each:
            for number in range(GONE_CHATS):
                Chat.load(f"gone-{number}").check_in(is_busy=False, name="old words")
            CLOCK[0] += 3600
            Chat.load(CHAT).check_in(is_busy=False, name="repo · first words")
            self.read = []
            self.reading = patch.object(JsonFile, "read", _noting_reads(self.read, JsonFile.read))
            self.reading.start()

        with after.each:
            self.reading.stop()

        with it("should list the live one"):
            expect([chat.id for chat in Chat.every()]).to(equal([CHAT]))

        with it("should read the state of none gone long ago"):
            [chat.name for chat in Chat.every()]
            expect(set(self.read)).to(equal({CHAT}))

    # Card bdf717056bba: a check-in that waited on its own chat's check-in lock never answered, and every later check-in
    # of that chat, one a second from its chat bar, waited behind it until the cdd server's 40 shared worker threads
    # were all held and no call of any chat was answered.
    with context("that checks in"):
        with before.each:
            self.answered = []
            checking_in = threading.Thread(target=lambda: self.answered.append(Chat.load(CHAT).check_in(is_busy=False, name="repo · first words")), daemon=True)
            checking_in.start()
            checking_in.join(timeout=0.5)

        with it("should answer the check-in without waiting on itself"):
            expect(self.answered).to(equal([[]]))

    # (S) Chat --> Check In With Board
    with context("that has checked in"):
        with before.each:
            Chat.load(CHAT).check_in(is_busy=True, name="repo · first words")

        with it("should be listed by its id"):
            expect([chat.id for chat in Chat.every()]).to(equal([CHAT]))

        with it("should say a turn is running"):
            expect(Chat.every()[0].is_busy).to(equal(True))

        with it("should go by the name its mod sent while the app has given it no title"):
            expect(Chat.every()[0].name).to(equal("repo · first words"))

        with it("should name no folder while its mod has sent none"):
            expect(Chat.every()[0].folder).to(equal(""))

        # The board finds a ticket's chat by the worktree the chat works in.
        with context("from the folder it works in"):
            with before.each:
                Chat.load(CHAT).check_in(is_busy=False, name="repo · first words", folder="C:/dev/repo-checkout-flow")

            with it("should name that folder"):
                expect(Chat.every()[0].folder).to(equal("C:/dev/repo-checkout-flow"))

            # A chat's comments read the session its folder has open, so a check-in naming none must not lose it.
            with context("that checks in again naming no folder"):
                with before.each:
                    Chat.load(CHAT).check_in(is_busy=True)

                with it("should still name that folder"):
                    expect(Chat.every()[0].folder).to(equal("C:/dev/repo-checkout-flow"))

        with context("with a title the app wrote into its transcript, read at a later check-in"):
            with before.each:
                folder = self.projects / "C--dev-repo"
                folder.mkdir()
                (folder / f"{CHAT}.jsonl").write_text("\n".join([_titled("Board review"), '{"type":"user"}', _titled("Session board handoff review")]) + "\n", encoding="utf-8")
                CLOCK[0] += 31
                Chat.load(CHAT).check_in(is_busy=False, name="repo · first words")

            with it("should go by the latest title"):
                expect(Chat.every()[0].name).to(equal("Session board handoff review"))

            # The chat keeps the transcript it found, so a later title read does not search the projects folder again.
            with context("that the chat renamed, read at a later check-in after the projects folder moved"):
                with before.each:
                    transcript = self.projects / "C--dev-repo" / f"{CHAT}.jsonl"
                    transcript.write_text(transcript.read_text(encoding="utf-8") + _titled("Renamed review") + "\n", encoding="utf-8")
                    moved = Path(SPEC_FOLDERS.made(prefix="claude-config-moved-"))
                    os.environ["CLAUDE_CONFIG_DIR"] = str(moved)
                    CLOCK[0] += 31
                    Chat.load(CHAT).check_in(is_busy=False, name="repo · first words")

                with it("should go by the new title from the transcript it kept"):
                    expect(Chat.every()[0].name).to(equal("Renamed review"))

            # Card 1994f1f8d0bb: a long chat's transcript reached 423 MB, and reading it whole every half minute held a
            # check-in for a minute on a busy cdd server, so the chat looked gone and sends to it were refused.
            with it("should keep how far it read the transcript, to its end"):
                expect(_read_to()).to(equal((self.projects / "C--dev-repo" / f"{CHAT}.jsonl").stat().st_size))

            with context("that grew since it was read, its last line still being written, read at a later check-in"):
                with before.each:
                    self.transcript = self.projects / "C--dev-repo" / f"{CHAT}.jsonl"
                    self.whole_lines = _appended(self.transcript, '{"type":"user"}\n' + _titled("Half written")[:20])
                    CLOCK[0] += 31
                    Chat.load(CHAT).check_in(is_busy=False, name="repo · first words")

                with it("should read on only to the end of its last whole line"):
                    expect(_read_to()).to(equal(self.whole_lines))

                with it("should keep its title, since the line being written is not whole yet"):
                    expect(Chat.every()[0].name).to(equal("Session board handoff review"))

                with context("once that line is whole"):
                    with before.each:
                        _appended(self.transcript, _titled("Half written")[20:] + "\n")
                        CLOCK[0] += 31
                        Chat.load(CHAT).check_in(is_busy=False, name="repo · first words")

                    with it("should go by the title it names"):
                        expect(Chat.every()[0].name).to(equal("Half written"))

        # An idle chat's mod checks in every IDLE_CHECK_IN_SECONDS, and a cdd server restarting, as a repin restarts it,
        # drops the check-ins made while it is down: the chat's mod is still loaded, so a send must still reach it.
        with context("that missed its idle check-ins while the cdd server restarted"):
            with before.each:
                CLOCK[0] += IDLE_CHECK_IN_SECONDS * 2 + 1

            with it("should still be listed"):
                expect([chat.id for chat in Chat.every()]).to(equal([CHAT]))

            with it("should take a command sent to it"):
                Chat.load(CHAT).send("fill", "Comment on ticket main: send me")
                expect(_said(Chat.load(CHAT).check_in(is_busy=False))).to(equal([("fill", "Comment on ticket main: send me")]))

        # A chat closed in the Claude app stops checking in, though the app may keep its process running (#137).
        with context("that has stopped checking in"):
            with before.each:
                CLOCK[0] += CHAT_GONE_SECONDS

            with it("should leave the list"):
                expect(Chat.every()).to(be_empty)

            with it("should refuse a command sent to it"):
                expect(lambda: Chat.load(CHAT).send("fill", "a comment")).to(raise_error(ChatNotConnectedError))

            # Card 1994f1f8d0bb: a chat whose mod stopped checking in after a cdd restart looked the same as one gone.
            with it("should say how long ago it last checked in, and to reload its plugins if it is still open"):
                expect(lambda: Chat.load(CHAT).send("fill", "a comment")).to(raise_error(ChatNotConnectedError, contain(f"last checked in {CHAT_GONE_SECONDS} seconds ago", "/reload-plugins")))

        # (S) Person --> Send Command To Chat
        with context("that has been sent a command"):
            with before.each:
                Chat.load(CHAT).send("command", "/actions-validate stories-story-map")

            with it("should get the command at its next check-in"):
                expect(_said(Chat.load(CHAT).check_in(is_busy=True))).to(equal([("command", "/actions-validate stories-story-map")]))

            with it("should get it only once"):
                Chat.load(CHAT).check_in(is_busy=True)
                expect(Chat.load(CHAT).check_in(is_busy=True)).to(be_empty)

            # (S) Person --> View Chat Messages
            with it("should show the command waiting among its messages"):
                expect(data_of(Chat.load(CHAT).messages()[0])).to(have_keys({"kind": "command", "text": "/actions-validate stories-story-map", "sent_at": 1000.0, "state": "waiting", "reason": ""}))

            # (S) Person --> Remove Chat Message
            with context("that a person has removed"):
                with before.each:
                    Chat.load(CHAT).remove(Chat.load(CHAT).messages()[0].message)

                with it("should no longer show it"):
                    expect(Chat.load(CHAT).messages()).to(be_empty)

                with it("should give the chat nothing at its next check-in"):
                    expect(Chat.load(CHAT).check_in(is_busy=True)).to(be_empty)

            with context("that the chat has taken"):
                with before.each:
                    self.taken = Chat.load(CHAT).check_in(is_busy=True)[0]

                with it("should show the command as taken, not yet shown"):
                    expect(_states()).to(equal(["taken"]))

                # The mod holds a taken command for a moment before it confirms it, and a resend in that moment would
                # have the chat show it twice.
                with context("that a person resends while the chat may still be showing it"):
                    with it("should refuse, naming the message"):
                        expect(lambda: Chat.load(CHAT).resend(self.taken.message)).to(raise_error(ChatMessageMayBeShowing, contain(self.taken.message)))

                    with it("should keep the command taken, for the chat's confirm"):
                        try:
                            Chat.load(CHAT).resend(self.taken.message)
                        except ChatMessageMayBeShowing:
                            pass
                        expect(_states()).to(equal(["taken"]))

                # A mod that reloads forgets what it took, so a command taken long ago and never confirmed can be resent.
                with context("that a person resends once the chat has had time to show it"):
                    with before.each:
                        CLOCK[0] += SHOWING_SECONDS + 1
                        Chat.load(CHAT).resend(self.taken.message)

                    with it("should show the command waiting again"):
                        expect(_states()).to(equal(["waiting"]))

                    with context("that the chat confirms it showed after all"):
                        with before.each:
                            Chat.load(CHAT).confirm(self.taken.message, is_shown=True)

                        with it("should show the command as shown"):
                            expect(_states()).to(equal(["shown"]))

                        with it("should give the chat nothing at its next check-in"):
                            expect(Chat.load(CHAT).check_in(is_busy=False)).to(be_empty)

                with context("that the chat has shown"):
                    with before.each:
                        Chat.load(CHAT).confirm(self.taken.message, is_shown=True)

                    with it("should show the command as shown in the chat"):
                        expect(_states()).to(equal(["shown"]))

                    # (S) Chat --> Finish Chat Command
                    with context("that has finished running"):
                        with before.each:
                            Chat.load(CHAT).finish(self.taken.message)

                        with it("should show the command as done"):
                            expect(_states()).to(equal(["done"]))

                    # A mod that reloads mid-turn forgets the commands it was running, so the chat's own check-ins finish them.
                    with context("that the chat has worked on through a turn"):
                        with before.each:
                            Chat.load(CHAT).check_in(is_busy=True)

                        with context("that has ended"):
                            with before.each:
                                Chat.load(CHAT).check_in(is_busy=False)

                            with it("should show the command as done"):
                                expect(_states()).to(equal(["done"]))

                    with context("that the chat has not yet started a turn for"):
                        with before.each:
                            Chat.load(CHAT).check_in(is_busy=False)

                        with it("should still show the command as shown"):
                            expect(_states()).to(equal(["shown"]))

                # A fill typed as a turn starts is refused (no_composer); it waits for the turn to end, never lost.
                with context("that the chat could not show"):
                    with before.each:
                        Chat.load(CHAT).confirm(self.taken.message, is_shown=False, reason="a Stop stands")

                    with it("should show the command waiting again"):
                        expect(_states()).to(equal(["waiting"]))

                    with it("should say why"):
                        expect(Chat.load(CHAT).messages()[0].reason).to(equal("a Stop stands"))

                    with it("should keep it from the chat's check-ins until a while has passed"):
                        expect(Chat.load(CHAT).check_in(is_busy=False)).to(be_empty)

                    with it("should keep it from the chat while a turn runs"):
                        CLOCK[0] += REDELIVER_SECONDS
                        expect(Chat.load(CHAT).check_in(is_busy=True)).to(be_empty)

                    with it("should give it to the chat at its first idle check-in after that while"):
                        CLOCK[0] += REDELIVER_SECONDS
                        expect(_said(Chat.load(CHAT).check_in(is_busy=False))).to(equal([("command", "/actions-validate stories-story-map")]))

                    with it("should say it failed, because the chat has gone, once the chat stops checking in"):
                        CLOCK[0] += CHAT_GONE_SECONDS
                        expect(Chat.load(CHAT).messages()[0].state).to(equal("failed"))

                with context("that the chat could not show as often as a message may be refused"):
                    with before.each:
                        _refused_again(self.taken.message, MOST_REFUSALS)

                    with it("should show the command as failed"):
                        expect(_states()).to(equal(["failed"]))

                    with it("should say why"):
                        expect(Chat.load(CHAT).messages()[0].reason).to(equal("a Stop stands"))

                    # (S) Person --> Resend Chat Message
                    with context("that a person has resent"):
                        with before.each:
                            Chat.load(CHAT).resend(self.taken.message)

                        with it("should show the command waiting again"):
                            expect(_states()).to(equal(["waiting"]))

                        with it("should let go of why it failed"):
                            expect(Chat.load(CHAT).messages()[0].reason).to(equal(""))

                        with it("should give the command to the chat at its next check-in"):
                            expect(_said(Chat.load(CHAT).check_in(is_busy=True))).to(equal([("command", "/actions-validate stories-story-map")]))

            with context("that is followed by more messages than the chat keeps"):
                # Each message is a file, so the chat keeps three here rather than the twenty it keeps for the board.
                with before.each:
                    Chat.kept_messages = 3
                    for number in range(5):
                        Chat.load(CHAT).send("submit", f"message {number}")
                    Chat.load(CHAT).check_in(is_busy=False)

                with it("should keep only the latest, newest first"):
                    expect([message.text for message in Chat.load(CHAT).messages()][:2]).to(equal(["message 4", "message 3"]))

                with it("should keep no more than it shows"):
                    expect(len(Chat.load(CHAT).messages())).to(equal(3))

            # A failed message forgotten before it moves on would read as gone, and its sender would take it as handled.
            with context("that the chat could not show, followed by more finished messages than the chat keeps"):
                with before.each:
                    Chat.kept_messages = 3
                    self.refused = Chat.load(CHAT).mailbox.put("submit", "refused")
                    _refused_again(self.refused.message, MOST_REFUSALS)
                    self.finished = []
                    for number in range(Chat.kept_messages + 1):
                        self.finished.append(Chat.load(CHAT).mailbox.put("submit", f"message {number}").message)
                        Chat.load(CHAT).check_in(is_busy=False)
                        Chat.load(CHAT).confirm(self.finished[-1], is_shown=True)
                        Chat.load(CHAT).finish(self.finished[-1])
                    Chat.load(CHAT).check_in(is_busy=False)

                with it("should still hold the failed message, failed"):
                    expect(Chat.load(CHAT).mailbox.message(self.refused.message).state).to(equal("failed"))

                with it("should forget the oldest finished message past those it keeps"):
                    expect([Chat.load(CHAT).mailbox.message(message) is None for message in self.finished]).to(equal([True, False, False, False]))

        # (S) Refactor Story UI App To Web Domain Access: a story's acceptance-test link opens the file in the chat bar's
        # file viewer of the chat the Story UI editor was opened from.
        with context("that has been sent a file to open in its file viewer during a turn"):
            with before.each:
                Chat.load(CHAT).send("open_file", "move-work-forward-from-chat-bar/open_story_ui_story.test.py")

            with it("should get the file at its next check-in, a turn running or not"):
                expect(_said(Chat.load(CHAT).check_in(is_busy=True))).to(equal([("open_file", "move-work-forward-from-chat-bar/open_story_ui_story.test.py")]))

        # (S) Toggle Practices In The Files App: a practice turned on or off in the Files app shows on the chat bar too.
        with context("that has been sent a refresh during a turn"):
            with before.each:
                Chat.load(CHAT).send("refresh", "practices")

            with it("should get the refresh at its next check-in, a turn running or not"):
                expect(_said(Chat.load(CHAT).check_in(is_busy=True))).to(equal([("refresh", "practices")]))

        with context("that has been sent a fill during a turn"):
            with before.each:
                Chat.load(CHAT).send("fill", "Write a handoff")

            with it("should hold the fill while the turn runs"):
                expect(Chat.load(CHAT).check_in(is_busy=True)).to(be_empty)

            with it("should hand the fill over once the turn has ended"):
                expect(_said(Chat.load(CHAT).check_in(is_busy=False))).to(equal([("fill", "Write a handoff")]))

    # Card 3950cfa1e48b: the CDD Kanban read chat.messages every 2 s while the page sat still; it holds one waiting call
    # instead, answered as soon as a message is sent, taken, shown, finished or removed.
    with context("whose messages a page waits on"):
        with before.each:
            Chat.load(CHAT).check_in(is_busy=False)
            Chat.load(CHAT).send("fill", "Write a handoff")
            self.read = Chat.load(CHAT).messages_after(0, wait_seconds=0)

        with it("should say what its messages read as"):
            expect(self.read.version != 0).to(equal(True))

        with it("should list its messages with it"):
            expect([message.text for message in self.read.messages]).to(equal(["Write a handoff"]))

        with context("unchanged since the page read them"):
            with it("should answer them unchanged once the wait ends"):
                started = time.monotonic()
                answered = Chat.load(CHAT).messages_after(self.read.version, wait_seconds=0.05)
                expect([answered.version, time.monotonic() - started >= 0.05]).to(equal([self.read.version, True]))

        with context("with the message taken by the chat since the page read them"):
            with it("should answer at once with the message taken"):
                Chat.load(CHAT).check_in(is_busy=False)
                started = time.monotonic()
                answered = Chat.load(CHAT).messages_after(self.read.version, wait_seconds=5)
                expect([time.monotonic() - started < 1, [message.state for message in answered.messages]]).to(equal([True, ["taken"]]))

        with context("with a message sent while the page waits"):
            with it("should answer as soon as it is sent"):
                answers: list = []
                waiting = threading.Thread(target=lambda: answers.append(Chat.load(CHAT).messages_after(self.read.version, wait_seconds=5)))
                started = time.monotonic()
                waiting.start()
                time.sleep(0.02)
                Chat.load(CHAT).send("command", "/mark-loop")
                waiting.join(5)
                expect([time.monotonic() - started < 0.5, len(answers[0].messages) if answers else 0]).to(equal([True, 2]))


with description("a new chat's link") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.link = Chats(Path(SPEC_FOLDERS.made()), RecordedChatOpener(Path(SPEC_FOLDERS.made()) / "opened.txt")).new_chat(WORKTREE, NEW_CHAT_PROMPT).link
        self.prompt = parse_qs(urlsplit(self.link).query)["q"][0]

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should keep the prompt it was given first"):
        expect(self.prompt).to(start_with(NEW_CHAT_PROMPT))

    # The Claude app can open a new chat in another folder than its link names, such as the folder last used, and a
    # chat that works on in that folder changes another repository's sessions and branches.
    with it("should tell the chat the folder it was opened for, and to stop and tell the person when it works in another"):
        expect([WORKTREE in self.prompt, "stop" in self.prompt.lower()]).to(equal([True, True]))
