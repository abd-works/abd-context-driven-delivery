from __future__ import annotations

from pathlib import Path

from expects import be_empty, contain, end_with, equal, expect, have_len

from harness.evals.traces.run_log import RunLog
from harness.evals.traces.spec_support.transcript_examples import TranscriptExamples
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.prompt_queue.prompt_queue import ARCHIVE_FOLDER, QUEUE_FILE, Queue
from story_test import and_, given, scenario, story, then, when

# Epic: Order Work Using Bots and Queues
# Sub-epic: Record Runs On Cards
# Orders: 0.7.9.1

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


# Story: Record Robot Run Beside Queue Archive
# Actor: Prompt Queue
# Kind: system
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("Record Robot Run Beside Queue Archive"):
    with scenario("A robot's turn ends with its card done"):
        with given("Bolt was handed card ++Add the pause button++ in session ++graph-fixes++, and its transcript holds its run: it edited ++pause.py++, marked the card done and handed back its report"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.examples = TranscriptExamples(self.folder, CHAT)
            self.queue = queue_in_session(self.folder, self.examples)
            self.card = self.queue.bot(BOLT).items[0].id
            transcript = self.examples.robot(BOLTS_AGENT).said(f"You are robot Bolt. Card [{self.card}]: {ADD_THE_PAUSE_BUTTON}", origin="")
            transcript.called("Edit", {"file_path": "pause.py", "old_string": "a", "new_string": "b"})
            transcript.called("mcp__cdd__item_done", {"chat": CHAT, "item": self.card})
            transcript.called("SubagentHandback", {"message": "Bolt added the pause button."})
            self.queue.item(self.card).done()
        with when("Bolt's sub-agent ends its turn and the queue mod records its run"):
            # Queue mod -> bot.record_run -> Bot.record_run -> Queue.keep_robot_run -> Transcript.last_run -> RunLog.recorded
            self.queue.bot(BOLT).record_run(self.card, 4000, 60, BOLTS_AGENT)
        with then("the session's queue archive holds one run of kind robot for Bolt on ++Add the pause button++, stopped done"):
            runs = run_log(self.folder).runs
            expect([(run.kind, run.robot, run.cards, run.why_stopped, run.session) for run in runs]).to(equal([("robot", BOLT, [self.card], "done", SESSION)]))
        with and_("its digest counts its tool calls, names ++pause.py++ among the files written and keeps its report, and the run points at its transcript"):
            run = run_log(self.folder).runs[0]
            expect(run.digest.tool_calls).to(equal({"Edit": 1, "mcp__cdd__item_done": 1, "SubagentHandback": 1}))
            expect(run.digest.files_written).to(equal(["pause.py"]))
            expect(run.digest.final_report).to(equal("Bolt added the pause button."))
            expect(run.transcript).to(end_with(f"agent-{BOLTS_AGENT}.jsonl"))
    with scenario("A robot's turn ends with its card not done"):
        with given("Bolt was handed card ++Add the pause button++ and its run ended with the card still to do"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.examples = TranscriptExamples(self.folder, CHAT)
            self.queue = queue_in_session(self.folder, self.examples)
            self.card = self.queue.bot(BOLT).items[0].id
            transcript = self.examples.robot(BOLTS_AGENT).said(f"You are robot Bolt. Card [{self.card}]: {ADD_THE_PAUSE_BUTTON}", origin="")
            transcript.called("Read", {"file_path": "pause.py"}).answered("I read the file and stopped.")
        with when("Bolt's sub-agent ends its turn and the queue mod records its run"):
            self.queue.bot(BOLT).record_run(self.card, 4000, 60, BOLTS_AGENT)
        with then("the run is kept stopped with the card not done, so a reader finds it among the runs that stopped short"):
            expect([run.why_stopped for run in run_log(self.folder).runs]).to(equal(["stopped_not_done"]))
