from __future__ import annotations

from pathlib import Path

from expects import be_empty, contain, end_with, equal, expect, have_len

from harness.evals.traces.run_log import RunLog
from harness.evals.traces.spec_support.transcript_examples import TranscriptExamples
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.prompt_queue.prompt_queue import ARCHIVE_FOLDER, QUEUE_FILE, Queue
from story_test import and_, given, scenario, story, then, when

# Epic: Queue Prompts For Later
# Sub-epic: Record Runs On Cards
# Orders: 0.7.9.2

# Seed: the chat, its robot Bolt and Bolt's card, on a queue working in session graph-fixes, whose transcripts are kept
# in a projects folder of the test's own.
CHAT = "0a80d446-fe48-41ab-a04f-1c2fc4eb4354"
BOLT = "Bolt"
BOLTS_AGENT = "a1b2c3d4e5f6a7b8"
ADD_THE_PAUSE_BUTTON = "Add the pause button"
SESSION = "graph-fixes"


def queue_in_session(folder: Path, examples: TranscriptExamples, steps: list[str] | None = None) -> Queue:
    """CHAT's queue in sub-agent mode, archived in session SESSION's queue-archive, with BOLT's card ADD_THE_PAUSE_BUTTON."""
    queue = Queue(CHAT, folder / "chats" / CHAT / QUEUE_FILE, folder / ".sessions" / SESSION / ARCHIVE_FOLDER, transcripts=examples.transcripts)
    queue.switch_sub_agent_mode_on()
    queue.new_bot(BOLT, "The queue band", [{"text": ADD_THE_PAUSE_BUTTON, "title": ADD_THE_PAUSE_BUTTON, "steps": steps or ["Write the code"]}])
    return queue


def run_log(folder: Path) -> RunLog:
    return RunLog(folder / ".sessions" / SESSION / ARCHIVE_FOLDER)


# Story: Record Lead Run Beside Queue Archive
# Actor: Prompt Queue
# Kind: system
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("Record Lead Run Beside Queue Archive"):
    with scenario("A lead turn that worked a card is recorded"):
        with given("the lead's transcript holds a turn, started by the person's message, that marked a step of card ++Add the pause button++ done"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.examples = TranscriptExamples(self.folder, CHAT)
            self.queue = queue_in_session(self.folder, self.examples)
            self.card = self.queue.bot(BOLT).items[0].id
            lead = self.examples.lead().said("Write the code of the pause button yourself")
            lead.called("mcp__cdd__item-step_done", {"chat": CHAT, "item": self.card, "step": 1}).answered("The code is written.")
        with when("the lead's turn ends and the queue mod records it"):
            # Queue mod -> queue.record_lead_run -> Queue.record_lead_run -> Transcript.last_run -> RunLog.recorded
            self.queue.record_lead_run()
        with then("the session's queue archive holds one run of kind lead on ++Add the pause button++, stopped as its turn ended, with its digest"):
            runs = run_log(self.folder).runs
            expect([(run.kind, run.robot, run.cards, run.why_stopped) for run in runs]).to(equal([("lead", "lead", [self.card], "turn_ended")]))
            expect(runs[0].digest.tool_calls).to(equal({"mcp__cdd__item-step_done": 1}))
            expect(runs[0].digest.final_report).to(equal("The code is written."))
    with scenario("A lead turn the person interrupted is recorded as interrupted"):
        with given("the lead's turn worked card ++Add the pause button++ and the person interrupted it"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.examples = TranscriptExamples(self.folder, CHAT)
            self.queue = queue_in_session(self.folder, self.examples)
            self.card = self.queue.bot(BOLT).items[0].id
            lead = self.examples.lead().said("Write the code of the pause button yourself")
            lead.called("mcp__cdd__item-step_done", {"chat": CHAT, "item": self.card, "step": 1}).interrupted()
        with when("the lead's turn ends and the queue mod records it"):
            self.queue.record_lead_run()
        with then("the run is kept stopped interrupted, with an interrupted score the person gave"):
            runs = run_log(self.folder).runs
            expect([run.why_stopped for run in runs]).to(equal(["interrupted"]))
            expect([(score.name, score.by) for score in runs[0].scores]).to(equal([("interrupted", "person")]))
    with scenario("A lead turn that worked no card records nothing"):
        with given("the lead's turn only answered the person's question and named no card"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.examples = TranscriptExamples(self.folder, CHAT)
            self.queue = queue_in_session(self.folder, self.examples)
            self.examples.lead().said("What does the pause button do?").answered("It stops a robot after its step.")
        with when("the lead's turn ends and the queue mod records it"):
            self.queue.record_lead_run()
        with then("no run is added to the session's queue archive"):
            expect(run_log(self.folder).runs).to(be_empty)
