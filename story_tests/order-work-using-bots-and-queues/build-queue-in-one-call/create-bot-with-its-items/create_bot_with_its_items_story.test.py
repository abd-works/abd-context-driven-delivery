from __future__ import annotations

from expects import contain, equal, expect, raise_error

from tools.prompt_queue.examples.prompt_queue_examples import (
    FIX_IT,
    RUN_IT,
    RUN_THE_E2E_TIER,
    RUN_THE_HEAVY_TIER,
    RUN_THE_UNIT_TIER,
    RUNS_THE_TIERS,
    SPARK,
    WRITE_THE_SCENARIOS,
    id_of,
    seed_queue,
    steps,
    steps_of,
)
from tools.prompt_queue.prompt_queue import RobotNotNamed
from story_test import and_, given, scenario, story, then, when

# Epic: Order Work Using Bots and Queues
# Sub-epic: Build Queue In One Call
# Map: ../../../../.context/story-map.md#s-agent----create-bot-with-its-items
# Scenarios: create_bot_with_its_items_story.test.md
# Requested 2026-12-08 (card 12297b0be37e): a robot and its cards were an add, an assign and a set_steps for each card and
# a set_theme; one bot.new call now creates the bot with its theme and all its items, each with its steps.

# Story: Create Bot With Its Items
# Actor: Agent
with story("Create Bot With Its Items"):
    with scenario("The agent creates a bot with its theme and its items in one call"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS, then RUN_THE_UNIT_TIER"):
            self.queue = seed_queue(WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER)
        with when("the agent creates the bot SPARK with its theme RUNS_THE_TIERS and its items RUN_THE_HEAVY_TIER, with its steps RUN_IT and FIX_IT, and RUN_THE_E2E_TIER"):
            # Agent -> bot.new -> Bot.new(chat, name, theme, items) -> Queue.new_bot(name, theme, items)
            self.answered = self.queue.new_bot(SPARK, RUNS_THE_TIERS, [{"text": RUN_THE_HEAVY_TIER, "steps": [RUN_IT, FIX_IT], "title": RUN_THE_HEAVY_TIER}, {"text": RUN_THE_E2E_TIER, "title": RUN_THE_E2E_TIER}])
        with then("the queue holds RUN_THE_HEAVY_TIER, then RUN_THE_E2E_TIER, last, both given to SPARK"):
            expect([(item.text, item.robot) for item in self.queue.prompts[-2:]]).to(equal([(RUN_THE_HEAVY_TIER, SPARK), (RUN_THE_E2E_TIER, SPARK)]))
        with and_("RUN_THE_HEAVY_TIER holds its steps, not started"):
            expect(steps_of(self.queue, RUN_THE_HEAVY_TIER)).to(equal(steps((RUN_IT, "pending"), (FIX_IT, "pending"))))
        with and_("SPARK has the theme RUNS_THE_TIERS"):
            expect(self.queue.bot(SPARK).theme).to(equal(RUNS_THE_TIERS))
        with and_("the answer says only that it worked, with the new items' ids"):
            expect(self.answered).to(equal({"ok": True, "ids": [id_of(self.queue, RUN_THE_HEAVY_TIER), id_of(self.queue, RUN_THE_E2E_TIER)]}))
    with scenario("Items for a bot already on the queue join its items under its first spelling"):
        with given("the chat's prompt queue holds RUN_THE_HEAVY_TIER given to SPARK, whose theme RUNS_THE_TIERS says it runs the test tiers"):
            self.queue = seed_queue()
            self.queue.new_bot(SPARK, RUNS_THE_TIERS, [{"text": RUN_THE_HEAVY_TIER, "title": RUN_THE_HEAVY_TIER}])
        with when("the agent creates the bot ' spark' with no theme and its item RUN_THE_E2E_TIER"):
            self.queue.new_bot(" spark", "", [{"text": RUN_THE_E2E_TIER, "title": RUN_THE_E2E_TIER}])
        with then("the queue holds RUN_THE_E2E_TIER last, given to SPARK"):
            expect((self.queue.prompts[-1].text, self.queue.prompts[-1].robot)).to(equal((RUN_THE_E2E_TIER, SPARK)))
        with and_("SPARK keeps the theme RUNS_THE_TIERS"):
            expect(self.queue.themes).to(equal({SPARK: RUNS_THE_TIERS}))
    with scenario("A bot with no name is refused"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS"):
            self.queue = seed_queue(WRITE_THE_SCENARIOS)
        with when("the agent creates a bot whose name is only spaces, with its item RUN_THE_E2E_TIER"):
            self.creating = lambda: self.queue.new_bot("   ", "", [{"text": RUN_THE_E2E_TIER, "title": RUN_THE_E2E_TIER}])
        with then("the queue refuses it, saying the bot has no name"):
            expect(self.creating).to(raise_error(RobotNotNamed, contain("names no bot")))
        with and_("the queue still holds only WRITE_THE_SCENARIOS"):
            expect([item.text for item in self.queue.prompts]).to(equal([WRITE_THE_SCENARIOS]))
