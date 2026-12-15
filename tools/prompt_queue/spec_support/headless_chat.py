"""A Claude Code chat run headless on a throwaway project and a spec's own cdd server, for the e2e specs that prove what a
real chat does with the prompt queue."""
from __future__ import annotations

import json
import os
import queue
import shutil
import subprocess
import threading
import uuid
from pathlib import Path

from harness.mcp.claude_plugins import ClaudePlugins
from harness.mcp.mcp_address import CHAT_HEADER, PROJECT_HEADER
from harness.mcp.spec_support import SpecChat, SpecServer
from space.session.spec_support.spec_folders import SPEC_FOLDERS

PLUGIN_FOLDER = Path(__file__).resolve().parents[1]
# The model that answers unless a spec names another: most specs check the plugin's hooks, not the agent's work.
CHEAPEST_MODEL = "haiku"
# The environment the desktop app gives the chat running this spec, which would join the headless chat to that chat: its
# id, its own plugins, its messaging pipe and its terminal tools.
_CHAT_ENVIRONMENT = (
    "CLAUDE_CODE_SESSION_ID", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_PLUGIN_DIRS", "CLAUDE_CODE_MESSAGING_SOCKET",
    "CLAUDE_CODE_MESSAGING_TOKEN", "CLAUDE_CODE_HOST_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_TERMINAL_MCP_TOOLS",
)
# How long one turn may take, from the message sent to the chat's result.
TURN_SECONDS = 240
# How long the chat stays quiet after a result before the messages sent during a turn count as all answered.
_QUIET_SECONDS = 45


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

    def __init__(self, server: SpecServer, allowed_tools: tuple[str, ...] = (), project: Path | None = None, model: str = CHEAPEST_MODEL, turn_seconds: int = TURN_SECONDS) -> None:
        """project is the scratch project the chat works on, removed when the chat stops; an empty one is made when none
        is given. model answers, and turn_seconds is how long one turn of it may take."""
        self.id = str(uuid.uuid4())
        # A project given is named to the server, so its tools find the project's files by their paths from its root;
        # the plugin's own calls name none, so an empty project is not named, and both reach the same queue.
        self._named = {PROJECT_HEADER: str(project)} if project else {}
        self._project = project or Path(SPEC_FOLDERS.made(prefix="queue-plugin-project-"))
        self._model = model
        self._turn_seconds = turn_seconds
        self._servers = self._project / ".mcp.json"
        self._servers.write_text(json.dumps({"mcpServers": {"cdd": {"type": "http", "url": server.url, "headers": {CHAT_HEADER: self.id, **self._named}}}}), encoding="utf-8")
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
        (agents / f"{name}.md").write_text(f"---\nname: {name}\ndescription: A robot of the queue.\nmodel: {CHEAPEST_MODEL}\n---\n{instructions}\n", encoding="utf-8")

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

    def send(self, text: str) -> str:
        """Send text as the person's message, wait for the turn it starts to end, and answer the reply it ends with. A chat that never started, since
        its setup failed, fails on that, as every example after it does."""
        if self._process is None:
            raise ChatNotStartedError()
        self._write(text)
        return str(self._wait_for(lambda event: event.get("type") == "result").get("result") or "")

    def whole_queue(self) -> dict:
        """The whole queue the chat holds: its cards, its bots and their themes."""
        return self._queue.answer("queue.show_whole", chat=self.id)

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

    def _wait_for(self, arrived) -> dict:
        while True:
            event = json.loads(self._lines.get(timeout=self._turn_seconds))
            if event.get("type") == "result" and event.get("is_error"):
                raise AgentTurnFailedError(str(event.get("result") or event.get("terminal_reason") or "no reason given"))
            if arrived(event):
                return event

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
            "--setting-sources", "project,local", "--model", self._model, "--no-session-persistence", *allowed,
        ]

    def _environment(self) -> dict[str, str]:
        """This process's environment without what joins the chat to the one running the spec. The chat keeps no memory, which
        it would write in the person's own Claude folder."""
        kept = {key: value for key, value in os.environ.items() if key not in _CHAT_ENVIRONMENT}
        return {**kept, "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}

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
