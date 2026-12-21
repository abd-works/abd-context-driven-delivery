from __future__ import annotations

import json
import os
import time
from pathlib import Path

from expects import contain, equal, expect

from harness.agent_tools.chat_pointer import ChatPointer
from harness.agent_tools.tool_call import ToolCall, ToolRequest
from space.session import Sessions
from tools.prompt_queue.examples.prompt_queue_examples import RUN_IT, RUN_THE_HEAVY_TIER, RUNS_THE_TIERS, SPARK, WRITE_THE_SCENARIOS
from tools.prompt_queue.prompt_queue import HANDOFF_QUEUE_SUFFIX, Queue
from story_test import and_, given, scenario, story, then, when
import cdd_guidance.practices  # noqa: F401 - registers the practices a session switch tells the chat about
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The first practices a process makes read their guidance for every later one; made once, before any example.
PRACTICE_CATALOGUE.create_all()

# Epic: Order Work Using Bots and Queues
# Map: ../../../../.context/story-map.md#s-cdd-server----keep-queue-across-handoff
# Sub-epic: Work Through Prompt Queue
# Scenarios: keep_queue_across_handoff_story.test.md
# Requested 2026-12-08 (card 19bf0f3318de): every handoff saves the chat's queue without being asked, and a session
# that starts with an unfinished saved queue loads it back exactly, the same bots, themes, cards, steps and states.
# Since card 74d64f49ecf1 the handing chat's own queue is emptied and switched off once saved beside the handoff.

# Seed: a handoff whose Approach for Next Agent lists the steps a finished queue leaves to the next chat.
HANDOFF = "# Handoff\n\n## Approach for Next Agent\n\n1. Read the handoff\n2. Run the unit tier\n"
READ_THE_HANDOFF = "Read the handoff"
RUN_THE_UNIT_TIER = "Run the unit tier"


def _project() -> Path:
    """A throwaway project with session alpha open, its chats folder its own."""
    project = Path(SPEC_FOLDERS.made())
    os.environ["CDD_CHATS_FOLDER"] = str(project / "chats")
    (project / "work").mkdir()
    Sessions(project).switch("alpha", project / "work", create=True)
    return project


def _call(project: Path, chat: str) -> ToolCall:
    return ToolCall.sent({}, project, ToolRequest(ChatPointer.from_request(chat)))


def _queue_with_spark(chat: str) -> Queue:
    """chat's queue holding RUN_THE_HEAVY_TIER given to SPARK, whose theme is RUNS_THE_TIERS, its step RUN_IT done."""
    queue = Queue.of_chat(chat)
    made = queue.new_bot(SPARK, RUNS_THE_TIERS, [{"text": RUN_THE_HEAVY_TIER, "steps": [RUN_IT], "title": RUN_THE_HEAVY_TIER}])["ids"][0]
    queue.item(made).step(1).done()
    return queue


# Story: Keep Queue Across Handoff
# Actor: Cdd Server
with story("Keep Queue Across Handoff"):
    with scenario("A handoff saves the chat's queue without being asked"):
        with given("the chat's prompt queue holds RUN_THE_HEAVY_TIER given to SPARK, whose theme is RUNS_THE_TIERS, with its step RUN_IT done"):
            self.project = _project()
            self.chat = f"writer-{time.time_ns()}"
            self.queue = _queue_with_spark(self.chat)
        with when("the chat writes a handoff for session alpha"):
            # Agent -> session.write_handoff -> Handoffs.write -> Queue.keep_with_handoff(handoff)
            self.handoff = Path(Sessions(self.project).current().write_handoff(HANDOFF, call=_call(self.project, self.chat)))
        with then("the queue is saved whole beside the handoff, in a file named after it, holding RUN_THE_HEAVY_TIER"):
            saved = json.loads(self.handoff.with_name(self.handoff.stem + HANDOFF_QUEUE_SUFFIX).read_text(encoding="utf-8"))
            expect([card["text"] for card in saved["prompts"]]).to(equal([RUN_THE_HEAVY_TIER]))
        with and_("the chat's own queue holds no card and is switched off, so only the chat that takes the handoff up works RUN_THE_HEAVY_TIER"):
            expect([self.queue.prompts, self.queue.is_on]).to(equal([[], False]))

    with scenario("A chat that starts the session loads the unfinished queue exactly"):
        with given("a handoff of session alpha kept a queue holding RUN_THE_HEAVY_TIER given to SPARK, whose theme is RUNS_THE_TIERS, with its step RUN_IT done"):
            self.project = _project()
            stamp = time.time_ns()
            # The handing chat's queue is emptied once saved (card 74d64f49ecf1), so its cards are read before the handoff.
            self.left = [item.record for item in _queue_with_spark(f"writer-{stamp}").prompts]
            Sessions(self.project).current().write_handoff(HANDOFF, call=_call(self.project, f"writer-{stamp}"))
        with and_("the next chat's prompt queue holds WRITE_THE_SCENARIOS"):
            self.next_chat = f"next-{stamp}"
            Queue.of_chat(self.next_chat).new_item(WRITE_THE_SCENARIOS, title=WRITE_THE_SCENARIOS)
        with when("the next chat switches to alpha"):
            # Cdd Server -> OpenSessions.switch -> Queue.take_up_handoff(handoff)
            self.told = Sessions(self.project).switch("alpha", call=_call(self.project, self.next_chat), create=True)
        with then("its queue holds exactly RUN_THE_HEAVY_TIER, given to SPARK, whose theme is RUNS_THE_TIERS, with its step RUN_IT done"):
            loaded = Queue.of_chat(self.next_chat)
            expect([[item.record for item in loaded.prompts], loaded.themes]).to(equal([self.left, {SPARK: RUNS_THE_TIERS}]))
        with and_("the switch tells it the handoff's queue is loaded"):
            expect(self.told).to(contain("Handoff queue loaded"))

    with scenario("A finished queue is not loaded"):
        with given("a handoff of session alpha kept a queue whose cards are all done"):
            self.project = _project()
            stamp = time.time_ns()
            left = _queue_with_spark(f"writer-{stamp}")
            left.prompts[0].done()
            Sessions(self.project).current().write_handoff(HANDOFF, call=_call(self.project, f"writer-{stamp}"))
        with when("the next chat switches to alpha"):
            self.next_chat = f"next-{stamp}"
            Sessions(self.project).switch("alpha", call=_call(self.project, self.next_chat), create=True)
        with then("its queue holds the handoff's Approach for Next Agent steps instead"):
            expect([item.text for item in Queue.of_chat(self.next_chat).prompts]).to(equal([READ_THE_HANDOFF, RUN_THE_UNIT_TIER]))
