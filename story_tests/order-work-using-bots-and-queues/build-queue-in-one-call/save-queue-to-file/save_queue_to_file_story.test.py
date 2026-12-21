from __future__ import annotations

import json
from pathlib import Path

from expects import equal, expect

from tools.prompt_queue.examples.prompt_queue_examples import RUN_IT, RUN_THE_HEAVY_TIER, RUNS_THE_TIERS, SAVED_QUEUE, SPARK, id_of, seed_queue, steps
from story_test import and_, given, scenario, story, then, when
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Epic: Order Work Using Bots and Queues
# Sub-epic: Build Queue In One Call
# Map: ../../../../.context/story-map.md#s-agent----save-queue-to-file
# Scenarios: save_queue_to_file_story.test.md
# Requested 2026-12-08 (card 12297b0be37e): the whole queue is saved to a file in one call, for queue.load_from_file.

# Story: Save Queue To File
# Actor: Agent
with story("Save Queue To File"):
    with scenario("The agent saves the whole queue to a file in one call"):
        with given("the chat's prompt queue holds RUN_THE_HEAVY_TIER given to SPARK, whose theme is RUNS_THE_TIERS, with its step RUN_IT done"):
            self.queue = seed_queue()
            self.queue.new_bot(SPARK, RUNS_THE_TIERS, [{"text": RUN_THE_HEAVY_TIER, "steps": [RUN_IT], "title": RUN_THE_HEAVY_TIER}])
            self.queue.item(id_of(self.queue, RUN_THE_HEAVY_TIER)).step(1).done()
            self.saved = Path(SPEC_FOLDERS.made()) / SAVED_QUEUE
        with when("the agent saves the queue to SAVED_QUEUE"):
            # Agent -> queue.save_to_file -> Queue.save_to_file(path)
            self.answered = self.queue.save_to_file(str(self.saved))
        with then("SAVED_QUEUE holds the queue's items, with their bots, steps and states, and the bots' themes"):
            held = json.loads(self.saved.read_text(encoding="utf-8"))
            card = held["prompts"][0]
            expect([card["text"], card["robot"], card["steps"], held["themes"]]).to(equal([RUN_THE_HEAVY_TIER, SPARK, steps((RUN_IT, "done")), {SPARK: RUNS_THE_TIERS}]))
        with and_("the answer says only that it worked"):
            expect(self.answered).to(equal({"ok": True}))
