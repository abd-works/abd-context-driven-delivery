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
import shutil
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.mcp.spec_support import SpecServer
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.prompt_queue.spec_support.headless_chat import HeadlessChat

TOOLSETS = tuple(f"tools.prompt_queue.prompt_queue:{toolset}" for toolset in ("Queue", "Bot", "Item", "ItemStep"))
_NOTICE = "<task-notification> <task-id>b1</task-id> <status>completed</status> </task-notification>"
# What the Claude app puts before a message sent while a board viewer is open: the viewer's live state, never the
# person's words. Its card name is one no message of the person's uses, so a title holding it holds the viewer's state.
_VIEWER_STATE = '<artifact-view-context>{"board": "Story map", "selected": "Zanzibar lane"}</artifact-view-context>\n'
_QUESTION = _VIEWER_STATE + "why is the band grey?"
_ANSWER = "yes"
# Work the person asks to have queued for a robot: switching the queue on puts the chat in sub-agent mode, where the
# note lets the chat do work itself instead of queuing it, so a plain request would test the chat's choice, not the hooks.
_WORK = _VIEWER_STATE + "Please queue this for a robot: add a flush button to the queue band"
# The command the long turn runs: no other message names it, so a card holding it was placed for that turn.
_LONG_COMMAND = "ping -n 31 127.0.0.1"
# A turn that works long enough for messages to arrive while it runs: a command in the foreground, since the chat
# refuses a bare sleep.
_LONG_TURN = f"Run the Bash command `{_LONG_COMMAND}` in the foreground, then reply only: pinged"
# The tools the agent may call without asking: the queue's, to place work, and Bash, for the long turn. Switching the
# queue on puts the chat in sub-agent mode, whose note places work on a robot with bot.new, item.assign and
# bot.set_theme; a chat refused those places nothing.
_QUEUE_TOOLS = (
    "mcp__cdd__queue_new_item", "mcp__cdd__item_add_interruption", "mcp__cdd__queue_show",
    "mcp__cdd__item_set_steps", "mcp__cdd__item_remove", "mcp__cdd__bot_new", "mcp__cdd__item_assign",
    "mcp__cdd__bot_set_theme", "mcp__cdd__item_done", "mcp__cdd__item-step_done", "Bash",
)


def texts(prompts: list[dict]) -> list[str]:
    return [prompt["text"] for prompt in prompts]


def card_line(prompt: dict) -> str:
    """What a card shows: its robot, its title and its text, since the chat may name the work in any of them, such as
    the title of a card it gives a robot it names for the work."""
    return " ".join(part for part in (prompt.get("robot"), prompt.get("title"), prompt["text"]) if part)


def entries(prompts: list[dict]) -> list[str]:
    """Every title the queue shows: each card's robot, title and text, and each step's text under its card's."""
    return [title for prompt in prompts for title in [card_line(prompt), *(f'{card_line(prompt)} / {step["text"]}' for step in prompt.get("steps") or [])]]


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
                self.placed = [title for title in placed(self.start, self.chat.prompts()) if _LONG_COMMAND not in title]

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
