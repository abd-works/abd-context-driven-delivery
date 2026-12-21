from __future__ import annotations

from expects import equal, expect

from harness.installation.data_class import data_of

from tools.prompt_queue.examples.prompt_queue_examples import RUN_THE_UNIT_TIER, WRITE_THE_SCENARIOS, id_of, seed_queue
from story_test import and_, given, scenario, story, then, when

# Epic: Order Work Using Bots and Queues
# Sub-epic: Build Queue In One Call
# Map: ../../../../.context/story-map.md#s-cdd-server----answer-queue-change-with-success-only
# Scenarios: answer_queue_change_with_success_only_story.test.md
# Requested 2026-12-08 (card 12297b0be37e): every prompt queue tool answered the whole queue, about 15 KB, filling the
# chat's context after each change; a change now answers only that it worked, and queue.show_whole alone answers the
# whole queue (queue.show answers it in brief since card 1385cea1476f).

# Story: Answer Queue Change With Success Only
# Actor: Cdd Server
with story("Answer Queue Change With Success Only"):
    with scenario("A change to an item answers only that it worked"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS, then RUN_THE_UNIT_TIER"):
            self.queue = seed_queue(WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER)
        with when("the agent marks WRITE_THE_SCENARIOS done"):
            # Agent -> item.done -> Item.done()
            self.answered = self.queue.item(id_of(self.queue, WRITE_THE_SCENARIOS)).done()
        with then("the answer says only that it worked, without the queue"):
            expect(self.answered).to(equal({"ok": True}))
        with and_("the queue shows WRITE_THE_SCENARIOS done"):
            expect([item.is_done for item in self.queue.show_whole().prompts]).to(equal([True, False]))
    with scenario("Showing the whole queue answers every item"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS, then RUN_THE_UNIT_TIER"):
            self.queue = seed_queue(WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER)
        with when("the agent shows the whole queue"):
            # Agent -> queue.show_whole -> Queue.show_whole(), sent as the queue's data fields
            self.answered = data_of(self.queue.show_whole())
        with then("the answer holds both items, the bots' themes, whether the queue is on and the item to do next"):
            shown = [[item["text"] for item in self.answered["prompts"]], self.answered["themes"], self.answered["is_on"], self.answered["next"]["id"]]
            expect(shown).to(equal([[WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER], {}, False, id_of(self.queue, WRITE_THE_SCENARIOS)]))
