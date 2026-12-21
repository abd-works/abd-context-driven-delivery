from __future__ import annotations

from expects import contain, equal, expect, raise_error

from tools.prompt_queue.examples.prompt_queue_examples import WRITE_THE_SCENARIOS, WRITE_THE_STORIES, id_of, seed_queue, steps, steps_of
from tools.prompt_queue.prompt_queue import HumanStepIsThePersons
from story_test import and_, given, scenario, story, then, when

# Epic: Order Work Using Bots and Queues
# Map: ../../../../.context/story-map.md#s-agent----stop-at-human-step
# Sub-epic: Nest Prompt Steps In Queue
# Scenarios: stop_at_human_step_story.test.md
# Requested 2026-12-08 (card dad31d39f135): a step tagged [human review] is the person's; when it comes up the agent or
# robot stops, asks the person to look or decide, and waits for their answer before going on.

# Interaction: the person's step on Write the scenarios, and the step after it.
LOOK_AT_THE_STORY_MAP = "[human review] Look at the story map"
RENDER_THE_MAP = "Render the map"


def _reached() -> tuple:
    """WRITE_THE_SCENARIOS's queue, its agent past WRITE_THE_STORIES and standing on LOOK_AT_THE_STORY_MAP."""
    queue = seed_queue(WRITE_THE_SCENARIOS)
    card = id_of(queue, WRITE_THE_SCENARIOS)
    queue.item(card).set_steps(steps((WRITE_THE_STORIES, "in_progress"), (LOOK_AT_THE_STORY_MAP, "pending"), (RENDER_THE_MAP, "pending")))
    queue.item(card).step(1).done()
    return queue, card


# Story: Stop At Human Step
# Actor: Agent
with story("Stop At Human Step"):
    with scenario("Reaching a human step waits on the person"):
        with given("WRITE_THE_SCENARIOS has the steps WRITE_THE_STORIES (being worked), LOOK_AT_THE_STORY_MAP and RENDER_THE_MAP"):
            self.queue = seed_queue(WRITE_THE_SCENARIOS)
            self.card = id_of(self.queue, WRITE_THE_SCENARIOS)
            self.queue.item(self.card).set_steps(steps((WRITE_THE_STORIES, "in_progress"), (LOOK_AT_THE_STORY_MAP, "pending"), (RENDER_THE_MAP, "pending")))
        with when("the agent marks WRITE_THE_STORIES done"):
            # Agent -> item-step.done -> ItemStep.done -> Item._change_steps -> Item._wait_at_human_step
            self.queue.item(self.card).step(1).done()
        with then("the card waits on the person: its text starts with [decision required]"):
            expect(self.queue.prompts[0].text).to(equal(f"[decision required] {WRITE_THE_SCENARIOS}"))
        with and_("the queue's pointer passes over it"):
            expect(self.queue.prompts[0].is_to_do).to(equal(False))

    with scenario("The agent cannot tick a human step"):
        with given("the agent reached LOOK_AT_THE_STORY_MAP"):
            self.queue, self.card = _reached()
        with when("the agent marks it done"):
            self.ticking = lambda: self.queue.item(self.card).step(2).done()
        with then("the queue refuses it, naming the step"):
            expect(self.ticking).to(raise_error(HumanStepIsThePersons, contain(LOOK_AT_THE_STORY_MAP)))
        with and_("the step is still not done"):
            expect(steps_of(self.queue, f"[decision required] {WRITE_THE_SCENARIOS}")[1]["state"]).to(equal("pending"))

    with scenario("The person ticks the human step in the band"):
        with given("the agent reached LOOK_AT_THE_STORY_MAP"):
            self.queue, self.card = _reached()
        with when("the person ticks it done in the queue band"):
            # Person -> band ✓ -> item-step.review_done -> ItemStep.review_done -> Item._review_step
            self.queue.item(self.card).step(2).review_done()
        with then("it is done and RENDER_THE_MAP is the step worked"):
            expect([step["state"] for step in steps_of(self.queue, WRITE_THE_SCENARIOS)]).to(equal(["done", "done", "in_progress"]))
        with and_("the card no longer waits on the person"):
            expect(self.queue.prompts[0].is_to_do).to(equal(True))
