"""A real lead chat planning a goal on a demo project: it suggests a strategy, the person says yes, and it sets up its
queue. Nothing is stubbed: the chat is headless Claude Code, its tools come from a cdd server of the spec's own, and its
queue, story map and files are a throwaway copy of the Bookshop project."""
from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

from cdd_guidance.practices.agent_bdd.agent_bdd_common import JudgeResult
from harness.mcp.spec_support import SpecServer
from space.session.spec_support.copied_tree import copy_tree
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.prompt_queue.spec_support.headless_chat import HeadlessChat, claude_code

_REPO_ROOT = Path(__file__).resolve().parents[4]
_BOOKSHOP = _REPO_ROOT / "cdd_guidance" / "practices" / "stories" / "model" / "fixtures" / "bookshop"
TOOLSETS = (
    "cdd_guidance.practices.kanban.queue_planning:QueuePlanning",
    *(f"tools.prompt_queue.prompt_queue:{toolset}" for toolset in ("Queue", "Bot", "Item", "ItemStep")),
    *(f"cdd_guidance.practices.stories.model.story_map:{toolset}" for toolset in ("StoryMap", "Epic", "Story", "Increment")),
)
# The lead judges a goal, so it runs on a stronger model than the specs that only check the plugin's hooks.
LEAD_MODEL = "sonnet"
_PLANNING_SECONDS = 900
_JUDGE_SECONDS = 240
# Every cdd tool of the spec's server, and the file tools a lead reads the project and writes the bots' instructions with.
_ALLOWED = ("mcp__cdd", "Read", "Glob", "Grep", "Write", "Edit")
_THIN_SLICE = """---
fidelity: [discovery]
artifact: [thin-slice]
format: md
---

# Thin slicing - Bookshop

## Increments

### Increment 1: First Sale

**Stories in this increment:**

- *Search Books*
- *Submit Order*
"""
YES = (
    "Yes, go ahead with what you suggested. Set it up on the queue now, and stop there: do no card's work yet and start "
    "no agent. Where context is missing, leave getting it to its card."
)


class DemoLead:
    """A lead chat with its queue switched on, on its own copy of the Bookshop project."""

    def __init__(self, server: SpecServer) -> None:
        self._project = Path(SPEC_FOLDERS.made(prefix="planned-")) / "bookshop"
        copy_tree(_BOOKSHOP, self._project)
        (self._project / ".context" / "graph.json").unlink(missing_ok=True)
        (self._project / ".context" / "thin-slice.md").write_text(_THIN_SLICE, encoding="utf-8")
        for command in (["init", "-q", "-b", "main"], ["add", "-A"], ["-c", "user.name=spec", "-c", "user.email=spec@example.test", "commit", "-qm", "Bookshop"]):
            subprocess.run(["git", *command], cwd=self._project, check=True, capture_output=True)
        self._chat = HeadlessChat(server, allowed_tools=_ALLOWED, project=self._project, model=LEAD_MODEL, turn_seconds=_PLANNING_SECONDS)

    def open(self) -> None:
        self._chat.switch_queue_on()
        self._chat.start()

    def suggest(self, goal: str) -> Suggestion:
        """What the lead answers the goal with, and the cards it has queued by then."""
        reply = self._chat.send(goal)
        return Suggestion(reply, self._chat.prompts(), list(self._chat.calls))

    def set_up(self) -> Plan:
        """What the lead has set up after the person's yes."""
        self._chat.send(YES)
        briefs = [path.read_text(encoding="utf-8") for path in sorted(self._project.rglob("robot-brief.md"))]
        context = self._project / ".context"
        return Plan(
            self._chat.whole_queue(), (context / "story-map.md").read_text(encoding="utf-8"),
            (context / "thin-slice.md").read_text(encoding="utf-8"), "\n\n".join(briefs), list(self._chat.calls),
        )

    def close(self) -> None:
        self._chat.stop()


@dataclass(frozen=True)
class Suggestion:
    """What the lead told the person before anything was set up."""

    reply: str
    cards: list[dict]
    calls: list[str]

    def unless_it_names(self, strategy: str) -> str:
        """Empty when the reply names the strategy, its words joined by hyphens or by spaces; else the reply and the tools
        the lead called, so a red run says what it did instead."""
        if strategy.replace("-", " ") in self.reply.lower().replace("-", " ").replace(",", ""):
            return ""
        return "\n".join([f"{strategy} is not named in:", self.reply, *self.calls])


@dataclass(frozen=True)
class Plan:
    """The queue, the story map and the bots' instructions the lead set up."""

    queue: dict
    story_map: str
    thin_slice: str
    bots_instructions: str
    calls: list[str]

    @property
    def cards(self) -> list[dict]:
        return self.queue["prompts"]

    @property
    def bots(self) -> list[str]:
        """Every bot a card is given to, in queue order, each once. The lead's own cards name no bot of its making."""
        named = [card.get("robot") or "" for card in self.cards]
        return [bot for bot in dict.fromkeys(named) if bot and bot.lower() != "lead"]

    def cards_without(self, words: str) -> list[str]:
        """The title of each card that nowhere says words."""
        return [card["title"] for card in self.cards if words.lower() not in json.dumps(card).lower()]

    @property
    def text(self) -> str:
        """The queue as a judge reads it: each card with its bot and its steps, then the increments and the bots'
        instructions."""
        lines = []
        for number, card in enumerate(self.cards, start=1):
            lines.append(f"CARD {number} [{card.get('robot') or 'the lead'}] {card.get('title')}\n{card['text']}")
            lines += [f"  - {step['text']}" for step in card.get("steps") or []]
        return "\n".join([*lines, "\nINCREMENTS ON THE STORY MAP", self.thin_slice, "\nBOTS' INSTRUCTIONS", self.bots_instructions or "none"])


class PlanJudge:
    """A second agent that reads a plan against what its strategy asks for. It sees the plan and the strategy, never the
    lead's own account of them."""

    def judged(self, goal: str, strategy: str, plan: str, question: str) -> JudgeResult:
        prompt = (
            "You judge a plan an AI lead put on a work queue. Judge only what is written below.\n\n"
            f"THE PERSON'S GOAL\n{goal}\n\nTHE STRATEGY AGREED\n{strategy}\n\nTHE PLAN\n{plan}\n\nQUESTION\n{question}\n\n"
            'Answer with one JSON object alone on one line: {"verdict": "PASS" or "FAIL", "reason": "<one or two sentences naming the cards>"}'
        )
        answered = subprocess.run(
            [claude_code(), "-p", "--model", LEAD_MODEL, "--setting-sources", "project", "--strict-mcp-config", "--no-session-persistence", "--output-format", "json"],
            input=prompt, cwd=SPEC_FOLDERS.made(prefix="judge-"), capture_output=True, text=True, encoding="utf-8", timeout=_JUDGE_SECONDS, check=True,
        )
        return JudgeResult.from_stdout(json.loads(answered.stdout)["result"])
