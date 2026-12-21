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
# Orders: 0.7.9.3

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


# Story: Record Card Change As Queue Event
# Actor: Prompt Queue
# Kind: system
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("Record Card Change As Queue Event"):
    with scenario("Each change to a card is kept as a dated event"):
        with given("card ++Add the pause button++ is on the queue of a chat working in session ++graph-fixes++"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.queue = queue_in_session(self.folder, TranscriptExamples(self.folder, CHAT))
            self.card = self.queue.bot(BOLT).items[0].id
        with when("the card is marked done, then reopened, then the person's words ++use the band's own pause icon++ are filed on it as an interruption"):
            # Lead -> item.done, item.reopen, item.add_interruption -> Item -> Queue.happened -> RunLog.happened
            self.queue.item(self.card).done()
            self.queue.item(self.card).reopen()
            self.queue.item(self.card).add_interruption("use the band's own pause icon", "Use the band's pause icon")
        with then("the session's queue archive keeps three events on the card, done, reopened and interrupted, in that order, each with when it happened"):
            events = run_log(self.folder).events
            expect([(event.card, event.kind) for event in events]).to(equal([(self.card, "done"), (self.card, "reopened"), (self.card, "interrupted")]))
            expect([event.at for event in events if event.at]).to(have_len(3))
        with and_("the interrupted event keeps the person's words ++use the band's own pause icon++"):
            expect(run_log(self.folder).events[-1].words).to(equal("use the band's own pause icon"))
    with scenario("A review the person sends back is kept as an event"):
        with given("card ++Add the pause button++ waits on the person's [human review]"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.queue = queue_in_session(self.folder, TranscriptExamples(self.folder, CHAT), ["[human review] Does the pause button look right?"])
            self.card = self.queue.bot(BOLT).items[0].id
        with when("the person answers it ++the icon is too small++, which is not an approval"):
            # Person -> item.answer -> Queue.answer_item -> Queue.happened -> RunLog.happened
            self.queue.item(self.card).answer(1, "the icon is too small")
        with then("the session's queue archive keeps a sent back event on the card with the person's answer ++the icon is too small++"):
            expect([(event.card, event.kind, event.by, event.words) for event in run_log(self.folder).events]).to(equal([(self.card, "sent_back", "person", "the icon is too small")]))
