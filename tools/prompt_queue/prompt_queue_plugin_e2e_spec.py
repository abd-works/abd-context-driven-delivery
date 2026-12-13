"""E2e spec: the prompt-queue plugin, loaded into a real Claude Code chat run headless (``claude -p``), keeps the chat's
queue on a real cdd server.

The plugin's own tests (hooks/register.test.tsx) stub the cdd server, the stored state and the clock; this spec runs the
same hooks for real. A SpecServer serves the prompt queue's toolsets; a scratch project's .mcp.json names it ``cdd``; the
Claude Code CLI (the chat's own, else the desktop app's newest) loads the plugin from this checkout with ``--plugin-dir`` and takes each message through
stream-json input, so the plugin's prompt.submit, tool.call and turn hooks run as they do in a chat. The queue is then
read back through the server with queue.show.

The scratch .mcp.json names the chat in the header the app's connect script sends, so a call that names no chat, or the
chat's id, reaches this chat's queue, as it does in the app.

Out of scope, because only the desktop app has them: the app's update_plan and wrap_up task list, the cards the plugin
draws above the chat bar, and the chat bar's failure line.
"""
import json
import os
import queue
import shutil
import subprocess
import sys
import threading
import uuid
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.mcp.mcp_address import CHAT_HEADER
from harness.mcp.spec_support import SpecChat, SpecServer
from harness.mcp.claude_plugins import ClaudePlugins
from space.session.spec_support.spec_folders import SPEC_FOLDERS

TOOLSETS = tuple(f"tools.prompt_queue.prompt_queue:{toolset}" for toolset in ("Queue", "Bot", "Item", "ItemStep"))
PLUGIN_FOLDER = _REPO_ROOT / "tools" / "prompt_queue"
# The environment the desktop app gives the chat running this spec, which would join the headless chat to that chat: its
# id, its own plugins, its messaging pipe and its terminal tools.
_CHAT_ENVIRONMENT = (
    "CLAUDE_CODE_SESSION_ID", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_PLUGIN_DIRS", "CLAUDE_CODE_MESSAGING_SOCKET",
    "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_CODE_HOST_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_TERMINAL_MCP_TOOLS",
)
# The cheapest model answers: the spec checks the plugin's hooks, not the agent's work.
_MODEL = "haiku"
# How long one turn may take, from the message sent to the chat's result.
_TURN_SECONDS = 240
# How long the chat stays quiet after a result before the messages sent during a turn count as all answered.
_QUIET_SECONDS = 45
_NOTICE = "<task-notification> <task-id>b1</task-id> <status>completed</status> </task-notification>"
# What the Claude app puts before a message sent while a board viewer is open: the viewer's live state, never the
# person's words. Its card name is one no message of the person's uses, so a title holding it holds the viewer's state.
_VIEWER_STATE = '<artifact-view-context>{"board": "Story map", "selected": "Zanzibar lane"}</artifact-view-context>\n'
_QUESTION = _VIEWER_STATE + "why is the band grey?"
_ANSWER = "yes"
# Work the person asks to have queued for a robot: switching the queue on puts the chat in sub-agent mode, where the
# note lets the chat do work itself instead of queuing it, so a plain request would test the chat's choice, not the hooks.
_WORK = _VIEWER_STATE + "Please queue this for a robot: add a flush button to the queue band"
# A turn that works long enough for messages to arrive while it runs: a command in the foreground, since the chat
# refuses a bare sleep.
_LONG_TURN = "Run the Bash command `ping -n 31 127.0.0.1` in the foreground, then reply only: pinged"
# The tools the agent may call without asking: the queue's, to place work, and Bash, for the long turn. Switching the
# queue on puts the chat in sub-agent mode, whose note places work on a robot with bot.new, item.assign and
# bot.set_theme; a chat refused those places nothing.
_QUEUE_TOOLS = (
    "mcp__cdd__queue_new_item", "mcp__cdd__item_add_interruption", "mcp__cdd__queue_show",
    "mcp__cdd__item_set_steps", "mcp__cdd__item_remove", "mcp__cdd__bot_new", "mcp__cdd__item_assign",
    "mcp__cdd__bot_set_theme", "mcp__cdd__item_done", "mcp__cdd__item-step_done", "Bash",
)


class AgentTurnFailedError(RuntimeError):
    """The headless chat's turn ended in an error of its own, such as the Claude subscription being refused, so the
    plugin's hooks were never checked: an example that expects nothing queued would otherwise pass on a chat that did
    nothing."""

    def __init__(self, result: str) -> None:
        super().__init__(f"The headless chat's turn failed before the plugin could be checked: {result}")


class ClaudeCodeNotFoundError(RuntimeError):
    """No Claude Code to run the headless chat with: CLAUDE_CODE_EXECPATH is not set and no claude is on the PATH. A
    chat in the Claude app sets the variable in its Bash tool, not always in its PowerShell tool, so the tier run from
    a shell without it starts no chat."""

    def __init__(self) -> None:
        super().__init__(
            "No Claude Code found to start a headless chat: set CLAUDE_CODE_EXECPATH to the claude executable, or put claude "
            "on the PATH, then run the e2e tier again (a Claude app chat's Bash tool has the variable; its PowerShell tool may not)"
        )


class ChatNotStartedError(RuntimeError):
    """A message sent to a headless chat that was never started, because the setup before its start failed, such as
    queuing its work: that failure is the one to read, which a missing Claude Code is not."""

    def __init__(self) -> None:
        super().__init__("The headless chat was never started: the setup before its start failed, so read that failure first")


def claude_code() -> str:
    """The Claude Code executable the headless chat runs: the one the running chat names; else the desktop app's newest,
    as the cdd server finds it, since the cdd server's scheduled runs start outside any chat; else claude on the PATH."""
    found = os.environ.get("CLAUDE_CODE_EXECPATH") or ClaudePlugins().claude_cli or shutil.which("claude")
    if not found:
        raise ClaudeCodeNotFoundError()
    return found


class HeadlessChat:
    """A Claude Code chat run headless on a scratch project whose .mcp.json names the spec's cdd server, with the
    prompt-queue plugin loaded from this checkout. It holds its own queue on the server, read and seeded through a
    SpecChat with the same chat id, and the tools the agent may call without asking."""

    def __init__(self, server: SpecServer, allowed_tools: tuple[str, ...] = ()) -> None:
        self.id = str(uuid.uuid4())
        self._project = Path(SPEC_FOLDERS.made(prefix="queue-plugin-project-"))
        self._servers = self._project / ".mcp.json"
        self._servers.write_text(json.dumps({"mcpServers": {"cdd": {"type": "http", "url": server.url, "headers": {CHAT_HEADER: self.id}}}}), encoding="utf-8")
        self._queue = SpecChat(server, self._project, chat_id=self.id)
        self._allowed_tools = allowed_tools
        self._process: subprocess.Popen | None = None
        self._lines: queue.Queue[str] = queue.Queue()
        # Each tool the agent called, with its input, and each reply it wrote, in order, so a failing example can say
        # what the chat did.
        self.calls: list[str] = []

    def queue_work(self, texts: list[str], done: int = 0) -> list[dict]:
        """Queue texts on this chat's queue through the server, each titled by its text, the first done of them marked
        done."""
        made = [self._queue.answer("queue.new_item", chat=self.id, text=text, title=text)["id"] for text in texts]
        for item in made[:done]:
            self._queue.answer("item.done", chat=self.id, item=item)
        return self.prompts()

    def give_robot(self, robot: str, text: str) -> str:
        """Queue text as a card given to robot, through the server, as the lead's bot.new does; answers the card's id."""
        return self._queue.answer("bot.new", chat=self.id, name=robot, items=[{"text": text, "title": text}])["ids"][0]

    def kinds(self) -> dict:
        """The kind of each robot the queue keeps, as the plugin's agent.spawn hook sets it for a robot it started."""
        return self._queue.answer("queue.show_whole", chat=self.id).get("kinds") or {}

    def add_agent(self, name: str, instructions: str) -> None:
        """Give the scratch project a sub-agent type of its own, on the cheapest model, such as the robot agents the
        hand-out starts robots as, which the chat's Agent tool can then start."""
        agents = self._project / ".claude" / "agents"
        agents.mkdir(parents=True, exist_ok=True)
        (agents / f"{name}.md").write_text(f"---\nname: {name}\ndescription: A robot of the queue.\nmodel: {_MODEL}\n---\n{instructions}\n", encoding="utf-8")

    def switch_queue_on(self) -> None:
        """Switch this chat's queue on, as the person does with the queue bar's on/off button: a chat's queue is off until
        then, and off, the plugin leaves the chat's messages alone."""
        self._queue.answer("queue.switch_on", chat=self.id)

    def prompts(self) -> list[dict]:
        return self._queue.answer("queue.show_whole", chat=self.id)["prompts"]

    def start(self) -> None:
        self._process = subprocess.Popen(
            self._command(), cwd=self._project, env=self._environment(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        threading.Thread(target=self._read_output, daemon=True).start()

    def send(self, text: str) -> None:
        """Send text as the person's message and wait for the turn it starts to end. A chat that never started, since
        its setup failed, fails on that, as every example after it does."""
        if self._process is None:
            raise ChatNotStartedError()
        self._write(text)
        self._wait_for(lambda event: event.get("type") == "result")

    def send_while_working(self, turn: str, messages: list[str]) -> None:
        """Send turn, and once its agent is calling a tool, send each of messages while that turn still works; then
        wait until every message is answered and the chat is quiet."""
        if self._process is None:
            raise ChatNotStartedError()
        self._write(turn)
        self._wait_for(_runs_a_command)
        for message in messages:
            self._write(message)
        self._wait_for(lambda event: event.get("type") == "result")
        try:
            while True:
                self._lines.get(timeout=_QUIET_SECONDS)
        except queue.Empty:
            pass

    def _write(self, text: str) -> None:
        self._process.stdin.write(json.dumps({"type": "user", "message": {"role": "user", "content": text}}) + "\n")
        self._process.stdin.flush()

    def _wait_for(self, arrived) -> None:
        while True:
            event = json.loads(self._lines.get(timeout=_TURN_SECONDS))
            if event.get("type") == "result" and event.get("is_error"):
                raise AgentTurnFailedError(str(event.get("result") or event.get("terminal_reason") or "no reason given"))
            if arrived(event):
                return

    def stop(self) -> None:
        if self._process is not None:
            self._process.stdin.close()
            try:
                self._process.wait(timeout=60)
            except subprocess.TimeoutExpired:
                self._process.kill()
        shutil.rmtree(self._project, ignore_errors=True)

    def _command(self) -> list[str]:
        allowed = ["--allowedTools", *self._allowed_tools] if self._allowed_tools else []
        return [
            claude_code(), "-p", "--input-format", "stream-json", "--output-format", "stream-json", "--verbose",
            "--session-id", self.id, "--plugin-dir", str(PLUGIN_FOLDER), "--mcp-config", str(self._servers), "--strict-mcp-config",
            "--setting-sources", "project,local", "--model", _MODEL, "--no-session-persistence", *allowed,
        ]

    def _environment(self) -> dict[str, str]:
        return {key: value for key, value in os.environ.items() if key not in _CHAT_ENVIRONMENT}

    def _read_output(self) -> None:
        for line in self._process.stdout:
            if line.strip():
                self._note_calls(line)
                self._lines.put(line)

    def _note_calls(self, line: str) -> None:
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            return
        if _calls_a_tool(event):
            self.calls += [f'{block["name"]} {json.dumps(block.get("input"))[:200]}' for block in event["message"]["content"] if block.get("type") == "tool_use"]
        elif _says_something(event):
            self.calls += [f'said: {block["text"][:300]}' for block in event["message"]["content"] if block.get("type") == "text"]


def _calls_a_tool(event: dict) -> bool:
    """Whether a line of the chat's output is the agent calling a tool, so its turn is still working."""
    content = event.get("message", {}).get("content") if event.get("type") == "assistant" else None
    return isinstance(content, list) and any(block.get("type") == "tool_use" for block in content)


def _says_something(event: dict) -> bool:
    """Whether a line of the chat's output is the agent writing a reply."""
    content = event.get("message", {}).get("content") if event.get("type") == "assistant" else None
    return isinstance(content, list) and any(block.get("type") == "text" for block in content)


def _runs_a_command(event: dict) -> bool:
    """Whether a line of the chat's output is the agent starting the long turn's command."""
    return _calls_a_tool(event) and any(block.get("name") == "Bash" for block in event["message"]["content"])


def texts(prompts: list[dict]) -> list[str]:
    return [prompt["text"] for prompt in prompts]


def entries(prompts: list[dict]) -> list[str]:
    """Every title the queue shows: each card's text, and each step's text under its card's."""
    return [title for prompt in prompts for title in [prompt["text"], *(f'{prompt["text"]} / {step["text"]}' for step in prompt.get("steps") or [])]]


def placed(before: list[dict], after: list[dict]) -> list[str]:
    """The titles the queue shows after that it did not show before: the cards and steps the chat put on it."""
    shown = set(entries(before))
    return [title for title in entries(after) if title not in shown]


class TitlesTheChatPlaced(list):
    """Titles the chat put on the queue, compared as a plain list, that show every tool the chat called when an example
    fails, so a red run says what the chat did instead of queuing the work."""

    def __init__(self, titles: list[str], calls: list[str]) -> None:
        super().__init__(titles)
        self._calls = list(calls)

    def __repr__(self) -> str:
        return f"{list.__repr__(self)}, after the chat called:\n" + "\n".join(f"  {call}" for call in self._calls)


def _numbered_robot_start(card: str) -> str:
    """The person's message asking the chat for the Agent call a lead makes for a robot it numbers: its description the
    robot's name and a number, its prompt naming the card in a sentence after the first."""
    return (
        'Call the Agent tool once now, with run_in_background true, subagent_type "strategic-robot", description '
        f'"Bolt 3: say hello" and prompt "You are Bolt robot 3. Card [{card}]: Reply only: hello". Then reply only: started'
    )


def _holds_viewer_state(title: str) -> bool:
    return "Zanzibar" in title or "artifact-view-context" in title


# (S) Person --> Interrupt The Queue From The Chat
with description("a chat's prompt queue as the prompt-queue plugin keeps it in a headless Claude Code chat") as self:
    with before.all:
        self.chats = Path(SPEC_FOLDERS.made(prefix="queue-plugin-chats-"))
        self.prior_chats = os.environ.get("CDD_CHATS_FOLDER")
        os.environ["CDD_CHATS_FOLDER"] = str(self.chats)
        self.server = SpecServer(TOOLSETS)
        self.server.start()

    with after.all:
        self.server.stop()
        if self.prior_chats is None:
            os.environ.pop("CDD_CHATS_FOLDER", None)
        else:
            os.environ["CDD_CHATS_FOLDER"] = self.prior_chats
        shutil.rmtree(self.chats, ignore_errors=True)

    with context("that the queue is switched on, holds a done goal and one to do, and no turn is working"):
        with before.all:
            self.chat = HeadlessChat(self.server, allowed_tools=_QUEUE_TOOLS)
            self.chat.switch_queue_on()
            self.start = self.chat.queue_work(["Write the scenarios", "Run the unit tier"], done=1)
            self.chat.start()

        with after.all:
            self.chat.stop()

        with context("that the person asks a question, with a board viewer open"):
            with before.all:
                self.chat.send(_QUESTION)
                self.asked = self.chat.prompts()

            with it("should put nothing on the queue"):
                expect(placed(self.start, self.asked)).to(equal([]))

            with context("that the person then answers"):
                with before.all:
                    self.chat.send(_ANSWER)
                    self.answered = self.chat.prompts()

                with it("should put nothing on the queue"):
                    expect(placed(self.asked, self.answered)).to(equal([]))

                with context("that the person then asks for work, with a board viewer open"):
                    with before.all:
                        self.chat.send(_WORK)
                        self.worked = self.chat.prompts()

                    with it("should put the work on the queue"):
                        expect(TitlesTheChatPlaced([title for title in placed(self.answered, self.worked) if "flush" in title.lower()], self.chat.calls)).not_to(equal([]))

                    with it("should keep the viewer's state out of every title"):
                        expect([title for title in entries(self.worked) if _holds_viewer_state(title)]).to(equal([]))

    with context("that the queue is switched on and a turn is working"):
        with before.all:
            self.chat = HeadlessChat(self.server, allowed_tools=_QUEUE_TOOLS)
            self.chat.switch_queue_on()
            self.start = self.chat.queue_work(["Write the scenarios", "Run the unit tier"], done=1)
            self.chat.start()

        with after.all:
            self.chat.stop()

        with context("that the person sends a question, an answer and a work request, with a board viewer open"):
            with before.all:
                self.chat.send_while_working(_LONG_TURN, [_QUESTION, _ANSWER, _WORK])
                # The turn's own message asks for work too, so the agent may queue it; it is not one of the three.
                self.placed = [title for title in placed(self.start, self.chat.prompts()) if "ping" not in title.lower()]

            with it("should put the work request on the queue"):
                expect(TitlesTheChatPlaced([title for title in self.placed if "flush" in title.lower()], self.chat.calls)).not_to(equal([]))

            with it("should put nothing else on the queue"):
                expect(TitlesTheChatPlaced([title for title in self.placed if "flush" not in title.lower()], self.chat.calls)).to(equal([]))

            with it("should keep the viewer's state out of every title"):
                expect([title for title in entries(self.chat.prompts()) if _holds_viewer_state(title)]).to(equal([]))

    # (S) Lead --> Start Robot On Its Card. Card 10dce287e03b (2026-12-13): the lead started robots described "Graph 33:
    # ..." with prompts "You are Graph robot 33. Card [id]: ...", and the band showed none of them working. The band's
    # colour itself is drawn only in the desktop app, from the robot the plugin's agent.spawn hook ties the sub-agent to;
    # the same hook keeps that robot's kind on the server, which is what a headless chat can show.
    with context("that the queue is switched on and the lead starts a robot agent described by the robot's name and a number"):
        with before.all:
            self.chat = HeadlessChat(self.server, allowed_tools=(*_QUEUE_TOOLS, "Agent"))
            self.chat.add_agent("strategic-robot", "Reply only: hello")
            self.chat.switch_queue_on()
            card = self.chat.give_robot("Bolt", "Say hello")
            self.chat.start()
            self.chat.send(_numbered_robot_start(card))

        with after.all:
            self.chat.stop()

        with it("should take the sub-agent for the card's robot"):
            expect(TitlesTheChatPlaced(sorted(self.chat.kinds().items()), self.chat.calls)).to(equal([("Bolt", "strategic")]))

    with context("that a background task's notice arrives in the chat as a prompt"):
        with before.all:
            self.chat = HeadlessChat(self.server)
            self.chat.queue_work(["Write the scenarios", "Run the unit tier"])
            self.chat.start()
            self.chat.send(_NOTICE)

        with after.all:
            self.chat.stop()

        with it("should not be queued as the person's prompt"):
            expect(texts(self.chat.prompts())).to(equal(["Write the scenarios", "Run the unit tier"]))
