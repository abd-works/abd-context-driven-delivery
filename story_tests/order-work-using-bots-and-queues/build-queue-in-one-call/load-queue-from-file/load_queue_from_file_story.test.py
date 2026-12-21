from __future__ import annotations

import json
from pathlib import Path

from expects import contain, equal, expect, raise_error

from tools.prompt_queue.examples.prompt_queue_examples import (
    MISSING_FILE,
    RUN_THE_HEAVY_TIER,
    RUNS_THE_TIERS,
    SAVED_QUEUE,
    SPARK,
    WRITE_THE_SCENARIOS,
    seed_queue,
    seed_queue_in,
)
from tools.prompt_queue.prompt_queue import ARCHIVE_FOLDER, SavedQueueNotFound
from story_test import and_, given, scenario, story, then, when
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Epic: Order Work Using Bots and Queues
# Sub-epic: Build Queue In One Call
# Map: ../../../../.context/story-map.md#s-agent----load-queue-from-file
# Scenarios: load_queue_from_file_story.test.md
# Requested 2026-12-08 (card 12297b0be37e): a handoff's queue was rebuilt card by card in about forty calls; one
# queue.load_from_file call now builds the whole queue from the file a save, a flush or a handoff kept.

# Story: Load Queue From File
# Actor: Agent
with story("Load Queue From File"):
    with scenario("The agent builds the whole queue from a saved file in one call"):
        with given("another chat saved its queue, holding RUN_THE_HEAVY_TIER given to SPARK, whose theme is RUNS_THE_TIERS, to SAVED_QUEUE"):
            other = seed_queue()
            other.new_bot(SPARK, RUNS_THE_TIERS, [{"text": RUN_THE_HEAVY_TIER, "title": RUN_THE_HEAVY_TIER}])
            self.saved = Path(SPEC_FOLDERS.made()) / SAVED_QUEUE
            other.save_to_file(str(self.saved))
        with and_("the chat's prompt queue holds WRITE_THE_SCENARIOS"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.queue = seed_queue_in(self.folder, WRITE_THE_SCENARIOS)
        with when("the agent loads the queue from SAVED_QUEUE"):
            # Agent -> queue.load_from_file -> Queue.load_from_file(path)
            self.answered = self.queue.load_from_file(str(self.saved))
        with then("the queue holds only RUN_THE_HEAVY_TIER, given to SPARK, whose theme RUNS_THE_TIERS says it runs the test tiers"):
            expect([[(item.text, item.robot) for item in self.queue.prompts], self.queue.themes]).to(equal([[(RUN_THE_HEAVY_TIER, SPARK)], {SPARK: RUNS_THE_TIERS}]))
        with and_("the chat's queue archive keeps a copy of the queue it replaced, holding WRITE_THE_SCENARIOS"):
            copies = [json.loads(saved.read_text(encoding="utf-8")) for saved in (self.folder / ARCHIVE_FOLDER).glob("prompt-queue-*.json")]
            expect([[card["text"] for card in copy["prompts"]] for copy in copies]).to(equal([[WRITE_THE_SCENARIOS]]))
        with and_("the answer says only that it worked"):
            expect(self.answered).to(equal({"ok": True}))
    with scenario("A file that is not there is refused"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS"):
            self.queue = seed_queue(WRITE_THE_SCENARIOS)
        with when("the agent loads the queue from MISSING_FILE, which is not there"):
            self.loading = lambda: self.queue.load_from_file(str(Path(SPEC_FOLDERS.made()) / MISSING_FILE))
        with then("the queue refuses it, naming MISSING_FILE"):
            expect(self.loading).to(raise_error(SavedQueueNotFound, contain(MISSING_FILE)))
        with and_("the queue still holds only WRITE_THE_SCENARIOS"):
            expect([item.text for item in self.queue.prompts]).to(equal([WRITE_THE_SCENARIOS]))
