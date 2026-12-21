from __future__ import annotations

from expects import contain, equal, expect, raise_error

import cdd_guidance.actions  # noqa: F401 — registers the actions a direction names
import cdd_guidance.practices  # noqa: F401 — registers the practices whose fidelities a direction names
from tools.prompt_queue.cdd_direction import CddGuidanceUnknown
from tools.prompt_queue.examples.prompt_queue_examples import (
    ADD_THE_PAUSE_BUTTON,
    CLEAN_ENGINEERING_CODE_IN_PYTHON,
    STORIES_SCENARIOS_IN_MARKDOWN,
    STORIES_WIREFRAMES,
    WRITE_THE_CODE,
    WRITE_THE_SCENARIOS,
    id_of,
    seed_queue,
    steps_of,
)
from story_test import and_, given, scenario, story, then, when

# Epic: Order Work Using Bots and Queues
# Sub-epic: Build Queue In One Call
# Map: ../../../../.context/story-map.md#s-agent----give-each-task-its-cdd-direction
# Scenarios: give_each_task_its_cdd_direction_story.test.md
# Requested 2026-12-11 (card 9a9da22e4a1e): "make cdd usage a property of the task: a cdd direction object has a
# collection of practices, fidelities, formats and actions"; the band draws a step's marks from it, never from its words.

# What the queue's file keeps of each direction, as CDD names its practices and fidelities.
KEPT_STORIES_SCENARIOS = {"practices": ["stories"], "fidelities": ["stories-scenarios"], "formats": ["markdown"], "actions": ["generate"]}
KEPT_CLEAN_ENGINEERING_CODE = {"practices": ["clean-engineering"], "fidelities": ["clean-engineering-code"], "formats": ["python"], "actions": ["generate"]}


def _kept_steps(queue) -> list[dict]:
    """The steps of ADD_THE_PAUSE_BUTTON as the queue's file keeps them."""
    return queue.item(id_of(queue, ADD_THE_PAUSE_BUTTON)).record["steps"]


def _queued_with_directed_steps():
    """The queue holding ADD_THE_PAUSE_BUTTON, queued with WRITE_THE_SCENARIOS and WRITE_THE_CODE, each with its direction."""
    queue = seed_queue()
    queue.new_item(ADD_THE_PAUSE_BUTTON, title=ADD_THE_PAUSE_BUTTON, steps=[
        {"text": WRITE_THE_SCENARIOS, "direction": STORIES_SCENARIOS_IN_MARKDOWN},
        {"text": WRITE_THE_CODE, "direction": CLEAN_ENGINEERING_CODE_IN_PYTHON},
    ])
    return queue


# Story: Give Each Task Its CDD Direction
# Actor: Agent
with story("Give Each Task Its CDD Direction"):
    with scenario("The agent queues a step with its CDD direction"):
        with given("the chat's prompt queue holds the card ADD_THE_PAUSE_BUTTON"):
            self.queue = seed_queue(ADD_THE_PAUSE_BUTTON)
        with when("the agent adds the step WRITE_THE_SCENARIOS with the direction STORIES_SCENARIOS_IN_MARKDOWN"):
            # Agent -> item.add_step -> Item.add_step -> CddDirection.from_record -> ItemSteps.add
            self.queue.item(id_of(self.queue, ADD_THE_PAUSE_BUTTON)).add_step(WRITE_THE_SCENARIOS, direction=STORIES_SCENARIOS_IN_MARKDOWN)
        with then("the step holds that direction as its own fields, not in its text"):
            expect(_kept_steps(self.queue)).to(equal([{"text": WRITE_THE_SCENARIOS, "state": "pending", "direction": KEPT_STORIES_SCENARIOS}]))
        with and_("the queue band shows the step's CDD marks for Stories scenarios in markdown"):
            expect(steps_of(self.queue, ADD_THE_PAUSE_BUTTON)[0]["direction"]["words"]).to(equal("Stories · specification · stories-scenarios · generate · markdown"))

    with scenario("The agent queues a card whose steps each have their direction"):
        with when("the agent queues ADD_THE_PAUSE_BUTTON with the steps WRITE_THE_SCENARIOS and WRITE_THE_CODE, each with its direction"):
            # Agent -> queue.new_item -> Item.new -> ItemSteps.plan -> CddDirection.from_record
            self.queue = _queued_with_directed_steps()
        with then("each step of the card holds its own direction"):
            expect([step["direction"] for step in _kept_steps(self.queue)]).to(equal([KEPT_STORIES_SCENARIOS, KEPT_CLEAN_ENGINEERING_CODE]))
        with and_("the card holds the practices, fidelities, formats and actions of its steps"):
            direction = self.queue.item(id_of(self.queue, ADD_THE_PAUSE_BUTTON)).direction
            expect({part: direction[part] for part in ("practices", "fidelities", "formats", "actions")}).to(equal({
                "practices": ["stories", "clean-engineering"], "fidelities": ["stories-scenarios", "clean-engineering-code"],
                "formats": ["markdown", "python"], "actions": ["generate"]}))

    with scenario("A direction naming guidance CDD does not have is refused"):
        with given("the chat's prompt queue holds the card ADD_THE_PAUSE_BUTTON"):
            self.queue = seed_queue(ADD_THE_PAUSE_BUTTON)
        with when("the agent adds a step with the direction fidelity wireframes of practice Stories"):
            self.adding = lambda: self.queue.item(id_of(self.queue, ADD_THE_PAUSE_BUTTON)).add_step(WRITE_THE_SCENARIOS, direction=STORIES_WIREFRAMES)
        with then("the queue refuses the step, naming wireframes and the fidelities Stories has"):
            expect(self.adding).to(raise_error(CddGuidanceUnknown, contain("'wireframes' in Stories; Stories has: story-map, scenarios")))
        with and_("the card is left as it was"):
            expect(steps_of(self.queue, ADD_THE_PAUSE_BUTTON)).to(equal([]))

    with scenario("A task list copied onto the card keeps each step's direction"):
        with given("the card ADD_THE_PAUSE_BUTTON has the steps WRITE_THE_SCENARIOS and WRITE_THE_CODE, each with its direction"):
            self.queue = _queued_with_directed_steps()
        with when("the agent's task list, which carries no directions, is copied onto the card with WRITE_THE_SCENARIOS done and WRITE_THE_CODE being worked"):
            # Band -> item.set_steps -> Item.set_steps -> ItemSteps.plan
            self.queue.item(id_of(self.queue, ADD_THE_PAUSE_BUTTON)).set_steps([{"text": WRITE_THE_SCENARIOS, "state": "done"}, {"text": WRITE_THE_CODE, "state": "in_progress"}])
        with then("each step keeps the direction it had, in its new state"):
            expect(_kept_steps(self.queue)).to(equal([
                {"text": WRITE_THE_SCENARIOS, "state": "done", "direction": KEPT_STORIES_SCENARIOS},
                {"text": WRITE_THE_CODE, "state": "in_progress", "direction": KEPT_CLEAN_ENGINEERING_CODE},
            ]))
