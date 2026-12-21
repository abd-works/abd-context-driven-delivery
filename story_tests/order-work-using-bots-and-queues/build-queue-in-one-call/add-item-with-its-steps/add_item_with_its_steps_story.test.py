from __future__ import annotations

from expects import contain, equal, expect, raise_error

from tools.prompt_queue.examples.prompt_queue_examples import (
    FIX_WHAT_FAILS,
    RUN_THE_HEAVY_TIER,
    RUN_THE_SPECS,
    RUN_THE_UNIT_TIER,
    WRITE_THE_SCENARIOS,
    id_of,
    seed_queue,
    steps,
    steps_of,
)
from tools.prompt_queue.prompt_queue import ItemTextEmpty
from story_test import and_, given, scenario, story, then, when

# Epic: Order Work Using Bots and Queues
# Sub-epic: Build Queue In One Call
# Map: ../../../../.context/story-map.md#s-agent----add-item-with-its-steps
# Scenarios: add_item_with_its_steps_story.test.md
# Requested 2026-12-08 (card 12297b0be37e): rebuilding a queue took about forty calls, each answering the whole queue;
# one call now creates an item whole, with its steps, and answers only that it worked.

# Story: Add Item With Its Steps
# Actor: Agent
with story("Add Item With Its Steps"):
    with scenario("The agent queues an item with its steps in one call"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS, then RUN_THE_UNIT_TIER"):
            self.queue = seed_queue(WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER)
        with when("the agent queues RUN_THE_HEAVY_TIER with its steps RUN_THE_SPECS and FIX_WHAT_FAILS"):
            # Agent -> queue.new_item -> Queue.new_item(text, title=text, steps=steps)
            self.answered = self.queue.new_item(RUN_THE_HEAVY_TIER, title=RUN_THE_HEAVY_TIER, steps=[RUN_THE_SPECS, FIX_WHAT_FAILS])
        with then("the queue holds RUN_THE_HEAVY_TIER last, with both its steps not started"):
            last = self.queue.prompts[-1]
            expect([last.text, steps_of(self.queue, RUN_THE_HEAVY_TIER)]).to(equal([RUN_THE_HEAVY_TIER, steps((RUN_THE_SPECS, "pending"), (FIX_WHAT_FAILS, "pending"))]))
        with and_("the answer says only that it worked, with the new item's id"):
            expect(self.answered).to(equal({"ok": True, "id": id_of(self.queue, RUN_THE_HEAVY_TIER)}))
    with scenario("An item whose text is only spaces is refused"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS, then RUN_THE_UNIT_TIER"):
            self.queue = seed_queue(WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER)
        with when("the agent queues an item whose text is only spaces"):
            self.queuing = lambda: self.queue.new_item("   ", title="Nothing")
        with then("the queue refuses it, saying the item has no text"):
            expect(self.queuing).to(raise_error(ItemTextEmpty, contain("has no text")))
        with and_("the queue still holds only WRITE_THE_SCENARIOS and RUN_THE_UNIT_TIER"):
            expect([item.text for item in self.queue.prompts]).to(equal([WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER]))
