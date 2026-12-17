from __future__ import annotations

import json
import threading
from pathlib import Path

from expects import be_empty, contain, end_with, equal, expect, have_len

from harness.evals.traces.run_log import RunLog
from harness.evals.traces.run_record import Digest, RunRecord
from harness.evals.traces.spec_support.transcript_examples import TranscriptExamples
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.prompt_queue.prompt_queue import ARCHIVE_FOLDER, QUEUE_FILE, Queue
from story_test import and_, given, scenario, story, then, when

# Epic: Queue Prompts For Later
# Sub-epic: Record Runs On Cards
# Orders: 0.7.9.2

# The scenario "A lead turn ends without waiting for its run to be recorded" is the queue band's: it is tested through
# the band's mod tests, tools/prompt_queue/hooks/register.test.tsx, in the test of the same name.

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


def queue_of(folder: Path, examples: TranscriptExamples) -> Queue:
    """CHAT's queue as a cdd server call reads it from its files, holding nothing of any call before it."""
    return Queue(CHAT, folder / "chats" / CHAT / QUEUE_FILE, folder / ".sessions" / SESSION / ARCHIVE_FOLDER, transcripts=examples.transcripts)


def earlier_run() -> RunRecord:
    """A run of robot Sparky the converter placed in the session's queue archive before Bolt's and the lead's ended."""
    return RunRecord("0a80d446-c0ffee00-0", "robot", SESSION, CHAT, "c0ffee00", "Sparky", ["2f5349326f11"], "2026-12-17T09:00:00.000Z",
                     "2026-12-17T09:10:00.000Z", 600, 0, 10, 100, "done", "queue", digest=Digest(final_report="Converted earlier."))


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
            # Queue mod -> queue.record_lead_run -> Queue.record_lead_run -> RunLog.last_run_of -> RunStarts.last_run -> RunLog.recorded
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
    with scenario("A lead run and a robot run recorded at the same moment are both kept"):
        with given("the session's queue archive holds runs, and Bolt's run and the lead's turn on Add the pause button end at the same moment"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.examples = TranscriptExamples(self.folder, CHAT)
            self.queue = queue_in_session(self.folder, self.examples)
            self.card = self.queue.bot(BOLT).items[0].id
            run_log(self.folder).merged([earlier_run()])
            bolt = self.examples.robot(BOLTS_AGENT).said(f"You are robot Bolt. Card [{self.card}]: {ADD_THE_PAUSE_BUTTON}", origin="")
            bolt.called("Read", {"file_path": "pause.py"})
            # Bolt's run was recorded at its first turn's end, so recording it again keeps it in its place.
            self.queue.bot(BOLT).record_run(self.card, 4000, 60, BOLTS_AGENT)
            bolt.called("Edit", {"file_path": "pause.py", "old_string": "a", "new_string": "b"}).answered("Bolt added the pause button.")
            lead = self.examples.lead().said("Write the code of the pause button yourself")
            lead.called("mcp__cdd__item-step_done", {"chat": CHAT, "item": self.card, "step": 1}).answered("The code is written.")
        with when("the queue mod records Bolt's run and the lead's turn at once"):
            # Two cdd server calls at once, each with the queue as it reads it: bot.record_run and queue.record_lead_run.
            both_ended = threading.Barrier(2)
            recordings = [threading.Thread(target=lambda: (both_ended.wait(), queue_of(self.folder, self.examples).bot(BOLT).record_run(self.card, 5000, 90, BOLTS_AGENT))),
                          threading.Thread(target=lambda: (both_ended.wait(), queue_of(self.folder, self.examples).record_lead_run()))]
            for recording in recordings:
                recording.start()
            for recording in recordings:
                recording.join()
        with then("the session's queue archive holds Bolt's run, the lead's run and every run it held before, each line whole"):
            kept = (self.folder / ".sessions" / SESSION / ARCHIVE_FOLDER / "runs.jsonl").read_text(encoding="utf-8").splitlines()
            expect(sorted((run["robot"], run["digest"]["final_report"]) for run in map(json.loads, kept))).to(equal(sorted([
                ("Sparky", "Converted earlier."), (BOLT, "Bolt added the pause button."), ("lead", "The code is written.")])))
    with scenario("A lead turn after a cdd server restart reads on from the last recording"):
        with given("the lead's turn on Add the pause button was recorded, and the cdd server then restarted"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.examples = TranscriptExamples(self.folder, CHAT)
            self.card = queue_in_session(self.folder, self.examples).bot(BOLT).items[0].id
            self.lead = self.examples.lead().said("Write the code of the pause button yourself")
            self.lead.called("mcp__cdd__item-step_done", {"chat": CHAT, "item": self.card, "step": 1}).answered("The code is written.")
            queue_of(self.folder, self.examples).record_lead_run()
            # The restarted server holds nothing of the server before it: a queue read again from its files.
            self.restarted = queue_of(self.folder, self.examples)
        with when("the lead's next turn on the card ends and the queue mod records it"):
            self.lead.said("Now test the pause button").called("mcp__cdd__item_done", {"chat": CHAT, "item": self.card}).answered("Tested.")
            self.restarted.record_lead_run()
        with then("the run is read from where the last recording stopped, kept in the session's folder, and numbered after the run before it"):
            reads = json.loads((self.folder / ".sessions" / SESSION / ARCHIVE_FOLDER / "transcript-reads.json").read_text(encoding="utf-8"))
            transcript = self.examples.transcripts.of_lead(CHAT).path
            expect(reads[str(transcript)]["offset"]).to(equal(transcript.stat().st_size))
            expect([run.run_id for run in run_log(self.folder).runs]).to(equal([f"{CHAT[:8]}-lead-0", f"{CHAT[:8]}-lead-1"]))
