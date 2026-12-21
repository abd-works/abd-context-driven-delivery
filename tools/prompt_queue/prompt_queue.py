"""Queue - the items one chat has queued to do next, in order, its own and its bots', kept behind the cdd server so
the chat's prompt-queue mod, the agent working in the chat, and a session starting in it all add to the same queue.
One toolset for each object of it: queue, bot, item and item-step. A call that creates an object creates it whole, a
call that changes one answers only that it worked, queue.show answers the queue in brief, queue.show_whole answers the whole queue, and
queue.show_segment answers it in segments cut by size, for the band."""

from __future__ import annotations

import base64
import hashlib
import json
from datetime import datetime, timezone
import mimetypes
import re
import uuid
from pathlib import Path
from typing import Callable, Literal, NotRequired, TypedDict, get_args

from harness.agent_tools import agent_toolset
from harness.agent_tools.agent_tools import agent_tool, tool_subject
from harness.agent_tools.tool_call import ToolCall
from harness.annotations.annotation import noCatalog
from harness.chat.chat import CHATS_FOLDER, Chat, ChatNotConnectedError
from harness.evals.traces.queue_event import DONE, INTERRUPTED, REOPENED, SENT_BACK as SENT_BACK_EVENT, QueueEvent
from harness.evals.traces.run_log import RunLog
from harness.evals.traces.transcript import QUEUE_OUTCOMES, Transcripts
from harness.installation.data_class import data_field, data_of, identity, language_adapter
from harness.installation.files import command
from harness.installation.json_file import JsonFile, JsonFileUnreadable, KeptJsonFile
from harness.mcp.mcp_annotations import mcp
from space.kanban.ticket_checkout import LEAVE_DELETE_WORKTREE, LEAVE_STEPS, Leaving
from space.session.handoffs import Handoff, Handoffs
from tools.prompt_queue.queue_page import QueuePage
from tools.prompt_queue.cdd_direction import CddDirection, DirectionRecord
from tools.prompt_queue.card_strategy import CardStrategy, StrategyInHand
from cdd_guidance.practices.kanban.strategy import Strategies, StrategyReadings
from space.session.open_sessions import OpenSessions
from space.session.session import Session

# The file in a chat's own folder that holds its queue.
QUEUE_FILE = "prompt-queue.json"
# Beside the queue in the chat's folder: one line for each turn a robot's sub-agent ended, its tokens, time and outcome.
ROBOT_RUNS_FILE = "robot-runs.jsonl"
# How many hex characters of a random id name a queued prompt: short enough to read in the queue, enough not to repeat.
_PROMPT_ID_LENGTH = 12
# The folder beside a chat's queue file that holds the images and documents queued with its prompts.
ATTACHMENTS_FOLDER = "attachments"
# The folder that keeps a JSON copy of every prompt flush, remove or clear took off, and of the whole queue file each clear
# found, so the work stays on record: in the session's folder the queue's chat works in, else beside the chat's queue file.
ARCHIVE_FOLDER = "queue-archive"
# How a copy of the whole queue file that clear keeps in the queue archive is named, before the time it was copied: it
# holds the queue as it stood, not prompts taken off, so the lookup of when a prompt was taken off reads past it.
WHOLE_FILE_COPY = "prompt-queue-"
# The whole queue as it stood when its last item was done, kept in the work folder of the session the chat works in.
LATEST_QUEUE_FILE = "latest-prompt-queue.json"
# What ends the name of the queue a handoff keeps beside it, such as handoff-20261208T101500.prompt-queue.json.
HANDOFF_QUEUE_SUFFIX = ".prompt-queue.json"
# What marks a step that came from a message the person sent: a correction or comment filed under the goal it belongs to.
INTERRUPTION_MARK = "[interruption]"
# The state the Claude app puts before a message the person sends while a board viewer is open: the viewer's live state
# as JSON with a note about it, written by the viewer's page, never by the person, so the queue keeps none of it.
_VIEWER_STATE = re.compile(r"\s*<artifact-view-context\b[^>]*>.*?(?:</artifact-view-context>\s*|$)", re.DOTALL)
# What marks a prompt that waits for the person's answer to a decision: the queue's pointer passes over it.
DECISION_MARK = "[decision required]"
# What marks a human step: the person's own, to look at or decide; the agent stops at it and never marks it done.
HUMAN_STEP_MARK = "[human review]"
# What marks a reviewer's summary of a robot's card: a human step too, the person's to read and tick, but it asks
# nothing, so it is never listed among the decisions waiting.
REVIEW_SUMMARY_MARK = "[review summary]"
# Every mark that makes a step the person's.
HUMAN_STEP_MARKS = (HUMAN_STEP_MARK, REVIEW_SUMMARY_MARK)
# What marks a [human review] step the person answered with anything but an approval, closed and naming the card opened
# for the further work, and what that card's text opens with: the further work is a card of its own, which the person
# reads and answers at a glance, not a step hidden in a card they already reviewed.
SENT_BACK_MARK = "[sent back]"
# What marks the step that records the person's answer to a card that asked a decision itself.
ANSWERED_MARK = "[answered]"
# How each answer the band saved comes out: a review step approved and ticked, one of the choices its question lists
# made, the step ticked too, a card sent back for further work, or a card's own decision answered.
APPROVED = "approved"
CHOICE_MADE = "choice made"
SENT_BACK = "sent back"
ANSWERED = "answered"
# What the band shows on a collapsed robot's line, in place of its count, when one of its cards waits on the person: a
# question to answer outranks a summary to tick, since the robot cannot go on until it is answered.
ASKS_DECISION = "decision required"
ASKS_REVIEW = "please review"
# Each ask, the one that outranks the others first.
ASKS_IN_RANK = (ASKS_DECISION, ASKS_REVIEW)
# How many done prompts the queue's answer brings, the latest in the queue's order, each in brief: a long history of
# done prompts, each with its steps and files, made the answer too long for the chat's tool result limit.
DONE_PROMPTS_ANSWERED = 10
# How many characters of the whole queue one segment brings. Claude Code passes on a tool's answer of 97,000 characters and
# cuts off one of 105,000; a segment's text is JSON inside JSON, which can double it, so 40,000 always fits.
SEGMENT_CHARACTERS = 40_000
# How many hex characters of its hash name the version of the queue a segment was cut from.
_SEGMENT_VERSION_LENGTH = 12
# How much of a card's text queue.show's brief line keeps: enough to tell the cards apart.
BRIEF_TEXT_COLUMNS = 100
# How queue.show's brief answer marks a step by its state.
STEP_MARKS = {"done": "✓", "in_progress": "→", "pending": "·"}
# How many robots run at once at most in sub-agent mode, so they do not contend for CPU, memory, files, the browser pane
# or the cdd server; the rest wait for a later hand-out.
MOST_ROBOTS_AT_ONCE = 6
# The bot a card is given to when the lead keeps it for itself: a small card a robot would cost more to start than to do.
LEAD_ROBOT = "lead"
# Who a queue event names when the person made the change: their message filed on a card, or their answer.
PERSON = "person"
# The tiers of the test suite a full run takes whole, in the order the lead runs them (scripts/test.ps1 -Suite).
FULL_RUN_TIERS = ("unit", "heavy", "e2e")
# The key under which the queue's file keeps whether the person switched the queue on for the chat.
_IS_ON = "is_on"
_IS_SUB_AGENT_MODE = "is_sub_agent_mode"
# The key under which the queue's file keeps each robot's theme, by the robot's name as the queue spells it.
_THEMES = "themes"
# The key under which the queue's file keeps each robot's kind, beside its theme, by the robot's name as the queue spells it.
_KINDS = "kinds"
# The keys under which the queue's file keeps whether each robot works in a session of its own, what a robot does with
# its session's work as it closes it, and each robot's session, by the robot's name as the queue spells it.
_IS_SESSION_PER_ROBOT = "is_session_per_robot"
_ROBOT_CLOSE_CHOICES = "robot_close_choices"
_ROBOT_SESSIONS = "robot_sessions"
# The key under which the queue's file keeps the robots the person paused, by their names as the queue spells them.
_PAUSED_ROBOTS = "paused_robots"
# What closing a robot's session does until the person chooses: only its worktree goes, so its branch keeps the work.
ROBOT_CLOSE_DEFAULT = (LEAVE_DELETE_WORKTREE,)
# The kinds a robot is started as: strategic on the strongest model, tactical on a cheaper one, as the hand-out chooses
# its agent; the band draws each kind with its own robots.
ROBOT_KINDS = ("strategic", "tactical")
# The key under which the queue's file lists each source, such as a handoff, whose prompts were queued once.
_QUEUED_SOURCES = "handoffs"
# The key under which the queue's file keeps the latest handoff that took its cards, and the ids of those cards.
_HANDED_OFF = "handed_off"
# Keys a queue's file kept once and nothing reads now, left out of it on its next save: last_card_cut, the time the chat
# last cut a card, until the strategies a chat holds were kept in its own readings (commit bc22c613d).
_RETIRED_KEYS = frozenset({"last_card_cut"})
# How a robot's run on a card that went with a handoff ended: the chat that takes the handoff up works the card now.
HANDED_OFF_OUTCOME = "handed off"
# What a chat that opened a session is told once its latest handoff's next steps are on its queue.
_HANDOFF_QUEUED_NOTE = (
    "**Handoff queued.** The {count} steps of {handoff}'s Approach for Next Agent are on this chat's prompt queue, in "
    "order: work through them first to last, calling item.done with each item's id as you finish it; "
    "queue.show lists them.\n\n"
)

# What a chat that opened a session is told once the queue its latest handoff kept is its queue again.
_HANDOFF_QUEUE_LOADED_NOTE = (
    "**Handoff queue loaded.** The prompt queue kept with {handoff} is this chat's queue again, exactly as it was left: "
    "{count} cards not done, each bot with its name, theme, cards, steps and states; the queue it replaced is kept in "
    "the chat's queue archive. Check it with queue.show, then start each robot as a sub-agent on its first card not "
    "done, at the step it stands at, and work the cards given to no robot here; never send to an agent id of the chat "
    "that wrote the handoff, since its agents ended with it.\n\n"
)

# The opening of a handoff's Prompt Queue section: the copy of the queue file it keeps, and how the next chat takes the
# queue back up exactly where it was left, before each robot's part.
_HANDOFF_SECTION = (
    "## Prompt Queue\n\n"
    "This chat worked through its prompt queue with {robots} robots. The queue file as it was left is copied to "
    "`{copy}`; the cards below show what it holds.\n\n"
    "To pick the queue up exactly where it was left:\n"
    "1. Opening this session loads the queue the handoff kept beside it into your chat's queue by itself, and says "
    "\"Handoff queue loaded\"; only when it did not, build the whole queue again in one call: queue.load_from_file with "
    "path set to `{copy}`. It brings back every "
    "card, its robot, its steps in their states and each robot's theme.\n"
    "2. Switch your chat's queue on with queue.switch_on, then check it with queue.show.\n"
    "3. Start each robot as a sub-agent on its own cards, from its first card not done and the step it stands at: a "
    "background Agent call whose description opens with the robot's name, with its prompt opening \"Card [<card id>]: \" "
    "to name that card, since the chat bar ties a sub-agent to its robot by that prefix and shows a robot started any "
    "other way nowhere. Never send to an agent id of this chat: its agents ended with it. The main chat works the cards "
    "given to no robot. Mark each step done with item-step.done and each card with item.done as it finishes.\n\n"
)
# What a chat is told as the cards another chat's queue sends it arrive: file each on its own queue, under its robot.
_SENT_CARDS_NOTE = (
    "**Cards sent from the prompt queue of chat {chat}.** File each card below on this chat's prompt queue, in order, "
    "and do none of their work now. Create each robot the cards name with all its cards in one bot.new call, with the "
    "robot's theme and each card's text and steps; queue each card that names no robot with queue.new_item, text and "
    "steps in one call; when this chat works with no robots, a card that names one stays on the main chat's queue, "
    "queued with queue.new_item. Each call answers the ids of the items it made: mark a card done with item.done when "
    "it says done: yes, each step shown done with item-step.done, and a card waiting with item.wait_on_chat when it "
    "says waits on chat. A line starting > goes on from the line above it: it belongs to that card's text, or that "
    "step's, never to a card of its own. Then call queue.show and check each card stands once, where you meant.\n\n"
    "{cards}"
)
# How far a card's own fields (its robot, whether it is done, its steps, its files) stand in from its number in a
# message that sends it to another chat.
_CARD_FIELD = "   "
# What marks a line of a card's or a step's text that goes on from the line above it, in a message that sends cards.
_CARRIED_ON = "> "


def _carried_on(text: str, indent: str) -> str:
    """text as one item of a message that sends cards: its first line as written, and each later line indented by
    indent and marked as going on from the line above, so a pasted list or a line such as "done: yes" in it never reads
    as a card or a field of its own."""
    first, *rest = text.split("\n")
    return "\n".join([first, *(f"{indent}{_CARRIED_ON}{line}" for line in rest)])


# Where a step stands: not started, the one being worked, or finished.
StepState = Literal["pending", "in_progress", "done"]
STEP_STATES: tuple[str, ...] = get_args(StepState)
# What a chat id may not hold, since each would make it a path to another folder: a folder separator, a drive's colon,
# and the two dots that name the folder above.
_PATH_MARKS = ("/", "\\", ":", "..")


def persons_words(text: str) -> str:
    """text as the person wrote it: any board viewer's state the Claude app put in the message taken out, so a step or
    card says what the person asked for instead of where their viewer stood, and outer spaces trimmed."""
    return _VIEWER_STATE.sub(" ", text).strip()


# A markdown line's own marks, so a heading or a list item reads as its words.
_LINE_MARKS = re.compile(r"^\s*(?:#+|[-*>]|\d+[.)])\s+")
# A message that is only an answer or an acknowledgement, such as yes, no, ok or thanks.
_ANSWER = re.compile(
    r"^(?:y|n|yes|yeah|yep|no|nope|ok|okay|k|sure|thanks|thank you|thx|agreed|agree|done|good|great|fine|right|correct"
    r"|got it|go|go ahead|do it)[\s.!]*$", re.IGNORECASE)
# A message that is only marks, such as ??? or !.
_ONLY_MARKS = re.compile(r"^[\s?!.,]*$")
# The words a question opens with.
_QUESTION_OPENING = re.compile(
    r"^(?:why|what|where|when|who|which|how|is|are|was|were|do|does|did|can|could|should|would|will|has|have|isn't"
    r"|aren't|doesn't|don't|didn't)\b", re.IGNORECASE)
# The words that ask for work, so a message holding them is work even when it also asks something.
_ASKS_FOR_WORK = re.compile(
    r"\b(?:please|pls|fix|add|make|change|remove|delete|move|rename|build|write|run|deploy|pin|repin|commit|push|merge"
    r"|update|create|implement|refactor|restart|install|open|close|start|stop|put|send|show|hide)\b", re.IGNORECASE)
# Where a paste starts: a paste is the person's material for work, so a message holding one is never only talk.
_PASTE_OPENING = re.compile(r"<pasted_content\b", re.IGNORECASE)
# The most words a message that is only talk holds; a longer one is likely to ask for something.
_TALK_WORDS = 15


class SentMessage:
    """A message the person sent straight to the chat, read for whether it asks for work."""

    def __init__(self, text: str) -> None:
        self._text = text

    @property
    def is_only_talk(self) -> bool:
        """Whether the message is only talk, not work to do: an answer or an acknowledgement (yes, ok, thanks), only
        marks (???), or a short question that asks for no work (why is there no flush button?). The chat answers talk,
        so the agent is not asked to place it on the queue. A board viewer's state is not the person's words, and a
        message that is nothing else is talk; a message holding a paste never is."""
        if _PASTE_OPENING.search(self._text):
            return False
        words = self._words
        if _ONLY_MARKS.match(words) or _ANSWER.match(words):
            return True
        return self._is_question(words) and len(words.split(" ")) <= _TALK_WORDS and not _ASKS_FOR_WORK.search(words)

    @property
    def _words(self) -> str:
        """The person's words as one line, each markdown line's own marks taken off."""
        lines = (_LINE_MARKS.sub("", line).strip() for line in persons_words(self._text).splitlines())
        return re.sub(r"\s+", " ", " ".join(line for line in lines if line))

    def _is_question(self, words: str) -> bool:
        return words.rstrip().endswith("?") or bool(_QUESTION_OPENING.match(words))


# What opens an approval: the person's yes to what a review step asks.
_APPROVAL_OPENING = re.compile(
    r"^(?:y|yes|yeah|yep|ok|okay|k|sure|approved?|accepted?|lgtm|looks good(?: to me)?|looks right|all good|good"
    r"|great|fine|perfect|correct|right|agreed?|done|ship it|go|go ahead|do it|👍|✓)(?=[\s.,;:!]|$)", re.IGNORECASE)
# The number of the question a line of an answer is for, such as the 1 of "1 yes" or "1) yes".
_QUESTION_NUMBER = re.compile(r"^\s*\d{1,2}\s*[.):-]?\s*(?=\D)")
# The words that hold back or change what the person asked for, so an answer holding one sends the card back.
_QUALIFIER = re.compile(
    r"\b(?:but|except|however|though|although|not|no|don't|doesn't|isn't|missing|wrong|fix|change|instead|still"
    r"|move|remove|add|should|needs?)\b", re.IGNORECASE)

# An answer that only names a choice, by its number or its letter, such as 1, a), or option 2.
_ONLY_A_CHOICE = re.compile(r"^(?:option|choice)?\s*\(?(\d{1,2}|[a-z])[.)]*$", re.IGNORECASE)
# What opens the choices a question lists, and what ends them.
_CHOICES_HEADING = re.compile(r"\b(?:choices|options)\s*:", re.IGNORECASE)
_AFTER_CHOICES = re.compile(r"\bReferences\s*:")
# One choice on a line of its own, and what opens each choice listed one after another in a sentence.
_CHOICE_LINE = re.compile(r"^\s*(?:[-*]\s+)?\(?(\d{1,2}|[a-z])[.)]\s+(\S.*)$", re.IGNORECASE | re.MULTILINE)
_CHOICE_OPENING = re.compile(r"(?:^|(?<=\s))\(?(\d{1,2}|[a-z])[.)]\s+", re.IGNORECASE)


def _title_of(title: str) -> str:
    """A title as it was written, on one line: a card's, a step's or a decision's own short statement in plain words,
    which whoever creates it writes."""
    return " ".join(persons_words(title).split())


# How long a title cut from the person's own words may be, so it reads at a glance on the band.
_CUT_TITLE_CHARACTERS = 60
# The mark the queue puts before a card's or a step's words, such as [interruption], left out of a title cut from them.
_LEADING_MARK = re.compile(r"^\s*\[[^\]]+\]\s*")


def _title_cut_from(text: str) -> str:
    """A title cut from the person's own words, for a card no agent is there to title, such as a handoff's step, as the
    queue band's titleCutFrom cuts the words typed there: the words on one line, without the mark before them, cut at the last whole word that fits in
    _CUT_TITLE_CHARACTERS and ending with an ellipsis when cut, so no card is ever left untitled."""
    words = " ".join(_LEADING_MARK.sub("", persons_words(text)).split())
    if len(words) <= _CUT_TITLE_CHARACTERS:
        return words
    cut = words[:_CUT_TITLE_CHARACTERS + 1].rsplit(" ", 1)[0] if " " in words[:_CUT_TITLE_CHARACTERS + 1] else words[:_CUT_TITLE_CHARACTERS]
    return f"{cut.rstrip(' ,;:.')}…"


class PersonsAnswer:
    """The person's answer to a decision waiting on them, as they saved it in the queue band, read for whether it
    approves what was asked."""

    def __init__(self, text: str) -> None:
        self._words = persons_words(text)

    @property
    def words(self) -> str:
        return self._words

    @property
    def is_approval(self) -> bool:
        """Whether the answer approves: it opens with a yes, such as yes, ok or looks good, and nothing after the yes
        holds it back or asks for a change, as but, not or move do; or every line of it does, each with or without the
        number of the question it answers, as "1 yes" over "2 yes". Anything else asks for further work."""
        lines = [_QUESTION_NUMBER.sub("", line).strip() for line in self._words.splitlines() if line.strip()]
        return self._approves(self._words) or (bool(lines) and all(self._approves(line) for line in lines))

    @staticmethod
    def _approves(words: str) -> bool:
        opening = _APPROVAL_OPENING.match(words)
        return opening is not None and not _QUALIFIER.search(words[opening.end():])

    def choice_among(self, question: str) -> str:
        """The words of the choice the answer makes when it only names one question lists, such as 1, a or option 2;
        empty when it says anything else, or question lists no such choice."""
        named = _ONLY_A_CHOICE.match(self._words)
        return ListedChoices(question).words_of(named.group(1)) if named else ""

    def recorded(self, on: str, choice: str = "") -> str:
        """What a step keeps of the answer: the date it was given on, the person's words, and the words of the choice
        they made, when they named one."""
        return f' — answered {on}: "{self._words}"' + (f", choosing: {choice}" if choice else "")


class ListedChoices:
    """The choices a decision's question lists for the person to pick from by number or letter, each with its words: one
    to a line, or one after another in a sentence, after the question's Choices: or Options:. A question with neither
    heading lists choices only by letter, one to a line, since its numbers count something else, such as the problems
    found."""

    def __init__(self, question: str) -> None:
        headings = list(_CHOICES_HEADING.finditer(question))
        self._has_heading = bool(headings)
        self._listed = _AFTER_CHOICES.split(question[headings[-1].end():] if headings else question, maxsplit=1)[0]

    def words_of(self, label: str) -> str:
        """The words of the choice label names, whatever its case; those of each, one after another, when several
        questions each list a choice of that letter; empty when none is listed."""
        return "; ".join(words for listed, words in self._choices if listed.casefold() == label.casefold())

    @property
    def _choices(self) -> list[tuple[str, str]]:
        """Each choice listed, its label and its words, in order."""
        on_lines = [(label, words.strip()) for label, words in _CHOICE_LINE.findall(self._listed)]
        if not self._has_heading:
            return [(label, words) for label, words in on_lines if not label.isdigit()]
        # A first line holding several choices is a sentence of them, each opened by its label in turn.
        return self._in_a_sentence if len(self._in_a_sentence) > len(on_lines) else on_lines

    @property
    def _in_a_sentence(self) -> list[tuple[str, str]]:
        """The choices written one after another: each runs to the next label in turn, so a number in a choice's own
        words, such as a step it names, opens none."""
        openings: list[re.Match] = []
        for opening in _CHOICE_OPENING.finditer(self._listed):
            if opening.group(1).casefold() in (self._label_after(openings[-1].group(1)) if openings else ("1", "a")):
                openings.append(opening)
        ends = [*(opening.start() for opening in openings[1:]), len(self._listed)]
        return [(opening.group(1), " ".join(self._listed[opening.end():end].split())) for opening, end in zip(openings, ends)]

    @staticmethod
    def _label_after(label: str) -> tuple[str]:
        """The label of the choice after the one of label: 2 after 1, b after a."""
        return (str(int(label) + 1) if label.isdigit() else chr(ord(label.casefold()) + 1),)


# The answer the person's Accept all records on each review it approves.
ACCEPTED = PersonsAnswer("Accepted")


class PromptStep(TypedDict):
    """One step of an item, as the queue's file and set_steps hold it: its text, where it stands, and, for a step given
    one, such as an interruption filed with a title or a [human review] step with its question in one line, its title,
    which the band shows for it and for the decision it asks; and its direction, the CDD practices, fidelities, formats
    and actions its work uses (*CddDirection*), for a step given one. A step has no
    behaviour of its own: its item's *ItemSteps* change it, and *ItemStep* is the tool that names one."""

    text: str
    state: StepState
    title: NotRequired[str]
    direction: NotRequired[DirectionRecord]


class NewStep(TypedDict):
    """A step a call that creates an item plans for it, not started: its words and, for a step of practice work, its
    direction."""

    text: str
    direction: NotRequired[DirectionRecord]


class ShownStep(PromptStep, total=False):
    """A step as the band reads it: its text and state, and, for a step given a direction, the direction with the
    marks the band draws for it and its words (*CddDirection.shown*) in place of the direction the file keeps."""


def _step_of(text: str, state: StepState, title: str, direction: DirectionRecord | None = None) -> PromptStep:
    """A step of text in state, with title and direction only when it is given them, so a step given neither keeps
    only its text and state in the queue's file."""
    step: PromptStep = {"text": text, "state": state}
    if _title_of(title):
        step["title"] = _title_of(title)
    if direction:
        step["direction"] = direction
    return step


def _shown(step: PromptStep) -> ShownStep:
    direction = CddDirection(step.get("direction", {}))
    return ShownStep(**step) if direction.is_empty else ShownStep(**{**step, "direction": direction.shown})


def _pending(step: str | NewStep) -> PromptStep:
    """A step planned as an item is created, not started: words alone, or words with their direction."""
    return {"text": step, "state": "pending"} if isinstance(step, str) else _step_of(step["text"], "pending", "", step.get("direction"))


class FollowedDecision(TypedDict):
    """A decision the person already answered, which a later decision follows: its question and their words."""

    question: str
    answer: str


class DecisionContext(TypedDict):
    """What the person needs beside a decision's question to review it: the goal of the card it is on, its title or else
    its text, the decision it follows when the card was opened by the person's answer to another, and the work already
    done on the card before it, each step's text. A question alone, such as "Is a 2 s wait right?", cannot be reviewed."""

    card: str
    follows: FollowedDecision | None
    done: list[str]


class WaitingDecision(TypedDict):
    """A decision waiting on the person: the item it is on, the number from 1 of its human step, or 0 for an item asking
    a decision itself, its question, the text after its mark, its title, the question in one line as its step's title,
    or the item's own title for an item asking it, empty when none was given, which the band shows until the person
    opens it, whether the person opened it, and its context, which the band shows with the question."""

    item: str
    step: int
    question: str
    title: str
    is_open: bool
    context: DecisionContext


class DecisionLeft(TypedDict):
    """A decision Accept all did not approve: its item and step, 0 for the item's own, its question in one line, why it was
    left, and whether its card is marked done, where no list of decisions shows it to the person."""

    item: str
    step: int
    question: str
    why: str
    is_card_done: bool


class DecisionReference(TypedDict):
    """The decision a card refers to, for a card the person's answer opened for the further work it needs: the card the
    decision was on, the number from 1 of its human step, or 0 for a card that asked the decision itself, and its
    question and the person's answer, which a card opened before they were kept does not hold."""

    item: str
    step: int
    question: NotRequired[str]
    answer: NotRequired[str]


class NewItem(TypedDict):
    """An item a call creates whole: its text, its title, a short statement of its goal the band shows for it, the steps
    planned for it, in order, each not started, and what it is about, one of CARD_SUBJECTS, when it is the one open card
    for that."""

    text: str
    title: str
    about: NotRequired[str]
    steps: NotRequired[list[str | NewStep]]


class QueueSegment(TypedDict):
    """One segment of the whole queue, cut by size: which it is, from 1, of how many, the version of the queue it was cut
    from, and its part of the queue's JSON text."""

    number: int
    count: int
    version: str
    text: str


class RobotSession(TypedDict):
    """The session a robot works in, as the queue keeps it: the ticket's session by name, its session.json from the
    project, the branch it works on and its own worktree, the folder the robot's sub-agent starts in, empty for a session
    with none. Read from the session once, when it becomes the robot's."""

    session: str
    session_file: str
    branch: str
    worktree: str


class ClosingSession(TypedDict):
    """A robot whose session is done, for the band to close as the chat bar's close dialog does (ticket.close), asking
    nothing: the robot, its session, and what closing does with the work, the queue's close choices for robots."""

    robot: str
    session: str
    leaving: list[str]


class RobotCloseChoices(TypedDict):
    """What the close choices offer when session per robot is switched on, shaped as ticket.close_choices answers them,
    so the chat bar's close choices draw them: every step of leaving, and those chosen."""

    choices: list[str]
    chosen: list[str]


def _ok(**created: object) -> dict:
    """What a call that changes or creates something answers: only that it worked, with the id of each thing it created.
    The whole queue is queue.show_whole's answer alone, and queue.show answers it in brief, so a chat's context is not filled with it after every change."""
    return {"ok": True, **created}


class StepNotPlanned(LookupError):
    """A call named a step of an item that the item's steps do not reach."""

    def __init__(self, prompt: str, step: int, planned: int) -> None:
        super().__init__(f"item {prompt!r} has {planned} steps, so it has no step {step}")
        self.prompt = prompt
        self.step = step
        self.planned = planned


class StepStateUnknown(ValueError):
    """A call gave a step a state that is none of the states a step has."""

    def __init__(self, state: str) -> None:
        super().__init__(f"{state!r} is not a step's state, which is one of {', '.join(STEP_STATES)}")
        self.state = state


class HumanStepIsThePersons(PermissionError):
    """The agent tried to mark a human step done, one whose text starts with [human review] or [review summary]: only
    the person ticks it, from the queue band, once they have looked or decided."""

    def __init__(self, prompt: str, step: str) -> None:
        super().__init__(f"step {step!r} of item {prompt!r} is a human step: stop, tell the person what to look at or "
            "decide, and wait for their answer; the person ticks it done in the queue band")
        self.prompt = prompt
        self.step = step


class DecisionNotWaiting(LookupError):
    """The person answered a decision that no longer waits on them: a step that is no [human review] step not ticked,
    or, for step 0, a card that asks no decision itself."""

    def __init__(self, prompt: str, step: int) -> None:
        where = f"step {step} of item {prompt!r}" if step else f"item {prompt!r}"
        super().__init__(f"no decision waits on the person at {where}: answer a decision the queue lists as waiting")
        self.prompt = prompt
        self.step = step


class AnswerEmpty(ValueError):
    """The person saved an answer to a decision that holds no words: there is nothing to record or send."""

    def __init__(self, prompt: str, step: int) -> None:
        super().__init__(f"the answer to the decision on step {step} of item {prompt!r} has no words: give the person's words")
        self.prompt = prompt
        self.step = step


class ItemTextEmpty(ValueError):
    """A call asked for a new item whose text is only spaces, or only a board viewer's state: there is no work to queue."""

    def __init__(self, chat: str) -> None:
        super().__init__(f"the new item for the queue of chat {chat} has no text: give it the words of its work")
        self.chat = chat


class ItemTitleMissing(ValueError):
    """A call asked for a new card, or filed an interruption, with no title: the band shows each by its title, so one
    with none reads as untitled. The words it was given are named, so the caller sees which one to title."""

    def __init__(self, text: str) -> None:
        super().__init__(f'"{text}" has no title: give it one, a short statement of its goal in plain words')
        self.text = text


class CardSubjectUnknown(ValueError):
    """A call said a card is about something no card is found by, so whoever looks for it would never find it."""

    def __init__(self, about: str) -> None:
        super().__init__(f'no card is found by "{about}": a card is about {" or ".join(CARD_SUBJECTS)}, or, for any other work, about nothing')
        self.about = about


class FullRunTiersUnknown(ValueError):
    """The person asked the lead for a full run naming no tier the suite has: there is nothing to run."""

    def __init__(self, tiers: list[str]) -> None:
        super().__init__(f"a full run names the tiers {', '.join(FULL_RUN_TIERS)}; it was asked for {tiers}, none of them")
        self.tiers = tiers


class SavedQueueNotFound(FileNotFoundError):
    """A call asked to load a queue from a file that is not there."""

    def __init__(self, path: Path) -> None:
        super().__init__(f"no saved queue file is at {path}: name a file queue.save_to_file, queue.clear or a handoff wrote, or a queue archive copy")
        self.path = path


class SavedOverHandoffQueue(FileExistsError):
    """A call asked to save a queue over the queue a handoff kept beside it, which holds the cards the handoff took:
    after the handoff this chat's own queue holds none of them, so the save would leave the next chat no card."""

    def __init__(self, path: Path, handoff: str) -> None:
        super().__init__(f"{path} is the queue the handoff {handoff} kept, with the cards it handed off; session.write_handoff alone writes it, "
            "so nothing was saved over it. To keep a copy of this chat's queue, save it to another file")
        self.path = path
        self.handoff = handoff


class PastedFile:
    """An image or document pasted in a queued draft: its file name, its media type, and its bytes in base64."""

    def __init__(self, filename: str, media_type: str, data: str) -> None:
        self._filename = filename
        self._media_type = media_type
        self._data = data

    def saved_as(self, folder: Path, name: str) -> Path:
        """The file in folder these bytes are saved as, called name with the extension of the pasted file's name,
        else of its media type."""
        extension = Path(self._filename).suffix or mimetypes.guess_extension(self._media_type) or ""
        saved = folder / f"{name}{extension}"
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_bytes(base64.b64decode(self._data))
        return saved


class ItemSteps:
    """*ItemSteps* are the steps planned for one item, in order, and their pointer: the first step not done, which the
    agent works next. Each change moves a step or its state; steps are numbered from 1, as a person counts them, and a
    step number of 0 names the step the pointer stands on."""

    def __init__(self, prompt: str, steps: list[PromptStep]) -> None:
        self._prompt = prompt
        self._steps = [dict(step) for step in steps]

    @property
    def listed(self) -> list[PromptStep]:
        """The steps, in order, each its text and its state, and its title when it was given one."""
        return [_step_of(step["text"], step["state"], step.get("title", ""), step.get("direction")) for step in self._steps]

    @property
    def shown(self) -> list[ShownStep]:
        """The steps as the band reads them: each its text and its state, and, for a step given a direction, the
        direction with its marks and words (*CddDirection.shown*)."""
        return [_shown(step) for step in self.listed]

    @property
    def direction(self) -> CddDirection:
        """Every step's direction joined, in step order: the practices, fidelities, formats and actions the item uses."""
        joined = CddDirection({})
        for step in self._steps:
            joined = joined.joined_with(CddDirection(step.get("direction", {})))
        return joined

    @property
    def pointer(self) -> int:
        """The place, from 0, of the first step not done; past the last step when every step is done."""
        return next((place for place, step in enumerate(self._steps) if step["state"] != "done"), len(self._steps))

    @property
    def human_steps(self) -> list[int]:
        """The number, from 1, of each human step: one whose text starts with [human review] or [review summary], the
        person's to tick."""
        return [number for number, step in enumerate(self._steps, start=1) if step["text"].startswith(HUMAN_STEP_MARKS)]

    @property
    def decision_steps_not_done(self) -> list[tuple[int, str]]:
        """Each human step the person has not ticked and the work has reached: a [human review] question once every
        step of work before it is done, and a reviewer's [review summary] at once, as a reviewer adds it only after the
        work: its number, from 1, and its words after the mark. A question behind work not done asks nothing yet, so the
        person is never asked to review work that does not exist; a summary is listed with the questions, so everything
        a robot waits on the person for shows among the decisions waiting and is ticked or answered the same way."""
        return [(number, _after_mark(step["text"])) for number, step in enumerate(self._steps, start=1)
                if step["state"] != "done" and (step["text"].startswith(REVIEW_SUMMARY_MARK) or self._is_question_reached(number))]

    @property
    def review_summaries_not_done(self) -> list[tuple[int, str]]:
        """Each reviewer's [review summary] the person has not ticked: its number, from 1, and its words after the mark.
        These are the only decisions a done item still waits on, as a reviewer adds its summary after the work is done."""
        return [(number, _after_mark(step["text"])) for number, step in enumerate(self._steps, start=1)
                if step["state"] != "done" and step["text"].startswith(REVIEW_SUMMARY_MARK)]

    def _is_question_reached(self, number: int) -> bool:
        """Whether step number is a [human review] question every step of work before it is done for; the person's own
        steps before it, done or not, hold nothing back."""
        return self._steps[number - 1]["text"].startswith(HUMAN_STEP_MARK) and not self.not_done_before(number)

    @property
    def is_question_reached(self) -> bool:
        """Whether a [human review] question not ticked is reached by the work, so the work waits on the person's answer;
        a question further on, behind work not done, asks nothing yet."""
        return any(step["state"] != "done" and self._is_question_reached(number) for number, step in enumerate(self._steps, start=1))

    @property
    def is_at_human_step(self) -> bool:
        """Whether the pointer stands on a human step, so the work waits on the person."""
        return self.pointer + 1 in self.human_steps

    @property
    def awaits_review_tick(self) -> bool:
        """Whether a [review summary] step is not ticked: the work waits on the person's tick, but asks nothing. A
        reviewer adds the summary only once the robot has called its card done, so a step the robot left unticked before
        it does not make the card work to do again."""
        return any(step["text"].startswith(REVIEW_SUMMARY_MARK) and step["state"] != "done" for step in self._steps)

    @property
    def waits_on_person(self) -> bool:
        """Whether the work waits on the person, read from the steps themselves: the pointer stands on a human step, or
        a [review summary] step is not ticked."""
        return self.is_at_human_step or self.awaits_review_tick

    @property
    def is_under_way(self) -> bool:
        """Whether its agent has started on them: a step is under way or done. Steps a card opened again with start
        over, none of them under way."""
        return any(step["state"] != "pending" for step in self._steps)

    @property
    def are_all_done(self) -> bool:
        """Whether there are steps and every one of them is done."""
        return bool(self._steps) and all(step["state"] == "done" for step in self._steps)

    def done(self, number: int = 0) -> None:
        """Step number is done, and the first step not done, when not started and not a human step, is the one worked;
        with no number, the step the pointer stands on, and with every step done, nothing changes. A human step not
        done yet is the person's, and is refused, and is never started for them."""
        place = number - 1 if number else self.pointer
        if not number and place == len(self._steps):
            return
        self._refuse_human_step(place + 1)
        self._steps[place]["state"] = "done"
        if self.pointer < len(self._steps) and self._steps[self.pointer]["state"] == "pending" and not self.is_at_human_step:
            self._steps[self.pointer]["state"] = "in_progress"

    def edit(self, number: int, text: str) -> None:
        """Change the text of step number to the person's words of text; text with no words changes nothing."""
        words = persons_words(text)
        if words:
            self._step(number)["text"] = words

    def title_of(self, number: int) -> str:
        """The title step number was given; empty for a step given none."""
        return self._step(number).get("title", "")

    def set_title(self, number: int, title: str) -> None:
        """Give step number title, its own short statement in plain words; a title of no words takes its title off."""
        step = self._step(number)
        step.pop("title", None)
        if _title_of(title):
            step["title"] = _title_of(title)

    def move(self, step: int, place: int) -> None:
        """Move step number step to place place among the steps, both counted from 1; a place past either end moves
        nothing."""
        moving = self._step(step)
        if not 1 <= place <= len(self._steps):
            return
        self._steps.remove(moving)
        self._steps.insert(place - 1, moving)

    def remove(self, step: int) -> None:
        """Take step number step off."""
        self._steps.remove(self._step(step))

    def back(self, number: int = 0) -> None:
        """Step number is worked again, and every step after it is not started; with no number, the done step above the
        pointer. With no step done above the pointer, nothing changes."""
        above = number - 1 if number else self.pointer - 1
        if above < 0:
            return
        self._step(above + 1)
        for place, step in enumerate(self._steps):
            if place >= above:
                step["state"] = "in_progress" if place == above else "pending"

    def review_done(self, number: int = 0) -> None:
        """The person's tick: step number, a human step they looked at or decided, is done, and the step after it is the
        one worked; with no number, the step the pointer stands on."""
        self._go_on(number - 1 if number else self.pointer)

    def asks(self, number: int) -> bool:
        """Whether step number is a human step the person has not ticked, so it waits on their tick or answer."""
        return any(asking == number for asking, _ in self.decision_steps_not_done)

    def keep_answer(self, number: int, answer: PersonsAnswer, on: str, choice: str = "") -> None:
        """Step number keeps the person's answer to it, given on the date on, after its own text, with the words of the
        choice they made when they named one."""
        self._step(number)["text"] += answer.recorded(on, choice)

    def send_back(self, number: int, answer: PersonsAnswer, on: str, card: str) -> None:
        """The person answered human step number with further work on the date on: it becomes a [sent back] step keeping
        their words and naming card, the card opened for that work; the person's tick then closes it."""
        step = self._step(number)
        step["text"] = f"{SENT_BACK_MARK} {_after_mark(step['text'])}{answer.recorded(on)} → card [{card}]"

    def record_answer(self, question: str, answer: PersonsAnswer, on: str) -> None:
        """The person answered the card's own question on the date on: a done step keeping the question and their words
        goes in before the first step not done, so the steps read in the order the work happened."""
        self._steps.insert(self.pointer, {"text": f"{ANSWERED_MARK} {question}{answer.recorded(on)}", "state": "done"})

    def _go_on(self, pointed: int) -> None:
        if pointed >= len(self._steps):
            return
        self._step(pointed + 1)["state"] = "done"
        if pointed + 1 < len(self._steps):
            self._steps[pointed + 1]["state"] = "in_progress"

    def restarted(self) -> None:
        """Every step not started, as when its item opens again."""
        for step in self._steps:
            step["state"] = "pending"

    def plan(self, steps: list[PromptStep]) -> None:
        """Replace the steps with steps, in order, each only the person's words: a board viewer's state the Claude app
        put in a step's text is taken out, a step left with no words is left out, and a state that is none of a step's
        states is refused."""
        unknown = next((step["state"] for step in steps if step["state"] not in STEP_STATES), None)
        if unknown is not None:
            raise StepStateUnknown(unknown)
        reviewed = {step["text"] for step in self._steps if step["state"] == "done"}
        ticked = next((step["text"] for step in steps if step["text"].startswith(HUMAN_STEP_MARKS) and step["state"] == "done" and step["text"] not in reviewed), None)
        if ticked is not None:
            raise HumanStepIsThePersons(self._prompt, ticked)
        kept = {step["text"]: step["direction"] for step in self._steps if step.get("direction")}
        worded = [_step_of(persons_words(step["text"]), step["state"], step.get("title", ""), self._direction_of(step, kept)) for step in steps]
        self._steps = [dict(step) for step in worded if step["text"]]

    def _direction_of(self, step: PromptStep, kept: dict[str, DirectionRecord]) -> DirectionRecord | None:
        """The direction a step planned again keeps: the one it is given, checked (*CddDirection.from_record*), else the
        one the step of the same words already had, so a task list copied onto the card, which carries no directions,
        loses none."""
        if step.get("direction"):
            return CddDirection.from_record(step["direction"]).record
        return kept.get(persons_words(step["text"]))

    def add(self, text: str, title: str = "", direction: DirectionRecord | None = None) -> None:
        """Add text as the last step, not started, with title, its own short statement, and direction, when given."""
        self._steps.append(dict(_step_of(text, "pending", title, direction)))

    def take_off_interruptions(self) -> list[PromptStep]:
        """Take off the person's interruptions not done yet and answer them, each its text and title, in order; the
        agent's own steps and the interruptions already done stay."""
        taken = [step for step in self._steps if step["text"].startswith(INTERRUPTION_MARK) and step["state"] != "done"]
        self._steps = [step for step in self._steps if step not in taken]
        return [_step_of(step["text"], step["state"], step.get("title", ""), step.get("direction")) for step in taken]

    def _refuse_human_step(self, number: int) -> None:
        step = self._step(number)
        if number in self.human_steps and step["state"] != "done":
            raise HumanStepIsThePersons(self._prompt, step["text"])

    def _step(self, number: int) -> dict:
        if not 1 <= number <= len(self._steps):
            raise StepNotPlanned(self._prompt, number, len(self._steps))
        return self._steps[number - 1]

    def not_done_before(self, number: int) -> list[int]:
        """The number, from 1, of each step of work before step number that is not done, which holds back the question
        step number asks; the person's own steps hold nothing back."""
        return [place for place, step in enumerate(self._steps[:number - 1], start=1) if step["state"] != "done" and not step["text"].startswith(HUMAN_STEP_MARKS)]

    @property
    def human_steps_not_done(self) -> list[tuple[int, str]]:
        """Each human step the person has not ticked, reached by the work or not: its number, from 1, and its question
        in one line, its title or its words cut short."""
        return [(number, self.title_of(number) or _title_cut_from(self._step(number)["text"])) for number in self.human_steps if self._step(number)["state"] != "done"]


# The keys of a card that *Item* reads and writes itself; any other key a card holds it writes back as it read it.
_ITEM_KEYS = frozenset({"id", "text", "steps", "attachments", "is_done", "robot", "waits_on_chat", "deleted_attachments", "title", "is_open", "open_decisions", "refers_to", "about"})
# What a card can be the one open card for, every cause found meanwhile a step of it. Whoever looks for that card, such
# as the cdd server's watch, finds it by this mark, whoever made it and whatever its title says.
CARD_SUBJECTS = ("slow-calls", "server-memory")


@noCatalog
@identity("id")
@agent_toolset
class Item:
    """*Item* is one piece of work on a chat's queue, drawn as a card: its own id, which stays when it moves or is
    edited, its text, the steps planned for it, the files queued with it, the bot it is given to in sub-agent mode, and
    whether its work is done; a finished item stays on the queue, drawn dim, until the queue is flushed. Each of its
    tools changes it on its queue, holding the queue's file from its read to its write, and answers only that it worked;
    ``record`` is what the queue's file keeps of it, in the keys every lane's server reads."""

    def __init__(self, record: dict, queue: Queue | None = None) -> None:
        self._queue = queue
        self._id: str = record["id"]
        self._text: str = record["text"]
        # Whether the file named each optional field, so record writes back exactly the keys it read.
        self._has_steps = "steps" in record
        self.steps = ItemSteps(self._id, list(record.get("steps", [])))
        self._attachments: list[str] | None = list(record["attachments"]) if "attachments" in record else None
        self._is_done: bool | None = record.get("is_done") if "is_done" in record else None
        self._robot: str = record.get("robot", "")
        self._waits_on_chat: str = record.get("waits_on_chat", "")
        self._deleted_attachments: list[str] = list(record.get("deleted_attachments", []))
        self._title: str = record.get("title", "")
        self._is_open: bool = record.get("is_open", False) is True
        self._open_decisions: list[int] = list(record.get("open_decisions", []))
        self._refers_to: DecisionReference | None = record.get("refers_to")
        self._about: str = record.get("about", "")
        # The keys of the card this server does not keep itself, such as a field a newer server added: written back as
        # they were read, so a server one lane behind never strips a card of what the other lane gave it.
        self._kept_unread: dict = {key: value for key, value in record.items() if key not in _ITEM_KEYS}

    @classmethod
    def new(cls, text: str, steps: list[str | NewStep] | None = None, robot: str = "", title: str = "", about: str = "") -> Item:
        """A new item of text, with an id of its own, its title, a short statement of its goal in plain words, its steps
        each not started, given to robot, and what it is about (``_set_about``). An item given no title is refused, naming its text: the band shows each card by
        its title, so none is ever left untitled."""
        made = cls({"id": uuid.uuid4().hex[:_PROMPT_ID_LENGTH], "text": persons_words(text)})
        if not _title_of(title):
            raise ItemTitleMissing(made.text)
        if steps:
            made._plan([_pending(step) for step in steps])
        made._assign(robot)
        made._title = _title_of(title)
        made._set_about(about)
        return made

    @classmethod
    def of_persons_words(cls, text: str, steps: list[str] | None = None) -> Item:
        """A new item of the person's own words, with no agent there to title it, such as a handoff's step: titled by its
        words, cut at a whole word. The queue band titles the words the person types there the same way, before it
        queues them (titles.ts)."""
        return cls.new(text, steps, title=_title_cut_from(text))

    @classmethod
    def sent_back(cls, decision: WaitingDecision, answer: PersonsAnswer, robot: str) -> Item:
        """The card the person's answer opens for the further work a decision needs, given to robot: titled by their
        words and the decision they answered, its text naming the decision it refers to, its question and their answer,
        and referring to that decision with its question and their words, so its own review can show what it follows."""
        where = f"step {decision['step']} of card [{decision['item']}]" if decision["step"] else f"card [{decision['item']}]"
        asked = decision["title"] or decision["question"]
        made = cls.new(f'{SENT_BACK_MARK} The person sent back {where}: "{answer.words}". It asked: {decision["question"]}', robot=robot, title=f'Act on "{answer.words}": {asked}')
        made._refers_to = DecisionReference(item=decision["item"], step=decision["step"], question=decision["question"], answer=answer.words)
        return made

    @classmethod
    @tool_subject
    def load(cls, chat: str, item: str, *, call: ToolCall) -> Item:
        """The item whose id is item on the queue of chat, as *Queue.load* finds that queue."""
        return Queue.load(chat, call=call).item(item)

    @property
    @data_field
    def id(self) -> str:
        return self._id

    @property
    @data_field
    def text(self) -> str:
        return self._text

    @property
    @data_field
    def title(self) -> str:
        """Its own short statement of its goal in plain words, which the band shows with its text folded under it until
        the person opens it; empty for an item given none, never cut from its text."""
        return self._title

    @property
    @data_field
    def about(self) -> str:
        """What it is the one open card for, one of CARD_SUBJECTS; empty for any other card."""
        return self._about

    @property
    @data_field
    def is_open(self) -> bool:
        """Whether the person opened it in the band to read its whole text; it stays as they left it until they press
        its title again."""
        return self._is_open

    @property
    @data_field
    def refers_to(self) -> DecisionReference | None:
        """The decision whose further work it is, for a card the person's answer opened; none for any other card."""
        return self._refers_to

    @property
    @data_field(key="steps")
    def listed_steps(self) -> list[ShownStep]:
        """The steps planned for it, in order, each with the CDD tool it names; none until the agent plans them."""
        return self.steps.shown

    @property
    @data_field
    def direction(self) -> dict:
        """Its steps' directions joined: the CDD practices, fidelities, formats and actions its work uses, with their marks
        and words; empty when no step was given one."""
        return self.steps.direction.shown

    @property
    @data_field
    def step_pointer(self) -> int:
        """The place, from 0, of its first step not done, where its steps' pointer stands."""
        return self.steps.pointer

    @property
    @data_field
    def human_steps(self) -> list[int]:
        """The number, from 1, of each of its human steps, whose text starts with [human review] or [review summary]: the
        person's to look at or decide and to tick done, never the agent's. Reaching one marks the item waiting on the
        person."""
        return self.steps.human_steps

    @property
    @data_field
    def attachments(self) -> list[str]:
        """The files queued with it, each a path in the chat's folder."""
        return list(self._attachments or [])

    @property
    @data_field
    def is_done(self) -> bool:
        return bool(self._is_done)

    @property
    def is_finished(self) -> bool:
        """Whether it is done with nothing left for the person: no reviewer's [review summary] waits on their tick, so a
        flush may take it off without losing a decision."""
        return self.is_done and not self.steps.awaits_review_tick

    @property
    @data_field
    def robot(self) -> str:
        """The bot it is given to in sub-agent mode; empty for none."""
        return self._robot

    @property
    def run_outcome(self) -> str:
        """How a robot's run on it ended, read from where it stands: done; waiting on the person, for a decision or
        their step; waiting on another chat; or stopped with the card not done."""
        if self.is_done:
            return "done"
        if self._text.startswith(DECISION_MARK) or self.steps.waits_on_person:
            return "waiting on the person"
        if self._waits_on_chat:
            return "waiting on another chat"
        return "stopped, card not done"

    @property
    def waiting_decisions(self) -> list[WaitingDecision]:
        """The decisions it waits on the person for: while it is open, each human step not ticked, a [human review]
        question or a [review summary], with its words; with none, itself when its text starts with [decision
        required], its question the text after the mark, unless it waits at a human step. Done, only each reviewer's
        [review summary] not ticked, as the summary comes after the work."""
        steps = [self._decision(number, question) for number, question in self._decision_steps]
        if self.is_done:
            return steps
        if steps or self.steps.is_at_human_step or not self._text.startswith(DECISION_MARK):
            return steps
        return [self._decision(0, self._text[len(DECISION_MARK):].strip())]

    @property
    def _decision_steps(self) -> list[tuple[int, str]]:
        """The human steps not ticked that wait on the person: every one reached while it is open; done, only a
        reviewer's [review summary]."""
        return self.steps.review_summaries_not_done if self.is_done else self.steps.decision_steps_not_done

    def _decision(self, step: int, question: str) -> WaitingDecision:
        title = self.steps.title_of(step) if step else self._title
        return WaitingDecision(item=self._id, step=step, question=question, title=title, is_open=step in self._open_decisions, context=self._decision_context(step))

    def _decision_context(self, step: int) -> DecisionContext:
        """The context of its decision at step, 0 for its own: its goal, the decision it follows, and the steps done
        before it, every step done for its own decision."""
        before = self.steps.listed[: step - 1] if step else self.steps.listed
        done = [planned["text"] for planned in before if planned["state"] == "done"]
        text = self._text.removeprefix(DECISION_MARK)
        return DecisionContext(card=self._title or " ".join(text.split()), follows=self._followed_decision, done=done)

    @property
    def _followed_decision(self) -> FollowedDecision | None:
        """The decision whose further work it is, its question and the person's words; none for a card no answer opened,
        or one opened before they were kept."""
        if not self._refers_to or "question" not in self._refers_to:
            return None
        return FollowedDecision(question=self._refers_to["question"], answer=self._refers_to.get("answer", ""))

    @property
    def asks_person(self) -> str:
        """What it waits on the person for, while it is open: a decision (ASKS_DECISION) when its text starts with
        [decision required] or the work has reached a [human review] question; a review (ASKS_REVIEW) when only a
        [review summary] is not ticked, done or not; empty when it waits on the person for nothing."""
        if self.is_done:
            return ASKS_REVIEW if self.steps.awaits_review_tick else ""
        if self._text.startswith(DECISION_MARK) or self.steps.is_question_reached:
            return ASKS_DECISION
        return ASKS_REVIEW if self.steps.awaits_review_tick else ""

    @property
    @data_field
    def waits_on_chat(self) -> str:
        """The id of the other chat whose work it waits on, such as fixes that must reach stable first; empty for none.
        An item waiting on the person is one asking a decision, whose text starts with [decision required]."""
        return self._waits_on_chat

    @property
    @data_field
    def is_to_do(self) -> bool:
        """Whether it is still to be done, work an agent can take now: not done, asking no decision of the person,
        which an item whose text starts with [decision required] does, not waiting on the person by its steps (its
        pointer on a human step, or a [review summary] not ticked), whatever its text now says, and waiting on no other
        chat. The queue's pointer stands on the first item to do, and a bot's stopped sub-agent is checked on only for an
        item still to do."""
        return (not self.is_done and not self._text.startswith(DECISION_MARK) and not self.steps.waits_on_person
                and not self._waits_on_chat)

    @property
    def is_under_way(self) -> bool:
        """Whether it is open with one of its steps under way."""
        return not self.is_done and any(step["state"] == "in_progress" for step in self.steps.listed)

    @property
    def brief(self) -> list[str]:
        """How queue.show lists it while it is open: one line of its id, its bot, its title, or the start of its text
        when it has none, and what it is about, then, while one of its steps is under way, each step with its state."""
        bot = f" ({self._robot})" if self._robot else ""
        about = f" (about {self._about})" if self._about else ""
        line = f"[{self._id}]{bot} {self._title or ' '.join(self._text.split())[:BRIEF_TEXT_COLUMNS]}{about}"
        listed = self.steps.listed
        if not any(step["state"] == "in_progress" for step in listed):
            return [line]
        return [line, *(f"  {STEP_MARKS[step['state']]} {step['text']}" for step in listed)]

    def step(self, number: int = 0) -> ItemStep:
        """Its step number, counted from 1; with no number, the step its pointer stands on."""
        return ItemStep(self._held_queue, self._id, number)

    @mcp
    @agent_tool
    def edit(self, text: str) -> dict:
        """Change the text of this item, keeping its place. Text that is only spaces changes nothing. Answers only that it worked."""
        return self._held_queue.change(self._id, lambda found: found._edit(text))

    @mcp
    @agent_tool
    def done(self) -> dict:
        """Mark this item done once its work is done: it stays in its place, drawn dim, so the person sees it finish, and the next item not done is the next to do. An agent working through the queue does each item in order, first to last, and calls this as it finishes each one. In a session, the whole queue is then saved in the session's work folder as latest-prompt-queue.json, so a new chat on the session starts from it with queue.load_from_file, without a handoff. Answers only that it worked."""
        answer = self._held_queue.change(self._id, Item._mark_done)
        self._held_queue.keep_latest()
        self._held_queue.happened(QueueEvent.now(self._id, DONE, self._robot or LEAD_ROBOT))
        return answer

    @mcp
    @agent_tool
    def reopen(self) -> dict:
        """Open this done item again so it runs again: it is no longer done, and its steps are not started. Answers only that it worked."""
        answer = self._held_queue.change(self._id, Item._reopen)
        self._held_queue.happened(QueueEvent.now(self._id, REOPENED, LEAD_ROBOT))
        return answer

    @mcp
    @agent_tool
    def move(self, to: int) -> dict:
        """Move this item to place to, counted from 0 at the front of the queue as queue.show lists it: the older done items the answer leaves out keep their places. Answers only that it worked."""
        return self._held_queue.move_item(self._id, to)

    @mcp
    @agent_tool
    def remove(self) -> dict:
        """Take this item off the queue, keeping a copy of it in the chat's queue archive; the files attached to it are deleted with it. Answers only that it worked."""
        return self._held_queue.remove_item(self._id)

    @mcp
    @agent_tool
    def assign(self, bot: str) -> dict:
        """Give this item to the bot named bot, the sub-agent that works it in sub-agent mode: the queue keeps it, so each bot's items come back after a reload. An empty bot takes the item off its bot. A bot already on the queue is matched with no regard to case or outer spaces and keeps the spelling the queue first held, so bOLT and Bolt are one bot. Answers only that it worked."""
        named = self._held_queue.bot(bot).name
        return self._held_queue.change(self._id, lambda found: found._assign(named))

    @mcp
    @agent_tool
    def wait_on_person(self) -> dict:
        """Mark this item waiting on the person's answer, such as their yes: its text starts with [decision required], so the queue's pointer passes over it and a bot whose sub-agent stopped on it is not checked on, until stop_waiting clears the wait. Give the item, with item.edit, the question after the mark, written for the person: the question in one sentence first, then the choices with the one you recommend first, and file names, class names and commit ids last. It waits on no other chat. An item with a [review summary] step not ticked gets no mark: it waits on the person's tick already and asks nothing, so it is never listed as a decision. Answers only that it worked."""
        return self._held_queue.change(self._id, Item._wait_on_person)

    @mcp
    @agent_tool
    def wait_on_chat(self, on_chat: str) -> dict:
        """Mark this item waiting on the work of the chat whose id is on_chat, one picked from chat.every, such as fixes that must reach stable first: the queue's pointer passes over it and a bot whose sub-agent stopped on it is not checked on, until stop_waiting clears the wait. It no longer waits on the person. A chat the chats folder keeps no folder for is refused. Answers only that it worked."""
        if not _chat_folder(on_chat).is_dir():
            raise ChatNotKnown(on_chat, CHATS_FOLDER.path)
        return self._held_queue.change(self._id, lambda found: found._wait_on_chat(on_chat))

    @mcp
    @agent_tool
    def stop_waiting(self) -> dict:
        """Clear the wait of this item, on the person or on another chat: it waits to be done again, so the queue's pointer stands on it in its turn and a bot that stops with it not done is checked on again. Answers only that it worked."""
        return self._held_queue.change(self._id, Item._stop_waiting)

    @mcp
    @agent_tool
    def answer(self, step: int, answer: str) -> dict:
        """The person's answer from the queue band, never the agent's, to the decision waiting on this item: on its [human review] step number step, or, with step 0, on the item itself when its text starts with [decision required]. The answer is kept on the item with today's date and the person's words, and the decision comes off the decisions waiting at once: an approval, such as yes, looks good, or a yes on every line for a decision with several questions, ticks the step; an answer that only names a choice the question lists, such as 1 or a, ticks it too, keeping the choice's words; any other answer closes it as a [sent back] step naming a new card, right after this one and given its robot, that refers to the decision and holds the further work it needs; an answer to the item itself is kept as an [answered] step and clears its wait. A decision that no longer waits, or an answer with no words, is refused. Answers that it worked, with its outcome: approved, choice made, sent back or answered, the new card's id when it sent back, and the words of the choice made, which says what to do next: when it asks for work, put that work on a card first, so it is not lost."""
        words = PersonsAnswer(answer)
        if not words.words:
            raise AnswerEmpty(self._id, step)
        return self._held_queue.answer_item(self._id, step, words, datetime.now().date().isoformat())

    @mcp
    @agent_tool
    def set_open(self, is_open: bool) -> dict:
        """The person's press on this card's title in the queue band: open, its whole text and steps shown under the title, or closed to the title alone. It stays as they left it. Answers only that it worked."""
        return self._held_queue.change(self._id, lambda found: found._set_open(is_open))

    @mcp
    @agent_tool
    def set_title(self, title: str) -> dict:
        """Give this card title, a short statement of its goal in plain words, which the queue band shows for it with its text folded under it: written as a title, never its text's first sentence cut short. A title of no words takes its title off, and the band shows it untitled. Answers only that it worked."""
        return self._held_queue.change(self._id, lambda found: found._set_title(title))

    @mcp
    @agent_tool
    def set_about(self, about: str) -> dict:
        """Say what this card is the one open card for: slow-calls, for the causes of calls that take 10 seconds or more, or server-memory, for a cdd server with no memory left. The cdd server's watch puts each cause it finds on the open card so marked, whoever made it and whatever its title says, and makes a card of its own only when no live chat's queue has one. Empty takes the mark off. Anything else is refused. Answers only that it worked."""
        return self._held_queue.change(self._id, lambda found: found._set_about(about))

    @mcp
    @agent_tool
    def set_decision_open(self, step: int, is_open: bool) -> dict:
        """The person's press on the title of the decision waiting on this card at step, 0 for the card's own: open, its whole question shown under its title, or closed to the title alone, in the card and in Outstanding decisions alike. It stays as they left it. A decision that no longer waits is refused. Answers only that it worked."""
        return self._held_queue.change(self._id, lambda found: found._set_decision_open(step, is_open))

    @mcp
    @agent_tool
    def add_interruption(self, text: str, title: str) -> dict:
        """File a message the person sent under this item, the goal it belongs to: it becomes the item's last step, not started, its text starting [interruption], with title, a real title you write, a short statement of what it asks in plain words (a message given none is refused), and a done item opens again, since it has work again. Move it to an item of its own with queue.new_item when it is separate work. A message that is only spaces files nothing and opens nothing. Answers only that it worked."""
        answer = self._held_queue.change(self._id, lambda found: found._interrupt(text, title))
        if persons_words(text).strip():
            self._held_queue.happened(QueueEvent.now(self._id, INTERRUPTED, PERSON, persons_words(text)))
        return answer

    @mcp
    @agent_tool
    def add_step(self, text: str, title: str = "", direction: DirectionRecord | None = None) -> dict:
        """Add the person's words of text as this item's last step, not started, with title, a short statement in plain words, for a [human review] question or a [review summary] the decision's title the band shows, and with direction, the CDD guidance the step's work uses: its practices (such as Stories, Clean Engineering), their fidelities (scenarios, code), the formats it writes (markdown, python) and the actions it runs (generate, validate), as typed fields the band draws the step's CDD marks from, never words in its text. Give every step of practice work its direction. A direction naming a practice, fidelity, format or action CDD does not have is refused, naming what CDD has, and nothing is added. Every step the item had keeps its state: a done item opens again, since it has work again, except for a reviewer's [review summary], which leaves it done and waits among the decisions for the person's tick. Text that is only spaces adds nothing and opens nothing. Write a [human review] or [review summary] step for the person, who reads it without opening the code: first the verdict or the question in one sentence, then each problem as what could go wrong and for whom, then the choices with the recommended one first, and the file names, class names and commit ids last, after "References:". Answers only that it worked."""
        checked = CddDirection.from_record(direction or {}).record
        return self._held_queue.change(self._id, lambda found: found._add_step(text, title, checked))

    @mcp
    @agent_tool
    def split(self) -> dict:
        """Split this item when it has gathered the person's interruptions: each [interruption] step not done yet becomes an item of its own, in order, right after it and given its bot, and comes off its steps. It keeps its own steps and the interruptions already done. An item with no interruption still to do changes nothing. Each item it makes should be about an hour of work ending in one piece of feedback for the person; to split an item's own steps, queue the parts with bot.new and move them after it with item.move. Answers only that it worked."""
        return self._held_queue.split_item(self._id)

    @mcp
    @agent_tool
    def attach(self, filename: str, media_type: str, data: str) -> dict:
        """Keep an image or document pasted in a queued draft beside this item: data is its bytes in base64, saved as a file in this chat's folder whose path the item lists under attachments, for the agent to open when it takes the item. Answers only that it worked."""
        return self._held_queue.attach_to_item(self._id, PastedFile(filename, media_type, data))

    @mcp
    @agent_tool
    def set_steps(self, steps: list[PromptStep]) -> dict:
        """Give this item the steps planned for it, in order, each its text and its state: pending, in_progress, or done, and, for each step of practice work, its direction: the CDD practices, fidelities, formats and actions the step uses ({"practices": ["Stories"], "fidelities": ["scenarios"], "formats": ["markdown"], "actions": ["generate"]}), which the band draws as the step's CDD marks; a step given no direction keeps the one the step of the same words had, and a direction naming a practice, fidelity, format or action CDD does not have is refused, naming what CDD has, leaving the steps as they were. Plan an item as its major steps, five at most: a goal that needs more is several items, one for each major part. A cdd server restart, a plugin reload, a redeploy or a retest is never a step of a bot's small items: it comes once, as the bot's final item, after its last item. They replace any steps it had, so the agent's task list for the item is copied whole each time it changes. A step whose text is only spaces is left out, and a state that is none of the three is refused. Answers only that it worked."""
        unknown = next((step["state"] for step in steps if step["state"] not in STEP_STATES), None)
        if unknown is not None:
            raise StepStateUnknown(unknown)
        return self._held_queue.change(self._id, lambda found: found._plan(steps))

    @property
    def _held_queue(self) -> Queue:
        """The queue this item stands on; an item made outside a queue, such as one being created, has none to change."""
        if self._queue is None:
            raise PromptNotQueued(self._id, "", [])
        return self._queue

    def _edit(self, text: str) -> None:
        if text.strip():
            self._text = text.strip()

    def _mark_done(self) -> None:
        self._is_done = True

    def _reopen(self) -> None:
        self._is_done = False
        self.steps.restarted()

    def _wait_on_person(self) -> None:
        self._waits_on_chat = ""
        if not self._text.startswith(DECISION_MARK) and not self.steps.awaits_review_tick:
            self._text = f"{DECISION_MARK} {self._text}"

    def _wait_on_chat(self, chat: str) -> None:
        self._stop_waiting()
        self._waits_on_chat = chat

    def _stop_waiting(self) -> None:
        self._waits_on_chat = ""
        if self._text.startswith(DECISION_MARK):
            self._text = self._text[len(DECISION_MARK):].strip()

    def _assign(self, robot: str) -> None:
        self._robot = robot.strip()

    def _plan(self, steps: list[PromptStep]) -> None:
        self._change_steps(lambda planned: planned.plan(steps))

    def _review_step(self, number: int) -> None:
        """The person ticked human step number done: the item waits on them no longer, unless the next step is theirs too;
        when that was its last step, the person has confirmed the last of its work, and the item is done."""
        self.steps.review_done(number)
        self._stop_waiting()
        if self.steps.are_all_done:
            self._mark_done()
        self._wait_at_human_step()

    def _answer(self, step: int, answer: PersonsAnswer, on: str, card: str = "") -> str:
        """Keep the person's answer on the decision waiting at step, 0 for the item's own, and answer how it came out:
        every way the decision closes; an approval, or one of the choices the question lists, ticks the step, and any
        other answer names card, the card opened for its work."""
        if not step:
            return self._answer_own_decision(answer, on)
        choice = answer.choice_among(self.decision_at(step)["question"])
        if answer.is_approval or choice:
            self.steps.keep_answer(step, answer, on, choice)
            self._review_step(step)
            return CHOICE_MADE if choice else APPROVED
        self.steps.send_back(step, answer, on, card)
        self._review_step(step)
        return SENT_BACK

    def _accept_reviews(self, on: str) -> int:
        """Approve each review waiting on the person, one at a time, as approving one can reach the next, and answer how
        many it approved; a decision it asks itself, at step 0, stays."""
        accepted = 0
        while reviews := [decision["step"] for decision in self.waiting_decisions if decision["step"]]:
            self._answer(reviews[0], ACCEPTED, on)
            accepted += 1
        return accepted

    def decision_at(self, step: int) -> WaitingDecision:
        """The decision waiting on the person at step, 0 for the item's own; one that no longer waits is refused."""
        found = next((decision for decision in self.waiting_decisions if decision["step"] == step), None)
        if found is None:
            raise DecisionNotWaiting(self._id, step)
        return found

    def _set_open(self, is_open: bool) -> None:
        self._is_open = is_open

    def _set_title(self, title: str) -> None:
        self._title = _title_of(title)

    def _set_about(self, about: str) -> None:
        if about and about not in CARD_SUBJECTS:
            raise CardSubjectUnknown(about)
        self._about = about

    def _set_decision_open(self, step: int, is_open: bool) -> None:
        self.decision_at(step)
        others = [opened for opened in self._open_decisions if opened != step]
        self._open_decisions = [*others, step] if is_open else others

    def _answer_own_decision(self, answer: PersonsAnswer, on: str) -> str:
        asking = [decision for decision in self.waiting_decisions if decision["step"] == 0]
        if not asking:
            raise DecisionNotWaiting(self._id, 0)
        self.steps.record_answer(asking[0]["question"], answer, on)
        self._has_steps = True
        self._stop_waiting()
        return ANSWERED

    def _wait_at_human_step(self) -> None:
        if not self.is_done and self.steps.is_at_human_step:
            self._wait_on_person()

    def _change_steps(self, change: Callable[[ItemSteps], None]) -> None:
        change(self.steps)
        self._has_steps = True
        self._wait_at_human_step()

    def _interrupt(self, text: str, title: str = "") -> None:
        """Only the person's words are filed, so a message that is only spaces, or only a board viewer's state, files
        nothing and opens nothing."""
        words = persons_words(text)
        if not words:
            return
        if not _title_of(title):
            raise ItemTitleMissing(words)
        self.steps.add(f"{INTERRUPTION_MARK} {words}", title)
        self._has_steps = True
        self._is_done = False

    def _add_step(self, text: str, title: str = "", direction: DirectionRecord | None = None) -> None:
        words = persons_words(text)
        if not words:
            return
        self.steps.add(words, title, direction)
        self._has_steps = True
        if not words.startswith(REVIEW_SUMMARY_MARK):
            self._is_done = False

    def _attach(self, file: Path) -> None:
        self._attachments = [*(self._attachments or []), str(file)]

    def split_off(self) -> list[Item]:
        """Each interruption filed under it and not done yet, taken off its steps as an item of its own, given its bot."""
        return [Item.new(step["text"], robot=self._robot, title=step.get("title", "") or _title_cut_from(step["text"])) for step in self.steps.take_off_interruptions()]

    def delete_attachments(self, folder: Path) -> None:
        """Delete the files queued with it that folder, the chat's attachments folder, holds, as it leaves the queue:
        nothing reads them once the item is gone, so they would only grow the chat's folder. It then names them as
        deleted, no longer as attached. A file listed outside folder is not the queue's to delete, so it stays listed."""
        held = folder.resolve()
        deleted = [file for file in self.attachments if Path(file).resolve().parent == held]
        for file in deleted:
            Path(file).unlink(missing_ok=True)
        self._deleted_attachments = [*self._deleted_attachments, *deleted]
        self._attachments = [file for file in self.attachments if file not in deleted] or None

    def handed_over(self, place: int, theme: str) -> str:
        """How it reads as card number place in a message that sends it to another chat: its text, then its bot with
        the bot's theme, whether it is done, its steps each in its state, and the files queued with it, which stay
        where they are for the other chat to read."""
        lines = [_carried_on(f"{place}. {self._text}", _CARD_FIELD)]
        if self._robot:
            lines.append(f"{_CARD_FIELD}robot: {self._robot} - {theme}" if theme else f"{_CARD_FIELD}robot: {self._robot}")
        lines.append(f"{_CARD_FIELD}done: {'yes' if self.is_done else 'no'}")
        if self._waits_on_chat:
            lines.append(f"{_CARD_FIELD}waits on chat: {self._waits_on_chat}")
        lines.extend(_carried_on(f"{_CARD_FIELD}- [{step['state']}] {step['text']}", f"{_CARD_FIELD}  ") for step in self.steps.listed)
        if self.attachments:
            lines.append(f"{_CARD_FIELD}attachments: {', '.join(self.attachments)}")
        return "\n".join(lines)

    @property
    def handed_off_state(self) -> str:
        """Where it stands, as a handoff names it: done, waiting on another chat, waiting on the person's decision, at
        the step being worked (the first not done) with that step's text, or waiting to start."""
        if self.is_done:
            return "[done]"
        if self._waits_on_chat:
            return f"[waiting on chat {self._waits_on_chat}]"
        if self._text.startswith(DECISION_MARK):
            return DECISION_MARK
        steps = self.listed_steps
        place = next((number for number, step in enumerate(steps, start=1) if step["state"] != "done"), 0)
        if not place:
            return "[waiting]"
        return f"[step {place} of {len(steps)}: {steps[place - 1]['text']}]"

    @property
    def record(self) -> dict:
        """What the queue's file keeps of it: id and text, and steps, attachments, is_done, robot and waits_on_chat only
        when it has them, the keys the stable and dev lanes' servers both read; and, once it has left the queue, the
        files deleted with it, which only its copy in the queue archive keeps. Any key it read and does not keep itself is
        written back as it was read."""
        kept: dict = {**self._kept_unread, "id": self._id, "text": self._text}
        if self._has_steps:
            kept["steps"] = self.steps.listed
        if self._attachments is not None:
            kept["attachments"] = list(self._attachments)
        if self._is_done is not None:
            kept["is_done"] = self._is_done
        if self._robot:
            kept["robot"] = self._robot
        if self._waits_on_chat:
            kept["waits_on_chat"] = self._waits_on_chat
        if self._deleted_attachments:
            kept["deleted_attachments"] = list(self._deleted_attachments)
        if self._title:
            kept["title"] = self._title
        if self._is_open:
            kept["is_open"] = True
        if self._open_decisions:
            kept["open_decisions"] = list(self._open_decisions)
        if self._refers_to:
            kept["refers_to"] = dict(self._refers_to)
        if self._about:
            kept["about"] = self._about
        return kept

    @property
    def decisions_left(self) -> list[DecisionLeft]:
        """Each decision on it that Accept all leaves, with why: a human step the work has not reached, or any on an
        item marked done, whose questions no longer wait on the person; and the question the item asks itself."""
        steps = [DecisionLeft(item=self._id, step=number, question=question, why=self._why_left(number), is_card_done=self.is_done) for number, question in self.steps.human_steps_not_done]
        own = [DecisionLeft(item=self._id, step=0, question=decision["title"] or _title_cut_from(decision["question"]), why="the card asks it itself, so it needs the person's answer", is_card_done=False)
               for decision in self.waiting_decisions if not decision["step"]]
        return [*steps, *own]

    def _why_left(self, step: int) -> str:
        before = self.steps.not_done_before(step)
        numbers = f"step{'s' if len(before) > 1 else ''} {', '.join(map(str, before))} before it"
        if self.is_done:
            return f"its card is marked done, with {numbers} not done" if before else "its card is marked done"
        return f"{numbers} {'are' if len(before) > 1 else 'is'} not done"


@noCatalog
@agent_toolset
class ItemStep:
    """*ItemStep* is one step of an item on a chat's queue, named by its number counted from 1, or, with no number, the
    step the item's pointer stands on. Each of its tools changes the step on its queue and answers only that it worked."""

    def __init__(self, queue: Queue, item: str, number: int) -> None:
        self._queue = queue
        self._item = item
        self._number = number

    @classmethod
    @tool_subject
    def load(cls, chat: str, item: str, step: int, *, call: ToolCall) -> ItemStep:
        """Step number step of the item whose id is item on the queue of chat; with step 0, the step its pointer stands on."""
        return Queue.load(chat, call=call).item(item).step(step)

    @mcp
    @agent_tool
    def done(self) -> dict:
        """Mark this step done as you finish it, as the step pointer's ▼ does: the first step not done, when not started, is then the one worked, so one call ticks a step and starts the next; with step 0, the step the pointer stands on. A [human review] or [review summary] step is the person's, and is refused. Its item stays on the queue until it is marked done with item.done, even once every step is done. Answers only that it worked."""
        return self._changing(lambda steps: steps.done(self._number))

    @mcp
    @agent_tool
    def edit(self, text: str) -> dict:
        """Change this step's text to the person's words of text, keeping its place and its state; text that is only spaces changes nothing. Answers only that it worked."""
        return self._changing(lambda steps: steps.edit(self._number, text))

    @mcp
    @agent_tool
    def set_title(self, title: str) -> dict:
        """Give this step title, a short statement in plain words: for a [human review] step, its question in one line, and for a [review summary], its verdict in one line, such as "Safe: the cleanup only removes what each test made", never a commit id or class name, which the queue band shows as the decision's title with the whole question folded under it. A title of no words takes its title off. Answers only that it worked."""
        return self._changing(lambda steps: steps.set_title(self._number, title))

    @mcp
    @agent_tool
    def move(self, place: int) -> dict:
        """Move this step to place place among its item's steps, counted from 1, as the step's up and down buttons do; a place past either end moves nothing. Answers only that it worked."""
        return self._changing(lambda steps: steps.move(self._number, place))

    @mcp
    @agent_tool
    def remove(self) -> dict:
        """Take this step off its item. Answers only that it worked."""
        return self._changing(lambda steps: steps.remove(self._number))

    @mcp
    @agent_tool
    def back(self) -> dict:
        """Work this step again, as the step pointer's ▲ does, and every step after it is not started; with step 0, the done step above the pointer. Answers only that it worked."""
        return self._changing(lambda steps: steps.back(self._number))

    @mcp
    @agent_tool
    def review_done(self) -> dict:
        """The person's tick from the queue band, never the agent's: mark this human step, one whose text starts with [human review], done once the person has looked or decided, and work the step after it; when it was the item's last step, the item is done, so a flush takes it off; with step 0, the step the pointer stands on. Its item waits on the person no longer, unless the next step is theirs too. Answers only that it worked."""
        return self._queue.change(self._item, lambda found: found._review_step(self._number))

    def _changing(self, change: Callable[[ItemSteps], None]) -> dict:
        return self._queue.change(self._item, lambda found: found._change_steps(change))


@noCatalog
@agent_toolset
class Bot:
    """*Bot* is a robot of a chat's queue in sub-agent mode: its name, as the queue first spelled it, its theme, and the
    items given to it, in queue order. The queue's file keeps it as the robot on each of its items and its theme in the
    queue's themes, so a bot is on the queue while an item names it or it has a theme."""

    def __init__(self, queue: Queue, name: str) -> None:
        self._queue = queue
        self._name = name

    @classmethod
    @tool_subject
    def load(cls, chat: str, bot: str, *, call: ToolCall) -> Bot:
        """The bot named bot on the queue of chat, matched with no regard to case or outer spaces."""
        return Queue.load(chat, call=call).bot(bot)

    @classmethod
    @mcp
    @agent_tool
    def new(cls, chat: str, name: str, theme: str = "", items: list[NewItem] | None = None, kind: str = "", *, call: ToolCall) -> dict:
        """Create the bot named name on the queue of chat, with its theme, its purpose or topic in one sentence, its kind, strategic or tactical as the agent it is started as, and its items, each {text, title, steps}, the title a real title you write, a short statement of the card's goal in plain words, never its text's first sentence, which the band shows for it, in one call (a restart, reload, redeploy or retest is never a step of its small items, only its final item, after its last): the items go to the bottom of the queue, in order, given to the bot, each with its steps not started; an item's about is as queue.new_item takes it. A bot already on the queue, matched with no regard to case or outer spaces, gets the items after its own and keeps its theme and kind when they are empty. A bot with no name, or a kind that is neither strategic nor tactical, is refused. Size each item at about an hour of work that ends in one piece of feedback the person reviews, cut along what the practice in use shows for review (one fidelity's output for one part of the map, its validate result, its drawing): work of days is several items, work of minutes goes on the item beside it. Name each card's strategy on a line of its own in its text, starting Strategy: <name>, such as Strategy: bug-fix (the words inside a sentence name none), and read it with queue-planning.strategy(name, chat) before you cut its cards: the answer's strategy holds that strategy's Cards and Rules once, when this chat does not hold it in hand, having neither read it nor been given it since the chat started and since the strategy's file last changed, and later names it and its file alone, lists the open cards of it the same robot already holds when the strategy asks what to do before a second card (bug-fix asks you to group the defects into themes and find each cause first), and tells each card naming no strategy CDD keeps to name one. Answers that it worked, with the ids of the new items and strategy, what the lead is told of their strategies."""
        return Queue.load(chat, call=call).new_bot(name, theme, items or [], kind)

    @property
    def name(self) -> str:
        return self._name

    @property
    def theme(self) -> str:
        """Its theme; empty when nobody gave it one."""
        return self._queue.themes.get(self._name, "")

    @property
    def kind(self) -> str:
        """Its kind, strategic or tactical, as the lead started it; empty when nobody gave it one."""
        return self._queue.kinds.get(self._name, "")

    @property
    def items(self) -> list[Item]:
        """The items given to it, in queue order."""
        return [item for item in self._queue.prompts if self._holds(item)]

    @property
    def next_item(self) -> Item | None:
        """Its card to work: its first item that waits to be done, never a done item, one asking the person a decision
        or one waiting on another chat; none when no item of it waits, and then its robot is not started."""
        return next((item for item in self.items if item.is_to_do), None)

    @property
    def asks_person(self) -> str:
        """What its robot waits on the person for, read from its open cards: a decision when any card asks one, else a
        review when any card's summary waits for the person's tick, else empty."""
        asks = {item.asks_person for item in self.items}
        return next((ask for ask in ASKS_IN_RANK if ask in asks), "")

    @property
    def is_lead(self) -> bool:
        """Whether it stands for the lead chat itself, which works the cards given to it and starts no robot for them."""
        return self._name.casefold() == LEAD_ROBOT

    @property
    def session(self) -> RobotSession | None:
        """The session it works in, its ticket's worktree and branch; none while it has none."""
        return self._queue.robot_sessions.get(self._name)

    @property
    def is_session_done(self) -> bool:
        """Whether its session's work is over: it has a session and cards, and every card is finished, its last card
        done once the person accepted its [human review], and no [review summary] waits; while a review waits the
        session stays open."""
        return self.session is not None and bool(self.items) and all(item.is_finished for item in self.items)

    @property
    def is_paused(self) -> bool:
        """Whether the person paused it: it is handed no card until the person starts it again."""
        return self._name.casefold() in {paused.casefold() for paused in self._queue.paused_robots}

    def is_working(self, handed: str) -> bool:
        """Whether its robot still works the item whose id is handed, the card it was last handed: that card is still
        its card to work, or a later card of it whose steps the robot has under way, as when it works first the card
        whose fix ends an earlier one (card f5dea62f584c). A later handed card with no step under way leaves the robot
        free, so an earlier card opened again is handed to it; so does a handed card done, waiting now, or no longer
        its own."""
        worked = next((item for item in self.items if item.id == handed and item.is_to_do), None) if handed else None
        first = self.next_item
        return worked is not None and (first is not None and worked.id == first.id or worked.steps.is_under_way)

    @mcp
    @agent_tool
    def set_theme(self, theme: str) -> dict:
        """Give this bot its theme: its purpose or topic as one sentence, which the queue band shows beside the bot while its items are closed. A theme given on several lines is kept as one line, a theme of only spaces takes the bot's theme off, and a bot with no name is refused. Answers only that it worked."""
        return self._queue.set_theme(self._name, theme)

    @mcp
    @agent_tool
    def set_kind(self, kind: str) -> dict:
        """Give this bot its kind as the lead starts it: strategic when it starts the strategic-robot agent, tactical when it starts the tactical-robot agent; the queue band draws a strategic robot with its own detailed robots and a tactical one, or one with no kind, with the plain ones. A kind of only spaces takes it off; any other kind, or a bot with no name, is refused, and the bot keeps the kind it had. Answers only that it worked."""
        return self._queue.set_kind(self._name, kind)

    @mcp
    @agent_tool
    def rename(self, name: str) -> dict:
        """Rename this bot to name, as a press on its name in the queue band does: every item of it and its theme move to name in one change. A name of only spaces changes nothing; a name another bot on the queue has, matched with no regard to case, or the lead's, is refused. Answers only that it worked."""
        return self._queue.rename_bot(self._name, name)

    @mcp
    @agent_tool
    def remove(self) -> dict:
        """Take this bot off the queue: its items go back to no bot, keeping their work, and its theme, its kind, its session and its pause come off; its session stays open on the board. Answers only that it worked."""
        return self._queue.remove_bot(self._name)

    @mcp
    @agent_tool
    def flush(self) -> dict:
        """Take this bot's done items off the queue, keeping a copy of them in the chat's queue archive and deleting the files attached to them, as queue.flush does for the whole queue; its items still to do, its theme and every other item stay. Answers only that it worked."""
        return self._queue.take_off_items(lambda item: item.is_finished and self._holds(item))

    @mcp
    @agent_tool
    def clear(self) -> dict:
        """For the lead only, never a person's button: take every item of this bot off the queue, done or not, keeping a copy of each in the chat's queue archive and deleting the files attached to them; every other item stays. The bot keeps its theme, so it stays ready for new items; bot.remove takes the bot off. To take off only its finished items, call bot.flush. Answers only that it worked."""
        return self._queue.take_off_items(self._holds)

    @mcp
    @agent_tool
    def accept_reviews(self) -> dict:
        """The person's Accept all on this bot's line in the queue band, never the agent's: approve every review waiting on the person on this bot's cards, each [human review] or [review summary] step reached, as an approving item.answer does, recorded as "Accepted" with today's date, so each card goes on to its next step. A card asking a decision itself ([decision required]) still waits for the person's answer. Answers how many reviews it accepted, and each decision it left on those cards with why: a review whose earlier work is not done, one on a card marked done, or a question the card asks itself. Tell the person each one left on a card marked done, since nothing else shows it to them."""
        return self._queue.accept_reviews_of(self._holds)

    @mcp
    @agent_tool
    def pause(self) -> dict:
        """The person's pause button on this bot's line in the queue band: the bot is handed no card, and nobody is asked to check on it, until the person starts it again; its cards stay where they stand, each at its step. The queue's file keeps it paused, so a reload or a chat restart finds it paused. The band asks the lead to tell its running sub-agent to stop once the step it is on is done. Answers only that it worked."""
        return self._queue.pause_robot(self._name)

    @mcp
    @agent_tool
    def start(self) -> dict:
        """The person's start button on the line of this paused bot in the queue band: the next hand-out hands it its card to work, at the step that card stands at. A bot not paused stays as it was. Answers only that it worked."""
        return self._queue.start_robot(self._name)

    @mcp
    @agent_tool
    def record_run(self, card: str, tokens: int, seconds: int, agent: str = "") -> dict:
        """Keep one run of this bot's sub-agent, which the queue mod sends each time that sub-agent ends a turn: card, the id of the card it was handed, the tokens it has used, the seconds it has run, and agent, the sub-agent's id. Its outcome is read from the card as it stands: done, waiting on the person, waiting on another chat, or stopped with the card not done; a card that went with the chat's handoff is kept as handed off, not refused. In a session, the run is also recorded in the session's queue archive (runs.jsonl), read from the sub-agent's transcript with its digest and why it stopped. Answers only that it worked."""
        return self._queue.keep_robot_run(self._name, card, tokens, seconds, agent)

    @mcp
    @agent_tool
    def open_session(self, session_file: str, *, call: ToolCall) -> dict:
        """The chat bar's session list, opened for this bot from the + on its line in the queue band: make the session whose session.json is session_file, as ticket.activate answers it (session_path), this bot's session, with the branch it works on and its own worktree, where its robot's sub-agent starts and works, in place of any session it had. A session the call cannot find is refused with RobotSessionNotFound. Answers only that it worked."""
        found = call.session_named(session_file)
        if found is None:
            raise RobotSessionNotFound(self._name, session_file)
        return self._queue.open_robot_session(self._name, _robot_session_of(found))

    @mcp
    @agent_tool
    def leave_session(self) -> dict:
        """The queue band, once it closed this bot's done session through ticket.close: the bot has no session, so with session per robot on it is not started again until it is given one. Answers only that it worked."""
        return self._queue.leave_robot_session(self._name)

    def _holds(self, item: Item) -> bool:
        return item.robot.casefold() == self._name.casefold()


def _robot_session_of(session: Session) -> RobotSession:
    """session as a robot keeps it: its name, its session.json from the project, its branch and its own worktree."""
    worktree = session.checkout.own_worktree
    return RobotSession(session=session.name, session_file=session.session_file_from_project, branch=session.branch, worktree=str(worktree.root) if worktree is not None else "")


@identity("id")
class DonePromptBrief:
    """A done item as the queue's answer brings it: its id, its text, its title, that it is done, its bot and its steps, so the pane draws
    it dim in its place with the work it did and its bot keeps its row. Its files stay in the queue's file, where reopen
    and a handoff read them, and only the latest done items come, so the answer stays short however many are done."""

    def __init__(self, prompt: Item) -> None:
        self._prompt = prompt

    @property
    @data_field
    def id(self) -> str:
        return self._prompt.id

    @property
    @data_field
    def text(self) -> str:
        return self._prompt.text

    @property
    @data_field
    def title(self) -> str:
        """Its title, which the band shows for it as for an open card."""
        return self._prompt.title

    @property
    @data_field
    def is_done(self) -> bool:
        return True

    @property
    @data_field
    def robot(self) -> str:
        """The bot it was given to; empty for none."""
        return self._prompt.robot

    @property
    @data_field
    def steps(self) -> list[ShownStep]:
        """Its steps as the band reads them, so a card the person's last review tick finished still shows the work it
        did."""
        return self._prompt.steps.shown


class RobotSessionNotFound(LookupError):
    """A robot was given a session the call cannot find by its session.json, so the robot would work nowhere anyone
    can see."""

    def __init__(self, robot: str, session_file: str) -> None:
        super().__init__(f"no session has the session.json {session_file!r}, so {robot} was given no session: pick an open ticket, a new session or a Backlog item from its session list")
        self.robot = robot
        self.session_file = session_file


class RobotNotFound(LookupError):
    """A call named a robot no item, theme or kind on the queue has, so there is no robot to act on."""

    def __init__(self, robot: str, known: list[str]) -> None:
        super().__init__(f"{robot.strip()} is no robot on the queue: pause one of {', '.join(known) or 'none, as the queue has no robot'}")
        self.robot = robot
        self.known = known


class RobotNameTaken(ValueError):
    """A robot was renamed to the name another robot on the queue has, matched with no regard to case, or to the
    lead's: two robots of one name would share their cards."""

    def __init__(self, robot: str, name: str) -> None:
        super().__init__(f"{name.strip()} is already a robot's name on the queue: give {robot} another name")
        self.robot = robot
        self.name = name


class ChatIdNotAnId(ValueError):
    """A call named a chat by something that is not a chat id: empty, or a path that leads out of the chat's own folder."""

    def __init__(self, chat: str) -> None:
        super().__init__(f"{chat!r} is not a chat id: a chat id names one chat's folder, so it is not empty and holds no /, \\, : or ..")
        self.chat = chat


class ChatNotKnown(LookupError):
    """A call from one chat named another chat that no folder in the chats folder is kept for: a mistyped chat id, or a
    chat that never connected. Queued there, the item would wait on a queue nobody reads while the caller is told it
    worked."""

    def __init__(self, chat: str, chats_folder: Path) -> None:
        super().__init__(f"no chat {chat!r} is known: the chats folder {chats_folder} keeps no folder for it; check the chat id, or name no chat to use the calling chat's own queue")
        self.chat = chat


class NoPromptsToSend(ValueError):
    """A call asked to send a chat's items to another chat and named none."""

    def __init__(self, chat: str) -> None:
        super().__init__(f"no item was named to send from the queue of chat {chat}: select the items to send")
        self.chat = chat


class PromptsSentToOwnChat(ValueError):
    """A call asked to send a chat's items to that chat itself, where they already are."""

    def __init__(self, chat: str) -> None:
        super().__init__(f"the items are already on the queue of chat {chat}: pick another chat to send them to")
        self.chat = chat


class RobotNotNamed(ValueError):
    """A call gave a theme or items to a bot with no name, which no bot row shows and no item can be given to."""

    def __init__(self, robot: str, theme: str) -> None:
        super().__init__(f"{robot!r} names no bot, so the theme {theme!r} was not kept: name the bot")
        self.robot = robot
        self.theme = theme


class BotKindUnknown(ValueError):
    """A call gave a bot a kind that is neither strategic nor tactical, which no agent is started as."""

    def __init__(self, robot: str, kind: str) -> None:
        super().__init__(f"{kind!r} is no kind of robot, so {robot!r} keeps the kind it had: give one of {', '.join(ROBOT_KINDS)}")
        self.robot = robot
        self.kind = kind


class RobotRunsUnreadable(JsonFileUnreadable):
    """A chat's record of robot runs holds a line that is not a run. Nothing is written over it, so a person can repair
    it or move it away."""

    def message(self, path: Path, cause: Exception) -> str:
        return f"the robot runs file {path} holds a line that is not a run ({cause}); repair it or move it away"


class QueueFileUnreadable(JsonFileUnreadable):
    """A chat's queue file does not hold a prompt queue: it is damaged, cut off, empty, or holds something other than
    items that each have an id of their own and a text. Nothing is written over it, so what it holds stays for a person
    to repair."""

    def message(self, path: Path, cause: Exception) -> str:
        return f"the prompt queue file {path} does not hold a prompt queue ({cause}); nothing is written over it, so repair it or move it away"


class PromptNotQueued(LookupError):
    """A call named an item the queue does not hold, such as one already sent or removed."""

    def __init__(self, prompt: str, chat: str, held: list[str], taken_off: str = "") -> None:
        """The queue of chat, which holds the items held, was read: a call that names another chat reads another
        queue. taken_off is when the chat's queue archive says the item was taken off it; empty when it never was."""
        told = f"no prompt {prompt!r} is on the queue of chat {chat}, which holds {', '.join(held) or 'nothing'}"
        super().__init__(f"{told}; {prompt} was taken off the queue at {taken_off}" if taken_off else told)
        self.prompt = prompt


class PromptHandedOff(PromptNotQueued):
    """A call named an item that went with a handoff the chat wrote: the chat that takes the handoff up works it now, so
    a robot still working it stops."""

    def __init__(self, prompt: str, chat: str, handoff: str) -> None:
        LookupError.__init__(self, f"{prompt} went with the handoff {handoff} from chat {chat}, and the chat that takes the "
            "handoff up works it now: stop its work, keep what is done, and report what you changed")
        self.prompt = prompt
        self.handoff = handoff


def _checked_kind(robot: str, kind: str) -> None:
    """Refuse kind for robot unless it is strategic, tactical, or only spaces, which takes a kind off; case and outer
    spaces aside."""
    if kind.strip() and kind.strip().casefold() not in ROBOT_KINDS:
        raise BotKindUnknown(robot, kind)


def _checked_cards(cards: object, refused: Callable[[str], QueueFileUnreadable]) -> list[dict]:
    """cards, a queue file's prompts, once each is an item with a text and an id of its own; refused names the fault
    otherwise, since a change made to such a file changes the wrong item or none."""
    if not isinstance(cards, list):
        raise refused(f"its prompts are {type(cards).__name__}, not a list of cards")
    places: dict[str, int] = {}
    for place, card in enumerate(cards, start=1):
        if not isinstance(card, dict) or not isinstance(card.get("text"), str):
            raise refused(f"card {place} has no text: {card!r}")
        if not isinstance(card.get("id"), str) or not card["id"]:
            raise refused(f"card {place} has no id: {card!r}")
        if card["id"] in places:
            raise refused(f"cards {places[card['id']]} and {place} share the id {card['id']!r}")
        places[card["id"]] = place
    return cards


@noCatalog
@identity("chat")
@language_adapter(language="typescript")
@agent_toolset
class Queue:
    """The items one chat has queued, in the order they will be done: its own items, given to no bot, and its bots, each
    with the items given to it. The chat's prompt-queue mod draws it and shows it to the agent while it plays; the agent
    does the items in order and marks each one done; an agent in the chat queues work on it the same way; switching the
    chat to a session queues that session's handoff steps on it. Several processes change one chat's queue, the stable
    lane's cdd server and the dev lane's among them, so each change holds the queue's file from its read to its write and
    no caller's change is lost. Only show answers the whole queue; every other tool answers only that it worked."""

    def __init__(self, chat: str, file: Path, archive: Path | None = None, handed_off_with: str = "", transcripts: Transcripts | None = None) -> None:
        """handed_off_with names the handoff whose kept queue file is file, when this is the queue a handoff of chat
        kept beside it rather than the chat's own: a change made to it answers that its card went with that handoff.
        transcripts: where Claude Code keeps the chat's transcripts, which each run recorded is read from."""
        self._chat = chat
        self._transcripts = transcripts or Transcripts.of_claude()
        self._folder = file.parent
        self._file = KeptJsonFile(file, QueueFileUnreadable)
        self._archive_folder = archive or file.parent / ARCHIVE_FOLDER
        self._session_folder = archive.parent if archive is not None and not handed_off_with else None
        self._attachments_folder = file.parent / ATTACHMENTS_FOLDER
        self._handed_off_with = handed_off_with

    @classmethod
    @tool_subject
    def load(cls, chat: str, *, call: ToolCall) -> Queue:
        """The queue of chat; with chat empty, of the chat the call came from, so an agent queues work on its own
        chat's queue without knowing its id. Another chat must be one the chats folder keeps a folder for, else
        *ChatNotKnown* is raised and nothing is written, so a mistyped chat id never makes a queue nobody reads. Items
        taken off it are archived in the folder of the session the call works in: its work folder, in the ticket's
        worktree, beside the rest of that session's work; in no session, beside the queue in the chat's folder."""
        session = call.session
        archive = session.work_folder / ARCHIVE_FOLDER if session is not None and session.work_folder is not None else None
        named = chat.strip() or call.chat_id
        queue = cls.of_chat(named, archive)
        if named != call.chat_id and not queue.is_kept:
            raise ChatNotKnown(named, CHATS_FOLDER.path)
        return queue

    @classmethod
    def of_chat(cls, chat: str, archive: Path | None = None) -> Queue:
        """The queue of the chat whose id is chat, kept in that chat's own folder, its archive in the folder archive
        when one is given. A chat id is never a path: an empty one, or one holding a folder separator, a drive or two
        dots, is refused, so no queue is written outside the chats folder."""
        return cls(chat, _chat_folder(chat) / QUEUE_FILE, archive)

    @property
    def is_kept(self) -> bool:
        """Whether the chat's own folder is there, which its first check-in or its first queued item makes."""
        return self._folder.is_dir()

    @property
    @data_field
    def chat(self) -> str:
        """The id of the chat whose queue this is."""
        return self._chat

    @property
    def prompts(self) -> list[Item]:
        """Every item queued, first to be done first, its own and its bots' alike, as the queue's file lists them. A file
        whose items are not cards that each have a text and an id of their own is refused."""
        cards = _checked_cards(self._file.read().get("prompts", []), self._misshapen)
        return [Item(card, self) for card in cards]

    @property
    def items(self) -> list[Item]:
        """Its own items, given to no bot, in queue order: the items the main chat works when sub-agent mode is off."""
        return [item for item in self.prompts if not item.robot]

    @property
    def bots(self) -> list[Bot]:
        """Its bots, in the order their first item stands, then the bots that have only a theme or a kind."""
        named = [*(item.robot for item in self.prompts if item.robot), *self.themes, *self.kinds]
        spelled = {name.casefold(): name for name in reversed(named)}
        return [Bot(self, spelled[key]) for key in dict.fromkeys(name.casefold() for name in named)]

    @property
    @data_field(key="prompts")
    def answered_prompts(self) -> list[Item | DonePromptBrief]:
        """The items the queue's answer brings, in the queue's order: every item still open in full, and only the latest
        done items, each in brief, so the answer stays short whatever history the queue holds."""
        return self._answered(self.prompts)

    @property
    @data_field
    def done_left_out(self) -> int:
        """How many done items the answer leaves out: the older ones, past the latest it brings."""
        return max(0, sum(prompt.is_done for prompt in self.prompts) - DONE_PROMPTS_ANSWERED)

    @property
    @data_field
    def is_on(self) -> bool:
        """Whether the person switched the queue on for this chat. A chat's queue is off until switched on, so its
        messages, hand-outs and bots stay out of the way of a chat that does not use it; the queue's file keeps the
        choice, so the chat finds it as it left it."""
        return self._file.read().get(_IS_ON, False) is True

    @property
    @data_field
    def is_message_note_due(self) -> bool:
        """Whether a message the person sends in the chat is noted with the queue's rules and goals: the queue is on, with
        or without a card, since the first goal is planned by the same rules as every later one. A chat that handed its
        queue off has it off, so its messages go out with no note."""
        return self._file.read().get(_IS_ON, False) is True

    @property
    @data_field
    def handed_off_cards(self) -> list[str]:
        """The ids of the cards the chat's latest handoff took off this queue, so the band tells each robot still
        working one that its card went with the handoff; none before the chat hands its queue off."""
        return list(self._file.read().get(_HANDED_OFF, {}).get("cards", []))

    @property
    @data_field
    def is_sub_agent_mode(self) -> bool:
        """Whether the person has the queue's work shared among robots, sub-agents that run side by side. The queue's
        file keeps the choice beside whether the queue is on, so a plugin reload, a chat restart or switching the queue
        on finds it as the person left it; a chat that never chose has it on."""
        return self._file.read().get(_IS_SUB_AGENT_MODE, True) is not False

    @property
    @data_field
    def themes(self) -> dict[str, str]:
        """Each bot's theme, its purpose or topic in one sentence, by the bot's name as the queue spells it: the band
        shows it beside a bot whose items are closed. A bot nobody gave a theme has none."""
        return dict(self._file.read().get(_THEMES, {}))

    @property
    @data_field
    def kinds(self) -> dict[str, str]:
        """Each bot's kind, strategic or tactical, by the bot's name as the queue spells it: the band draws a strategic
        robot with its own detailed robots and the rest with the plain ones. A bot nobody gave a kind has none."""
        return dict(self._file.read().get(_KINDS, {}))

    @property
    @data_field
    def paused_robots(self) -> list[str]:
        """The bots the person paused, by their names as the queue spells them: the band shows each paused, checks on
        none of them, and hand_out hands them no card."""
        return list(self._file.read().get(_PAUSED_ROBOTS, []))

    @property
    @data_field
    def is_session_per_robot(self) -> bool:
        """Whether each robot works in a session of its own, a ticket's worktree and branch, rather than the lead's
        checkout: a robot with no session is then not started. Off for a chat that never chose."""
        return self._file.read().get(_IS_SESSION_PER_ROBOT, False) is True

    @property
    @data_field
    def robot_close_choices(self) -> list[str]:
        """What a robot does with its session's work as it closes it, in the close dialog's words (handoff, commit,
        push, merge, delete_branch, delete_worktree), chosen once as session per robot is switched on and kept for every
        robot; only delete_worktree until chosen, so a closed session's branch keeps its work."""
        return list(self._file.read().get(_ROBOT_CLOSE_CHOICES, ROBOT_CLOSE_DEFAULT))

    @property
    @data_field
    def robot_sessions(self) -> dict[str, RobotSession]:
        """Each robot's session by the robot's name as the queue spells it; a robot with none is left out."""
        return {robot: RobotSession(**kept) for robot, kept in self._file.read().get(_ROBOT_SESSIONS, {}).items()}

    @property
    @data_field
    def closing_sessions(self) -> list[ClosingSession]:
        """Each robot whose session is done (Bot.is_session_done), with its session and the close choices for robots,
        which the queue band closes through ticket.close, asking nothing, then takes off the robot."""
        leaving = self.robot_close_choices
        return [ClosingSession(robot=bot.name, session=bot.session["session"], leaving=leaving) for bot in self.bots if bot.session is not None and bot.is_session_done]

    @property
    @data_field(reference=True)
    def next(self) -> Item | None:
        """The item to do next, where the queue's pointer stands: the first that waits, neither done nor asking a
        decision of the person; none when no item waits."""
        return next((prompt for prompt in self.prompts if prompt.is_to_do), None)

    @property
    @data_field
    def waiting_decisions(self) -> list[WaitingDecision]:
        """Every decision waiting on the person, in queue order, so the band lists them in one place: each human step not
        ticked on an open item, and each open item asking a decision that has no such step, each with its question."""
        return [decision for prompt in self.prompts for decision in prompt.waiting_decisions]

    @property
    @data_field
    def robots_asking(self) -> dict[str, str]:
        """What each bot waits on the person for, by the bot's name as the queue spells it: "decision required" or
        "please review", which the band shows on a collapsed robot's line in place of its count, so the person sees
        which robot needs them; a bot waiting on the person for nothing is left out."""
        asking = {bot.name: bot.asks_person for bot in self.bots}
        return {name: ask for name, ask in asking.items() if ask}

    def item(self, item: str) -> Item:
        """The item whose id is item, refused with *PromptNotQueued* when the queue holds none. A card the chat's
        latest handoff took is the card in the queue that handoff kept beside it, so a robot still working it writes
        where it stopped there and the chat that takes the handoff up reads it; once that file is gone, the card is
        refused with *PromptHandedOff*."""
        held = self.prompts
        handed = None if any(prompt.id == item for prompt in held) else self._handed_off_queue(item)
        return handed.item(item) if handed is not None else self._found(held, item)

    def _handed_off_queue(self, item: str) -> Queue | None:
        """The queue the chat's latest handoff kept beside it, when that handoff took the card whose id is item and its
        file is still there; none otherwise."""
        handed_off = self._file.read().get(_HANDED_OFF, {})
        kept = Path(handed_off.get("file", ""))
        if item not in handed_off.get("cards", []) or not handed_off.get("file") or not JsonFile(kept).exists():
            return None
        return Queue(self._chat, kept, self._archive_folder, handed_off["handoff"])

    def keep_robot_run(self, robot: str, card: str, tokens: int, seconds: int, agent: str = "") -> dict:
        """One line beside the queue for a run of robot on the card whose id is card, with its outcome; a card that went
        with a handoff ended handed off. In a session, the run read from the transcript of robot's sub-agent agent is
        recorded in the session's run log too. Answers only that it worked."""
        outcome = self._run_outcome(card)
        run = {"robot": robot, "card": card, "tokens": tokens, "seconds": seconds, "outcome": outcome, "at": datetime.now(timezone.utc).isoformat()}
        self._folder.mkdir(parents=True, exist_ok=True)
        with (self._folder / ROBOT_RUNS_FILE).open("a", encoding="utf-8") as runs:
            runs.write(json.dumps(run) + "\n")
        self._record_robot_run(robot, card, agent, QUEUE_OUTCOMES[outcome])
        return _ok()

    @mcp
    @agent_tool
    def record_lead_run(self) -> dict:
        """Record the lead's turn that just ended as a run, which the queue mod sends each time this chat ends a turn: read from the chat's transcript, from the message that started the turn, it is kept in the session's queue archive (runs.jsonl) with its digest and why it stopped, on the cards its queue calls named, or, for a turn that worked without a queue call, on the lead's cards under way. The turn before is recorded again too, read whole, since its last lines may have been written after its own turn's end read it. A turn that named no card and worked on none, a chat in no session, or a turn's end while another reads the transcript records nothing; the next turn's end records what it left. Answers only that it worked."""
        log = self._run_log
        transcript = self._transcripts.of_lead(self._chat) if log is not None else None
        runs = log.runs_since_recorded_of(transcript) if log is not None and transcript is not None else []
        for run in runs:
            cards = sorted(run.cards_called) or log.cards_of(run.run_id) or (self._lead_cards_under_way if run is runs[-1] and run.digest.tool_calls else [])
            if cards:
                log.recorded(run.record(LEAD_ROBOT, cards, log.session, log.commits_since(run.started), run.why_stopped("lead", "", "")))
        return _ok()

    @property
    def _lead_cards_under_way(self) -> list[str]:
        """The ids of the lead's own cards with a step under way, the cards a lead turn that called no queue tool works."""
        return sorted(item.id for item in self.bot(LEAD_ROBOT).items if item.is_under_way)

    def happened(self, event: QueueEvent) -> None:
        """Keep event in the session's run log; a chat in no session keeps none, since nothing of CDD's is written
        under Claude Code's folder."""
        if self._run_log is not None:
            self._run_log.happened(event)

    @property
    def _run_log(self) -> RunLog | None:
        """The run log beside the session's card archives; none for a chat in no session or a handoff's kept queue."""
        return RunLog(self._archive_folder) if self._session_folder is not None else None

    def _record_robot_run(self, robot: str, card: str, agent: str, outcome: str) -> None:
        """Record the last run of robot's sub-agent agent on card, from its transcript, stopped as outcome says."""
        log = self._run_log
        transcript = self._transcripts.of_robot(self._chat, agent) if log is not None else None
        run = log.last_run_of(transcript) if log is not None and transcript is not None else None
        if log is None or run is None:
            return
        cards = sorted({card, *run.cards_called})
        log.recorded(run.record(robot, cards, log.session, log.commits_since(run.started), run.why_stopped(run.kind_for(robot), outcome, "queue")))

    @mcp
    @agent_tool
    def robot_runs(self) -> dict:
        """Answer each robot's runs on this chat's queue added up, so the pool's cost and failures can be seen: for each robot, in the order it first ran, how many runs, their tokens and seconds, and how many ended each way (done, waiting on the person, waiting on another chat, stopped with the card not done, handed off). No robot has run: an empty list."""
        totals: dict[str, dict] = {}
        for run in self._kept_robot_runs():
            total = totals.setdefault(run["robot"], {"robot": run["robot"], "runs": 0, "tokens": 0, "seconds": 0, "outcomes": {}})
            total["runs"] += 1
            total["tokens"] += run["tokens"]
            total["seconds"] += run["seconds"]
            total["outcomes"][run["outcome"]] = total["outcomes"].get(run["outcome"], 0) + 1
        return {"robots": list(totals.values())}

    def _run_outcome(self, card: str) -> str:
        """How a robot's run on the card whose id is card ended, read from the card as it stands, or handed off."""
        if card in self.handed_off_cards and not any(prompt.id == card for prompt in self.prompts):
            return HANDED_OFF_OUTCOME
        return self.item(card).run_outcome

    def _kept_robot_runs(self) -> list[dict]:
        kept = self._folder / ROBOT_RUNS_FILE
        if not kept.is_file():
            return []
        try:
            return [json.loads(line) for line in kept.read_text(encoding="utf-8").splitlines() if line.strip()]
        except json.JSONDecodeError as unreadable:
            raise RobotRunsUnreadable(kept, unreadable) from unreadable

    def bot(self, bot: str) -> Bot:
        """The bot named bot, as the queue first spelled it, matched with no regard to case or outer spaces."""
        return Bot(self, self._robot_as_spelled(bot))

    @mcp
    @agent_tool
    def show(self) -> str:
        """Answer this chat's prompt queue in brief, to check it: whether it and sub-agent mode are on, how many items are done and the item to do next; then one line for each open item, first to be done first, its id, its bot and the start of its text, with its steps only while one is under way. Done items are counted, not listed."""
        prompts = self.prompts
        waiting = self.next
        done = sum(prompt.is_done for prompt in prompts)
        head = f"queue {'on' if self.is_on else 'off'}, sub-agent mode {'on' if self.is_sub_agent_mode else 'off'}, {done} done, next {f'[{waiting.id}]' if waiting else 'none'}"
        return "\n".join([head, *(line for prompt in prompts if not prompt.is_done for line in prompt.brief)])

    @mcp
    @agent_tool
    def show_whole(self) -> Queue:
        """Answer this chat's whole prompt queue: every item, first to be done first, each with its bot and steps, the bots' themes, whether the queue and sub-agent mode are on, and the item to do next. To check the queue, call queue.show."""
        return self

    @mcp
    @agent_tool
    def show_segment(self, number: int) -> QueueSegment:
        """Answer segment number, from 1, of this chat's whole prompt queue as queue.show_whole answers it, cut by size, for the queue band: Claude Code does not pass on a longer answer whole. The texts of segments 1 to count of one version, joined in order, are the queue as JSON; a segment of another version is of a queue changed since, so read again from segment 1. To check the queue, call queue.show."""
        whole = WHOLE_ANSWERS.of(self)
        start = (number - 1) * SEGMENT_CHARACTERS
        return {
            "number": number,
            "count": -(-len(whole.text) // SEGMENT_CHARACTERS),
            "version": whole.version,
            "text": whole.text[start:start + SEGMENT_CHARACTERS],
        }

    @mcp
    @command(name="display-queue")
    @agent_tool
    def display(self) -> dict:
        """Show the person this chat's prompt queue as a page they can open on any device: each robot with its cards, each card with its steps, and every decision waiting on them with its question. Writes the page beside the queue's file and answers its path; show that page to the person, in the Claude desktop app by sending it with SendUserFile, display render. Each button on the page copies the CDD tool call it stands for, such as item-step.done {"item": "…", "step": 4}, which the person pastes into the chat: run that tool with those arguments. The answer button copies the words the person typed beside it, and with none typed asks for them and copies nothing. A pasted answer {"item", "step", "answer"} is the person's answer to the decision on that item's step, or on the whole item when it names no step: run item.answer with them, which keeps it on the card and takes the decision off the decisions waiting, then send it to the card's robot, or act on it for your own card. Then display the queue again, so the page shows the change."""
        data = data_of(self)
        data["prompts"] = [data_of(prompt) for prompt in self._answered(self.prompts, keeping=self._items_waited_on)]
        page = QueuePage(data).write(self._folder)
        return _ok(path=str(page))

    @property
    def file_version(self) -> tuple[int, ...] | None:
        """What changes whenever the queue's file is written (*JsonFile.version*): every answer of the queue is read
        from that file alone, so an answer made for one version answers every call until the file changes."""
        return self._file.version

    @property
    def file_path(self) -> Path:
        return self._file.path

    @property
    def _items_waited_on(self) -> set[str]:
        """The items a decision waits on the person for, which the page looks up to draw the decision."""
        return {decision["item"] for decision in self.waiting_decisions}

    @mcp
    @agent_tool
    def new_item(self, text: str, title: str, steps: list[str | NewStep] | None = None, about: str = "") -> dict:
        """Queue text as a new item at the bottom of this chat's prompt queue, to be done after every item already on it, with title, a real title you write, a short statement of its goal in plain words that the band shows with the text folded under it, never the text's first sentence cut short (a card given none is refused, naming its text), and with steps, when given, as its planned steps, in order, each not started, each its words or its words with its direction ({"text": ..., "direction": {"practices": [...], "fidelities": [...], "formats": [...], "actions": [...]}}), the CDD guidance the step uses, which every step of practice work is given: plan an item's major steps as you queue it, five at most, so the queue shows its work from the start. A direction naming guidance CDD does not have is refused, naming what CDD has, and nothing is queued. A slash command queued runs as that command. Text that is only spaces is refused. Size each item at about an hour of work that ends in one piece of feedback the person reviews, cut along what the practice in use shows for review (one fidelity's output for one part of the map, its validate result, its drawing): work of days is several items, work of minutes goes on the item beside it. about is for two cards alone: slow-calls for the one open card about calls that take 10 seconds or more, and server-memory for the one about a cdd server with no memory left, by which the server's watch finds that card and adds each cause to it (item.set_about marks one already queued); anything else is refused. Name the card's strategy on a line of its own in its text, starting Strategy: <name>, such as Strategy: bug-fix (the words inside a sentence name none), and read it with queue-planning.strategy(name, chat) before you cut its cards: the answer's strategy holds that strategy's Cards and Rules once, when this chat does not hold it in hand, having neither read it nor been given it since the chat started and since the strategy's file last changed, and later names it and its file alone, lists the open cards of it the same robot already holds when the strategy asks what to do before a second card (bug-fix asks you to group the defects into themes and find each cause first), and tells a card naming no strategy CDD keeps to name one. Answers that it worked, with the new item's id and strategy, what the lead is told of its strategy. To queue items for a bot, create the bot with all its items in one bot.new call."""
        if not persons_words(text):
            raise ItemTextEmpty(self._chat)
        made = Item.new(text, steps, title=title, about=about)
        with self._file.held():
            said = self._cut([made])
        return _ok(id=made.id, strategy=said)

    @mcp
    @agent_tool
    def ask_full_run(self, tiers: list[str]) -> dict:
        """The person's request from the queue band for a full run before every robot is done: queue a card on the bot lead, the lead's own card it takes at its next hand-out, asking for the whole of each tier in tiers (unit, heavy, e2e), run once in that order, then fixing what they find. A request naming none of those tiers is refused. Answers only that it worked, with the new card's id."""
        asked = [tier for tier in FULL_RUN_TIERS if tier in tiers]
        if not asked:
            raise FullRunTiersUnknown(tiers)
        named = asked[0] if len(asked) == 1 else f"{', '.join(asked[:-1])} and {asked[-1]}"
        tier_word = 'tier' if len(asked) == 1 else 'tiers'
        made = Item.new(f"Full run, asked by the person: run the whole {named} {tier_word} once, then fix what they find", robot=LEAD_ROBOT, title=f"Run the whole {named} {tier_word} and fix what fails")
        with self._file.held():
            self._keep([*self.prompts, made])
        return _ok(id=made.id)

    def new_bot(self, name: str, theme: str, items: list[NewItem], kind: str = "") -> dict:
        """The bot named name, with its theme, its kind and its items, each with its steps, queued at the bottom in one
        change; a bot already on the queue gets the items after its own and keeps its theme and kind when they are
        empty. A kind that is neither strategic nor tactical is refused before anything is queued. Answers only that it
        worked, with the ids of the new items."""
        if not name.strip():
            raise RobotNotNamed(name, theme)
        _checked_kind(name, kind)
        with self._file.held():
            named = self._robot_as_spelled(name)
            made = [Item.new(item.get("text", ""), item.get("steps"), named, item.get("title", ""), item.get("about", "")) for item in items if persons_words(item.get("text", ""))]
            said = self._cut(made)
            if " ".join(theme.split()):
                self._keep_theme(named, theme)
            if kind.strip():
                self._keep_kind(named, kind)
        return _ok(ids=[item.id for item in made], strategy=said)

    def _cut(self, made: list[Item]) -> str:
        """Keep the cards made at the bottom of the queue, and answer what the lead is told of their strategies
        (*StrategyInHand*), each strategy's Cards and Rules given once while this chat holds it in hand. Its caller holds
        the queue's file."""
        queued = [*self.prompts, *made]
        said = StrategyInHand(StrategyReadings.of_chat(self._chat)).said_of(made, queued)
        self._keep(queued)
        return said

    @mcp
    @agent_tool
    def chat_started(self) -> dict:
        """The queue band at this chat's start, after a restart, a plugin reload or an /mcp reconnect, never the agent's: the chat holds no strategy in hand any more, so the next card of each strategy it cuts with queue.new_item or bot.new brings that strategy's Cards and Rules again. Answers only that it worked."""
        StrategyReadings.of_chat(self._chat).forget()
        return _ok()

    @mcp
    @agent_tool
    def keep_latest(self) -> Path | None:
        """Save the whole queue, as its file holds it, in the work folder of the session the chat works in, as
        latest-prompt-queue.json, and answer that file: a new chat on the session builds the same queue with
        queue.load_from_file, with no handoff written first. The file holds the queue of the chat that last finished an
        item there. A queue in no session saves nothing, since its own file in the chat's folder is that copy already,
        and neither does the queue a handoff kept, which is not a chat's own."""
        if self._session_folder is None:
            return None
        saved = self._session_folder / LATEST_QUEUE_FILE
        saved.parent.mkdir(parents=True, exist_ok=True)
        JsonFile(saved).write(self._file.read())
        return saved

    def save_to_file(self, path: str) -> dict:
        """Save this chat's whole prompt queue, as its file holds it, to the file at path, whole path from the drive, in one call: every item with its bot, steps and states, the bots' themes and whether it is on. queue.load_from_file builds the queue again from it. The queue a handoff kept beside it (handoff-{timestamp}.prompt-queue.json) is never saved over: session.write_handoff alone writes it, with the cards it handed off, and a save there is refused. Answers only that it worked."""
        saved = Path(path)
        handoff = _handoff_keeping(saved)
        if handoff:
            raise SavedOverHandoffQueue(saved, handoff)
        JsonFile(saved).write(self._file.read())
        return _ok()

    @mcp
    @agent_tool
    def load_from_file(self, path: str) -> dict:
        """Build this chat's whole prompt queue in one call from the file at path, whole path from the drive: a file queue.save_to_file, queue.clear or a handoff wrote, or a queue archive copy of items taken off a queue. Its items, their bots, steps and states, and its bots' themes replace the queue's; whether the queue is on is kept unless the file says. A copy of the queue it replaces is kept in the chat's queue archive first. Each card it loads that a handoff of this chat took is this chat's card again, so it comes off the cards handed off and no robot working it is told to stop. A file that is not there, or that holds no queue, is refused and nothing changes. Answers only that it worked."""
        loaded = self._saved_queue(Path(path))
        with self._file.held():
            self._copy_whole_file()
            held = self._file.read()
            self._file.write({**_without_handed_off(held, loaded["prompts"]), **loaded})
        return _ok()

    def keep_with_handoff(self, handoff: Handoff) -> Path | None:
        """Save this queue whole beside handoff, as queue.save_to_file saves it, in the file whose name is the
        handoff's with HANDOFF_QUEUE_SUFFIX, so the chat that next opens the handoff's session takes it up exactly; a
        queue holding no card saves nothing. Once saved, this queue stops, so only the chat that takes the handoff up
        works the cards: one copy of the whole file goes into the queue archive, every card and theme comes off, their
        attached files left for the next chat to read, and the queue is switched off. The handoff counts as taken up on
        this queue, so the chat that wrote it is never given its own queue back. Answers the saved file; none when
        nothing was saved."""
        with self._file.held():
            held = self._file.read()
            if not held.get("prompts"):
                return None
            saved = _queue_kept_with(handoff)
            JsonFile(saved).write(held)
            self._stop_handed_off(held, handoff, saved)
        return saved

    def _stop_handed_off(self, held: dict, handoff: Handoff, saved: Path) -> None:
        """Archive the whole queue held, take every card and theme off it, keeping their files, and switch it off,
        counting handoff taken up and keeping which cards it took and saved, the file that keeps them beside it, so a
        call on one changes it there; the caller holds the queue's file. The one copy of the whole file is the archive:
        queue.load_from_file builds the queue again from it, cards, themes and all."""
        self._copy_whole_file()
        taken_up = held.get(_QUEUED_SOURCES, [])
        handed_off = {"handoff": handoff.name, "file": str(saved), "cards": [card["id"] for card in held["prompts"]]}
        self._file.write({**held, "prompts": [], _THEMES: {}, _KINDS: {}, _IS_ON: False, _HANDED_OFF: handed_off, _QUEUED_SOURCES: [*dict.fromkeys([*taken_up, handoff.name])]})

    def take_up_handoff(self, handoff: Handoff) -> int:
        """Build this queue again from the queue handoff kept beside it (keep_with_handoff), once, when that queue holds
        a card not done: its items, their bots, steps and states, its bots' themes and whether it is on replace this
        queue's, a copy of the queue replaced kept in the chat's queue archive first. A handoff that kept no queue, one
        whose cards are all done, or one this chat took up already, loads nothing. Answers how many cards not done it
        loaded; 0 when it loaded none."""
        saved = _queue_kept_with(handoff)
        if not JsonFile(saved).exists():
            return 0
        loaded = self._saved_queue(saved)
        still_to_do = [card for card in loaded["prompts"] if not Item(card, self).is_done]
        with self._file.held():
            held = self._file.read()
            if not still_to_do or handoff.name in held.get(_QUEUED_SOURCES, []):
                return 0
            self._copy_whole_file()
            self._file.write({**held, **loaded, _QUEUED_SOURCES: [*held.get(_QUEUED_SOURCES, []), handoff.name]})
        return len(still_to_do)

    @mcp
    @agent_tool
    def switch_on(self) -> dict:
        """Switch this chat's prompt queue on: its mod notes the queue beside each message the person sends, plays the queue and hands work to its bots. Answers only that it worked."""
        return self._switched(True)

    @mcp
    @agent_tool
    def switch_off(self) -> dict:
        """Switch this chat's prompt queue off: its mod leaves the chat's messages alone and plays and hands out nothing, keeping every item queued until it is switched on again. Answers only that it worked."""
        return self._switched(False)

    @mcp
    @agent_tool
    def switch_sub_agent_mode_on(self) -> dict:
        """Switch sub-agent mode on for this chat: its mod hands the queue's work to robots, sub-agents that run side by side, and notes the robot rules beside the person's messages. Answers only that it worked."""
        return self._kept(_IS_SUB_AGENT_MODE, True)

    @mcp
    @agent_tool
    def switch_sub_agent_mode_off(self) -> dict:
        """Switch sub-agent mode off for this chat: the chat works the queue itself, and every card keeps its robot, so switching it on again finds the robots as they were. Answers only that it worked."""
        return self._kept(_IS_SUB_AGENT_MODE, False)

    @mcp
    @agent_tool
    def close_choices_of_robots(self) -> RobotCloseChoices:
        """Answer what the chat bar's close choices offer as the person switches session per robot on, shaped as ticket.close_choices answers them: choices, every step of closing a ticket's session (handoff, commit, push, merge, delete_branch, delete_worktree), and chosen, the queue's close choices for robots, only delete_worktree until the person chose. Changes nothing."""
        return RobotCloseChoices(choices=list(LEAVE_STEPS), chosen=self.robot_close_choices)

    @mcp
    @agent_tool
    def switch_session_per_robot_on(self, close_choices: list[str]) -> dict:
        """Switch session per robot on for this chat, from the chat bar's close choices: each robot works in a session of its own, a ticket's worktree and branch, and is not started until it has one; close_choices, the steps the person chose there (handoff, commit, push, merge, delete_branch, delete_worktree), is what every robot does with its session's work as it closes it once its last card is done and reviewed. A step closing a ticket does not take is refused with UnknownLeavingStepError, and nothing is kept. Answers only that it worked."""
        Leaving(close_choices)
        with self._file.held():
            self._file.write({**self._file.read(), _IS_SESSION_PER_ROBOT: True, _ROBOT_CLOSE_CHOICES: [step for step in LEAVE_STEPS if step in close_choices]})
        return _ok()

    @mcp
    @agent_tool
    def switch_session_per_robot_off(self) -> dict:
        """Switch session per robot off for this chat: robots work in the lead's checkout again, and every robot keeps its session and the close choices, so switching it on again finds them as they were. Answers only that it worked."""
        return self._kept(_IS_SESSION_PER_ROBOT, False)

    def open_robot_session(self, robot: str, session: RobotSession) -> dict:
        """Make session the session of the bot named robot, in place of any it had; a bot with no name is refused."""
        if not robot.strip():
            raise RobotNotNamed(robot, session["session"])
        with self._file.held():
            self._keep_robot_session(self._robot_as_spelled(robot), session)
        return _ok()

    def leave_robot_session(self, robot: str) -> dict:
        """The bot named robot has no session."""
        with self._file.held():
            self._keep_robot_session(robot, None)
        return _ok()

    def _keep_robot_session(self, robot: str, session: RobotSession | None) -> None:
        """Keep session as robot's, or take robot's off for none, beside the other robots' sessions. Its caller holds
        the queue's file."""
        sessions = {held: kept for held, kept in self.robot_sessions.items() if held.casefold() != robot.casefold()}
        self._file.write({**self._file.read(), _ROBOT_SESSIONS: {**sessions, **({robot: session} if session is not None else {})}})

    @mcp
    @agent_tool
    def flush(self) -> dict:
        """Take the done items off the queue, keeping a copy of them in the chat's queue archive and deleting the files attached to them, and leave the work still to do, every done item whose reviewer's [review summary] still waits on the person's tick, and every bot's theme. With no item done, nothing is taken off: every open item stays, so a flush never takes off work a bot may be doing. Answers only that it worked."""
        return self.take_off_items(lambda item: item.is_finished)

    @mcp
    @agent_tool
    def accept_reviews(self) -> dict:
        """The person's Accept all at the top of the queue band, never the agent's: approve every review waiting on the person on every card, each [human review] or [review summary] step reached, as an approving item.answer does, recorded as "Accepted" with today's date, so each card goes on to its next step. A card asking a decision itself ([decision required]) still waits for the person's answer. Answers how many reviews it accepted, and each decision it left on those cards with why: a review whose earlier work is not done, one on a card marked done, or a question the card asks itself. Tell the person each one left on a card marked done, since nothing else shows it to them."""
        return self.accept_reviews_of(lambda item: True)

    def accept_reviews_of(self, picked: Callable[[Item], bool]) -> dict:
        """Approve every review waiting on the cards picked chooses, holding the queue's file from its read to its write,
        and answer how many it approved and each decision it left on those cards, with why."""
        on = datetime.now().date().isoformat()
        with self._file.held():
            held = self.prompts
            accepted = sum(item._accept_reviews(on) for item in held if picked(item))
            self._keep(held)
        return _ok(accepted=accepted, left=[left for item in held if picked(item) for left in item.decisions_left])

    def take_off_items(self, taken: Callable[[Item], bool]) -> dict:
        """Take the items taken picks off the queue into its archive, deleting their files, holding the queue's file from
        its read to its write; the rest stay in their order."""
        with self._file.held():
            held = self.prompts
            self._take_off([item for item in held if taken(item)])
            self._keep([item for item in held if not taken(item)])
        return _ok()

    @mcp
    @agent_tool
    def clear(self) -> dict:
        """For the lead only, never a person's button: archive the whole queue and empty it in one call, open items too. To take off only the finished items, call queue.flush. A copy of the whole queue file as it stands is kept in the chat's queue archive, named prompt-queue and the time, such as prompt-queue-20261124T044511Z.json, which queue.load_from_file builds the queue again from; then every item comes off, with a copy of each in the archive and the files attached to it deleted, and every bot's theme with them. Whether the queue is on is kept. Answers only that it worked."""
        with self._file.held():
            self._copy_whole_file()
            self._take_off(self.prompts)
            self._file.write({**self._file.read(), "prompts": [], _THEMES: {}, _KINDS: {}, _PAUSED_ROBOTS: []})
        return _ok()

    @mcp
    @agent_tool
    def hand_off(self) -> str:
        """Hand this chat's queue off with its session's handoff: keep a copy of the whole queue file as it stands in the queue archive of the session the call works in, taking no item off, and answer the handoff's Prompt Queue section. The section names the copy, which the next chat builds the queue again from with queue.load_from_file in one call, then gives each bot a part of its own, with its theme and each of its items: its place in the queue, its whole text, whether it is done, where it stands down to the step being worked, and each step in its state; items given to no bot are the main chat's part. Paste the section into the handoff whole."""
        with self._file.held():
            copy = self._copy_whole_file()
            held = self.prompts
            themes = {robot.casefold(): theme for robot, theme in self.themes.items()}
        places = {card.id: place for place, card in enumerate(held, start=1)}
        robots = list(dict.fromkeys(card.robot for card in held))
        parts = [self._robot_part(robot, themes.get(robot.casefold(), ""), [(places[card.id], card) for card in held if card.robot == robot]) for robot in robots]
        return _HANDOFF_SECTION.format(copy=copy, robots=len([robot for robot in robots if robot])) + "\n\n".join(parts) + "\n"

    @mcp
    @agent_tool
    def send_to_chat(self, items: list[str], to_chat: str) -> dict:
        """Send the items whose ids are items, done or not, to the chat whose id is to_chat, one picked from chat.every, as one message it submits: each item's text, bot and the bot's theme, whether it is done, its steps and their states, and its files, with word to file them on its own prompt queue, each bot with its items in one bot.new call. The sent items then leave this queue, a copy of them kept in the chat's queue archive; their files stay where they are, for the other chat to read. An item the queue does not hold, no item at all, this chat itself, or a chat not connected is refused, and nothing is sent or taken off. Answers only that it worked."""
        with self._file.held():
            held = self.prompts
            sent = self._to_send(held, items, to_chat)
            message = self._sent_cards_message(sent)
            archived = self._archive(sent)
            self._keep([item for item in held if item not in sent])
            try:
                Chat(_chat_folder(to_chat)).send("submit", message)
            except (ChatNotConnectedError, OSError):
                self._undo_send(held, archived)
                raise
        return _ok()

    @mcp
    @agent_tool
    def hand_out(self, handed: dict[str, str]) -> dict:
        """Answer what the lead hands out next in sub-agent mode, where every card belongs to a bot. handed is the card each robot was last handed, its id by the robot's name. While any open card is on no bot, unassigned lists each, id and text, and no card is handed out: the lead gives each one a bot by its code area first. Otherwise cards lists the bots to send work to, in queue order, each with its card to work (its first card that waits to be done: never a done card, one waiting on the person, or one waiting on another chat), the strategy its text names with the whole path of its file (strategy and strategy_file, empty when it names none CDD keeps), which the robot reads before its first step, or, for a name no strategy file has, such as bugfix, strategy_not_found saying so and naming the strategies CDD keeps, and the bot's other cards to work (other_cards, each id and title, leaving out those done, waiting on the person or waiting on another chat), which it reads for a cause they share before the first, at most 6 robots running at once: working lists the bots still working the card they were handed, which count against the 6 and are handed nothing. A bot with no card waiting is not started. A card given to the bot lead is the lead's own small card: lead names the lead's first such card that waits, id and text, which no robot is handed, and none while it has none. The lead is handed its card once, as a robot is: while handed names that card for lead and it is still the lead's card to work, lead is none and working names lead, which counts against none of the 6. With session per robot on, a bot with a card waiting but no session is not started: without_session lists it, and each card handed carries its bot's session, session_file, branch and worktree, the folder its sub-agent starts and works in. A bot the person paused is handed nothing and counts against none of the 6, its cards left where they stand: paused lists it. Changes nothing."""
        lead = Bot(self, LEAD_ROBOT)
        bots = [bot for bot in self.bots if not bot.is_lead]
        unassigned = [{"id": item.id, "text": item.text} for item in self.items if not item.is_done]
        handed_to = {robot.casefold(): card for robot, card in handed.items()}
        paused = [bot for bot in bots if bot.is_paused]
        working = [bot for bot in bots if bot not in paused and bot.is_working(handed_to.get(bot.name.casefold(), ""))]
        waiting = [bot for bot in bots if bot not in paused and bot not in working and bot.next_item is not None]
        without_session = [bot for bot in waiting if self.is_session_per_robot and bot.session is None]
        free = [bot for bot in waiting if bot not in without_session]
        room = 0 if unassigned else max(0, MOST_ROBOTS_AT_ONCE - len(working))
        cards = [{"bot": bot.name, "id": bot.next_item.id, "text": bot.next_item.text, **self._strategy_handed(bot), **self._session_handed(bot)} for bot in free[:room]]
        is_lead_working = lead.is_working(handed_to.get(LEAD_ROBOT, ""))
        return {"unassigned": unassigned, "working": [bot.name for bot in working] + ([lead.name] if is_lead_working else []), "cards": cards, "lead": self._lead_card(lead, is_lead_working), "without_session": [bot.name for bot in without_session], "paused": [bot.name for bot in paused]}

    def _strategy_handed(self, bot: Bot) -> dict:
        """What a card handed to bot carries of its strategy: the strategy its text names and the whole path of its
        file, both empty when it names none CDD keeps; what the robot is told of a name no strategy file has; and bot's
        other cards to work, each id and title, which the robot reads for a cause they share before it starts the first.
        A card waiting on the person or another chat is no card to work, so it is left out."""
        card = bot.next_item
        found = CardStrategy(card.text, Strategies())
        others = [{"id": item.id, "title": item.title} for item in bot.items if item.id != card.id and item.is_to_do]
        return {"strategy": found.name, "strategy_file": found.file, "strategy_not_found": found.not_found, "other_cards": others}

    def _session_handed(self, bot: Bot) -> RobotSession | dict:
        """The session a card handed to bot carries, with session per robot on: its robot's session, branch and
        worktree, the folder its sub-agent starts in; nothing while session per robot is off."""
        return bot.session if self.is_session_per_robot and bot.session is not None else {}

    def _lead_card(self, lead: Bot, is_working: bool) -> dict | None:
        card = None if is_working else lead.next_item
        return {"id": card.id, "text": card.text} if card else None

    @mcp
    @agent_tool
    def is_only_talk(self, message: str) -> dict[str, bool]:
        """Answer whether message, one the person sent straight to the chat, is only talk: an answer, an acknowledgement, only marks, or a short question that asks for no work. The chat answers talk and queues none of it; a board viewer's state in the message is not the person's words, and a message holding a paste is never only talk."""
        return {"is_only_talk": SentMessage(message).is_only_talk}

    def queue_once(self, source: str, texts: list[str]) -> int:
        """Queue texts, in order, one item each, once for source, such as the steps of a handoff called source: a
        source already queued on this chat queues nothing again. Answers how many it queued."""
        with self._file.held():
            held = self._file.read()
            if source in held.get(_QUEUED_SOURCES, []):
                return 0
            made = [Item.of_persons_words(text) for text in texts if persons_words(text)]
            queued = [*self.prompts, *made]
            self._file.write({**held, "prompts": [prompt.record for prompt in queued], _QUEUED_SOURCES: [*held.get(_QUEUED_SOURCES, []), source]})
            return len(made)

    def change(self, item: str, change: Callable[[Item], None]) -> dict:
        """Make change to the item whose id is item and keep the queue, holding the queue's file from its read to its
        write; an item the queue does not hold is refused, and nothing changes."""
        with self._file.held():
            held = self.prompts
            change(self._found(held, item))
            self._keep(held)
        return _ok(handed_off=self._handed_off_with) if self._handed_off_with else _ok()

    def move_item(self, item: str, to: int) -> dict:
        """Move the item whose id is item to place to, counted from 0 among the items show answers."""
        with self._file.held():
            held = self.prompts
            moving = self._found(held, item)
            rest = [other for other in held if other is not moving]
            answered = [other.id for other in self._answered(rest)]
            before = answered[to] if 0 <= to < len(answered) else ""
            place = next((place for place, other in enumerate(rest) if other.id == before), len(rest)) if to > 0 else 0
            rest.insert(place, moving)
            self._keep(rest)
        return _ok()

    def remove_item(self, item: str) -> dict:
        """Take the item whose id is item off the queue into its archive, deleting its files."""
        with self._file.held():
            held = self.prompts
            removed = self._found(held, item)
            self._take_off([removed])
            self._keep([other for other in held if other is not removed])
        return _ok()

    def answer_item(self, item: str, step: int, answer: PersonsAnswer, on: str) -> dict:
        """Keep the person's answer on the decision waiting at step of the item whose id is item, given on the date on;
        an answer to a human step that neither approves it nor makes one of the choices its question lists opens a card
        for the further work, right after the item and given its robot, referring to the decision. Answers that it
        worked, with the outcome, any card opened, and the words of the choice made."""
        with self._file.held():
            held = self.prompts
            found = self._found(held, item)
            decision = found.decision_at(step)
            choice = answer.choice_among(decision["question"]) if step else ""
            opened = Item.sent_back(decision, answer, found.robot) if step and not answer.is_approval and not choice else None
            outcome = found._answer(step, answer, on, opened.id if opened else "")
            place = held.index(found) + 1
            self._keep([*held[:place], *([opened] if opened else []), *held[place:]])
        if outcome == SENT_BACK:
            self.happened(QueueEvent.now(item, SENT_BACK_EVENT, PERSON, answer.words))
        return _ok(outcome=outcome, **({"id": opened.id} if opened else {}), **({"choice": choice} if choice else {}))

    def split_item(self, item: str) -> dict:
        """Put each interruption the item whose id is item has not done on an item of its own, right after it."""
        with self._file.held():
            held = self.prompts
            goal = self._found(held, item)
            place = held.index(goal) + 1
            self._keep([*held[:place], *goal.split_off(), *held[place:]])
        return _ok()

    def attach_to_item(self, item: str, pasted: PastedFile) -> dict:
        """Save the pasted file beside the item whose id is item, named for the item and its place among the item's
        attachments, and list the file on it."""
        with self._file.held():
            held = self.prompts
            found = self._found(held, item)
            found._attach(pasted.saved_as(self._attachments_folder, f"{item}-{len(found.attachments) + 1}"))
            self._keep(held)
        return _ok()

    def set_theme(self, robot: str, theme: str) -> dict:
        """Give the bot named robot its theme, kept as one line; a theme of only spaces takes it off."""
        if not robot.strip():
            raise RobotNotNamed(robot, theme)
        with self._file.held():
            self._keep_theme(self._robot_as_spelled(robot), theme)
        return _ok()

    def set_kind(self, robot: str, kind: str) -> dict:
        """Give the bot named robot its kind, strategic or tactical; a kind of only spaces takes it off, and any other
        is refused."""
        if not robot.strip():
            raise RobotNotNamed(robot, kind)
        _checked_kind(robot, kind)
        with self._file.held():
            self._keep_kind(self._robot_as_spelled(robot), kind)
        return _ok()

    def rename_bot(self, robot: str, name: str) -> dict:
        """Move every item of the bot named robot, its theme, kind, session and pause, to name; a name of only spaces changes nothing, and a
        name another bot has, or the lead's, is refused."""
        renamed = " ".join(name.split())
        if not renamed:
            return _ok()
        with self._file.held():
            self._refuse_taken_name(robot, renamed)
            theme = self.bot(robot).theme
            kind = self.bot(robot).kind
            held = self.prompts
            for item in held:
                if item.robot.casefold() == robot.casefold():
                    item._assign(renamed)
            themes = self._by_robot_with(self._by_robot_with(self.themes, robot, ""), renamed, theme)
            kinds = self._by_robot_with(self._by_robot_with(self.kinds, robot, ""), renamed, kind)
            paused = [renamed if held_name.casefold() == robot.casefold() else held_name for held_name in self.paused_robots]
            self._keep(held, {_THEMES: themes, _KINDS: kinds, _ROBOT_SESSIONS: self._robot_sessions_renamed(robot, renamed), _PAUSED_ROBOTS: paused})
        return _ok()

    def _robot_sessions_renamed(self, robot: str, name: str) -> dict[str, RobotSession]:
        """Each robot's session, robot's kept under name."""
        return {name if held.casefold() == robot.casefold() else held: kept for held, kept in self.robot_sessions.items()}

    def _refuse_taken_name(self, robot: str, name: str) -> None:
        taken = {item.robot.casefold() for item in self.prompts} | {held.casefold() for held in [*self.themes, *self.kinds]} | {LEAD_ROBOT}
        if name.casefold() != robot.casefold() and name.casefold() in taken:
            raise RobotNameTaken(robot, name)

    def pause_robot(self, robot: str) -> dict:
        """Keep the bot named robot among the paused robots, once, as the queue spells it; a name no item, theme or kind
        has is refused with RobotNotFound, since a pause kept for it would pause a robot created later with that name."""
        with self._file.held():
            spelled = self._robot_as_spelled(robot)
            known = [bot.name for bot in self.bots if not bot.is_lead]
            if spelled.casefold() not in {name.casefold() for name in known}:
                raise RobotNotFound(robot, known)
            self._keep_paused([*self._paused_without(spelled), spelled])
        return _ok()

    def start_robot(self, robot: str) -> dict:
        """Take the bot named robot off the paused robots."""
        with self._file.held():
            self._keep_paused(self._paused_without(robot))
        return _ok()

    def _paused_without(self, robot: str) -> list[str]:
        return [paused for paused in self.paused_robots if paused.casefold() != robot.strip().casefold()]

    def _keep_paused(self, paused: list[str]) -> None:
        """Keep paused as the paused robots. Its caller holds the queue's file."""
        self._file.write({**self._file.read(), _PAUSED_ROBOTS: paused})

    def remove_bot(self, robot: str) -> dict:
        """Give every item of the bot named robot back to no bot and take its theme, kind, session and pause off."""
        with self._file.held():
            held = self.prompts
            for item in held:
                if item.robot.casefold() == robot.casefold():
                    item._assign("")
            self._keep(held)
            self._keep_theme(robot, "")
            self._keep_kind(robot, "")
            self._keep_robot_session(robot, None)
            self._keep_paused(self._paused_without(robot))
        return _ok()

    def _keep_theme(self, robot: str, theme: str) -> None:
        """Keep theme as robot's one-line theme beside the other bots' themes. Its caller holds the queue's file."""
        self._file.write({**self._file.read(), _THEMES: self._by_robot_with(self.themes, robot, theme)})

    def _keep_kind(self, robot: str, kind: str) -> None:
        """Keep kind, in lower case, as robot's kind beside the other bots' kinds. Its caller holds the queue's file."""
        self._file.write({**self._file.read(), _KINDS: self._by_robot_with(self.kinds, robot, kind.strip().casefold())})

    def _by_robot_with(self, by_robot: dict[str, str], robot: str, said: str) -> dict[str, str]:
        """by_robot, each bot's theme or each bot's kind, with said as robot's, one line, in place of any it had; said
        of only spaces takes robot's off."""
        sentence = " ".join(said.split())
        kept = {held: other for held, other in by_robot.items() if held.casefold() != robot.casefold()}
        return {**kept, robot: sentence} if sentence else kept

    def _to_send(self, held: list[Item], prompts: list[str], to_chat: str) -> list[Item]:
        """The items of held whose ids are prompts, in queue order, to send to to_chat: refused when none is named, one
        is not held, or to_chat is this queue's own chat."""
        if not prompts:
            raise NoPromptsToSend(self._chat)
        if to_chat.strip() == self._chat:
            raise PromptsSentToOwnChat(self._chat)
        named = {self._found(held, prompt).id for prompt in prompts}
        return [item for item in held if item.id in named]

    def _sent_cards_message(self, sent: list[Item]) -> str:
        """The message that hands sent to another chat: word to file each item, then each item, numbered in order, each
        with its bot's theme, the bot matched with no regard to case, since a queue kept before bots were matched so may
        spell one bot two ways."""
        themes = {robot.casefold(): theme for robot, theme in self.themes.items()}
        cards = "\n".join(card.handed_over(place, themes.get(card.robot.casefold(), "")) for place, card in enumerate(sent, start=1))
        return _SENT_CARDS_NOTE.format(chat=self._chat, cards=cards)

    def _undo_send(self, held: list[Item], archived: Path | None) -> None:
        """Put the queue back as held and take the archive's copy archived off, after a send the other chat never got:
        items leave the queue only once they are sent, so a retry sends each once. Its caller holds the file."""
        self._keep(held)
        if archived is not None:
            archived.unlink(missing_ok=True)

    def _robot_as_spelled(self, robot: str) -> str:
        """robot as the queue first spelled it: the bot of the first item, else of the first theme, whose name is
        robot's, with no regard to case or outer spaces; robot without its outer spaces when neither has it, so a bot
        given its theme before its first item keeps one spelling."""
        named = robot.strip()
        held = [*(item.robot for item in self.prompts), *self.themes, *self.kinds]
        return next((spelled for spelled in held if spelled and spelled.casefold() == named.casefold()), named)

    def _answered(self, held: list[Item], keeping: set[str] = frozenset()) -> list[Item | DonePromptBrief]:
        done = [prompt.id for prompt in held if prompt.is_done]
        latest = set(done[-DONE_PROMPTS_ANSWERED:]) | set(keeping)
        return [DonePromptBrief(prompt) if prompt.is_done else prompt for prompt in held if not prompt.is_done or prompt.id in latest]

    def _misshapen(self, fault: str) -> QueueFileUnreadable:
        """The refusal of the queue's file for fault, what in it is not a prompt queue."""
        return QueueFileUnreadable(self._file.path, ValueError(fault))

    def _take_off(self, prompts: list[Item]) -> None:
        """Delete the files attached to prompts, which leave the queue, and keep a copy of them in the queue archive."""
        for prompt in prompts:
            prompt.delete_attachments(self._attachments_folder)
        self._archive(prompts)

    def _archive(self, prompts: list[Item]) -> Path | None:
        """Keeps a JSON copy of items taken off the queue in the chat's queue archive, one file for each time, named
        for when they were taken off, and answers the copy; nothing taken off writes nothing."""
        if not prompts:
            return None
        taken_off = datetime.now(timezone.utc)
        self._archive_folder.mkdir(parents=True, exist_ok=True)
        saved = self._archive_folder / f"{taken_off.strftime('%Y%m%dT%H%M%S%fZ')}.json"
        kept = {"chat": self._chat, "taken_off": taken_off.isoformat(), "prompts": [prompt.record for prompt in prompts]}
        saved.write_text(json.dumps(kept, indent=2), encoding="utf-8")
        return saved

    def _robot_part(self, robot: str, theme: str, cards: list[tuple[int, Item]]) -> str:
        """One bot's part of a handoff's Prompt Queue section: its name and theme, where to restart it, then each of its
        items by its place in the queue, whole, with where it stands; the main chat's part for items given to no bot."""
        heading = f"### Robot {robot}" + (f" - {theme}" if theme else "") if robot else "### Main chat (no robot)"
        restart = (f"Restart {robot} as a sub-agent on its first card not done, at the step it stood on." if robot
            else "Work these on the main chat, from the first card not done.")
        listed = [f"{card.handed_over(place, theme)}\n{_CARD_FIELD}stands at: {card.handed_off_state}" for place, card in cards]
        return "\n".join([heading, "", restart, "", *listed])

    def _saved_queue(self, path: Path) -> dict:
        """What the queue file at path gives a queue built from it: its items, its bots' themes and kinds, and whether it is on
        when it says. A file that is not there, or that holds no queue, is refused."""
        saved = JsonFile(path, QueueFileUnreadable)
        if not saved.exists():
            raise SavedQueueNotFound(path)
        held = saved.read()
        cards = _checked_cards(held.get("prompts", []), lambda fault: QueueFileUnreadable(path, ValueError(fault)))
        on = {_IS_ON: held[_IS_ON]} if _IS_ON in held else {}
        return {"prompts": cards, _THEMES: dict(held.get(_THEMES, {})), _KINDS: dict(held.get(_KINDS, {})), **on}

    def _copy_whole_file(self) -> Path:
        """Keeps a copy of the queue's file, every field it holds, in the chat's queue archive, named for when it was
        copied, and answers the copy; a second copy in the same second gets a number after the time rather than
        replacing the first."""
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self._archive_folder.mkdir(parents=True, exist_ok=True)
        saved = self._archive_folder / f"{WHOLE_FILE_COPY}{stamp}.json"
        copies = 1
        while saved.exists():
            copies += 1
            saved = self._archive_folder / f"{WHOLE_FILE_COPY}{stamp}-{copies}.json"
        saved.write_text(json.dumps(self._file.read(), indent=2), encoding="utf-8")
        return saved

    def _found(self, held: list[Item], prompt: str) -> Item:
        """The item of held whose id is prompt, refusing an id the queue does not hold."""
        found = next((item for item in held if item.id == prompt), None)
        handed_off = self._file.read().get(_HANDED_OFF, {})
        if found is None and prompt in handed_off.get("cards", []):
            raise PromptHandedOff(prompt, self._chat, handed_off["handoff"])
        if found is None:
            raise PromptNotQueued(prompt, self._chat, [item.id for item in held], self._taken_off(prompt))
        return found

    def _taken_off(self, prompt: str) -> str:
        """When the chat's queue archive says prompt was taken off the queue, the latest time; empty when it holds none."""
        if not self._archive_folder.is_dir():
            return ""
        archived = (json.loads(saved.read_text(encoding="utf-8")) for saved in sorted(self._archive_folder.glob("*.json"), reverse=True) if not saved.name.startswith(WHOLE_FILE_COPY))
        return next((record.get("taken_off", "") for record in archived if any(item.get("id") == prompt for item in record.get("prompts", []))), "")

    def _switched(self, is_on: bool) -> dict:
        """Keep whether the queue is on in its file, beside the items."""
        return self._kept(_IS_ON, is_on)

    def _kept(self, choice: str, is_on: bool) -> dict:
        """Keep one of the person's choices for the queue in its file, beside the items, holding the file from its read
        to its write."""
        with self._file.held():
            self._file.write({**self._file.read(), choice: is_on})
        return _ok()

    def _keep(self, prompts: list[Item], beside: dict[str, object] | None = None) -> None:
        """Write prompts as the queue, and what beside holds, such as the robots' themes a rename moves, in the same
        write, beside whatever else the queue's file holds but the keys it no longer keeps (``_RETIRED_KEYS``). Its
        caller holds the file from the read prompts were made from, so no other caller's change comes between that read
        and this write."""
        kept = {key: value for key, value in self._file.read().items() if key not in _RETIRED_KEYS}
        self._file.write({**kept, "prompts": [prompt.record for prompt in prompts], **(beside or {})})


class WholeAnswer:
    """A queue's whole answer, as queue.show_whole gives it, in the JSON text queue.show_segment cuts, with the version
    the band joins its segments by."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.version = hashlib.sha256(text.encode()).hexdigest()[:_SEGMENT_VERSION_LENGTH]


class WholeAnswers:
    """The whole answer of each chat's queue, kept for the version of the queue's file it was made from. The band of
    every robot asks for each segment of it, seven for a queue of 145 cards, and making it read the file 97 times and
    held the interpreter for a quarter of a second, while every edit and check of the server waited (card
    d81405192281); now it is made once for each change of the file, and every other segment is cut from it."""

    def __init__(self) -> None:
        # Each queue's answer by its file and chat: the file's version it was made from, and the answer.
        self._kept: dict[tuple[Path, str], tuple[tuple[int, ...], WholeAnswer]] = {}

    def of(self, queue: Queue) -> WholeAnswer:
        """queue's whole answer: the one kept when its file is the version it was made from, else made and kept. The
        version is asked before the answer is made, so an answer kept for it is never older than it."""
        version = queue.file_version
        key = (queue.file_path, queue.chat)
        kept = self._kept.get(key)
        if version is not None and kept is not None and kept[0] == version:
            return kept[1]
        answer = WholeAnswer(json.dumps(data_of(queue)))
        if version is not None:
            self._kept[key] = (version, answer)
        return answer


# The one keeper of every queue's whole answer this process gives.
WHOLE_ANSWERS = WholeAnswers()


def _after_mark(text: str) -> str:
    """A human step's words after its mark, [human review] or [review summary]."""
    mark = next((mark for mark in HUMAN_STEP_MARKS if text.startswith(mark)), "")
    return text[len(mark):].strip()


def _chat_folder(chat: str) -> Path:
    """The folder the chats folder keeps for the chat whose id is chat. A chat id is never a path: an empty one, or one
    holding a folder separator, a drive or two dots, is refused, so nothing is read or written outside the chats folder."""
    if not chat.strip() or any(mark in chat for mark in _PATH_MARKS):
        raise ChatIdNotAnId(chat)
    return CHATS_FOLDER.path / chat


def _queue_kept_with(handoff: Handoff) -> Path:
    """The file the queue kept with handoff is saved in, beside it: handoff-{timestamp}.prompt-queue.json."""
    return handoff.path.with_name(handoff.path.stem + HANDOFF_QUEUE_SUFFIX)


def _without_handed_off(held: dict, cards: list[dict]) -> dict:
    """The queue file held with cards taken off the cards its latest handoff took, and the record of that handoff
    taken off once it took none still off the queue."""
    handed_off = held.get(_HANDED_OFF)
    if not handed_off:
        return held
    loaded = {card["id"] for card in cards}
    still_off = [card for card in handed_off.get("cards", []) if card not in loaded]
    rest = {key: value for key, value in held.items() if key != _HANDED_OFF}
    return {**rest, _HANDED_OFF: {**handed_off, "cards": still_off}} if still_off else rest


def _handoff_keeping(saved: Path) -> str:
    """The name of the handoff beside saved whose queue saved is, handoff-{timestamp}.md for
    handoff-{timestamp}.prompt-queue.json; empty when saved is no handoff's queue."""
    if not saved.name.endswith(HANDOFF_QUEUE_SUFFIX):
        return ""
    handoff = saved.with_name(saved.name[: -len(HANDOFF_QUEUE_SUFFIX)] + ".md")
    return handoff.name if handoff.is_file() else ""


def _keep_queue_with_handoff(handoff: Handoff, chat: str) -> None:
    """Save the prompt queue of chat, which just wrote handoff, beside it; nothing for a handoff written from no chat,
    or a chat that keeps no queue."""
    if not chat:
        return
    queue = Queue.of_chat(chat)
    if queue.is_kept:
        queue.keep_with_handoff(handoff)


def _queue_latest_handoff(session: Session, chat: str) -> str:
    """Take up the latest handoff of session, which chat just opened, on chat's prompt queue, once per handoff, and say
    so: the queue the handoff kept, exactly, when it holds a card not done; else the next steps of its Approach for Next
    Agent. Nothing for a call from no chat, or a session with no handoff."""
    handoff = session.handoffs.latest
    if not chat or handoff is None:
        return ""
    queue = Queue.of_chat(chat)
    loaded = queue.take_up_handoff(handoff)
    if loaded:
        return _HANDOFF_QUEUE_LOADED_NOTE.format(count=loaded, handoff=handoff.name)
    queued = queue.queue_once(handoff.name, handoff.next_steps)
    return _HANDOFF_QUEUED_NOTE.format(count=queued, handoff=handoff.name) if queued else ""


# A handoff keeps the queue of the chat that wrote it, without being asked.
Handoffs.on_written(_keep_queue_with_handoff)
# A chat that opens a session takes up its latest handoff: the queue it kept, else its next steps.
OpenSessions.on_session_opened(_queue_latest_handoff)
