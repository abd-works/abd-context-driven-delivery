from __future__ import annotations

from pathlib import Path

from expects import be_true, contain, equal, expect

from tools.prompt_queue.prompt_queue import QUEUE_FILE, Queue
from story_test import and_, given, scenario, story, then, when
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Epic: Queue Prompts For Later
# Sub-epic: Share Queue Among Robots
# Map: ../../../../.context/story-map.md#s-person----start-and-pause-robot
# Scenarios: start_and_pause_robot_story.test.md
# Requested 2026-12-11 (card 227abb888015): "start and pause per bot button and action - so we can pause a bot until we
# want it to start". The domain tier: what the queue keeps and hands out for a paused robot. What the person presses on
# the robot's line, its paused look, and the lead asked to tell a running robot to stop after its step, are tested
# through the band's mod tests: tools/prompt_queue/hooks/register.test.tsx.

# Seed: the chat, its two robots and their cards.
CHAT = "chat-1"
BOLT = "Bolt"
SPARKY = "Sparky"
ADD_THE_PAUSE_BUTTON = "Add the pause button"
WRITE_THE_SCENARIOS = "Write the scenarios"
WRITE_THE_CODE = "Write the code"
WRITE_THE_HAND_OUT_RULE = "Write the hand-out rule"


def queue_with_bolt_and_sparky(folder: Path) -> Queue:
    """CHAT's queue in sub-agent mode: BOLT's card ADD_THE_PAUSE_BUTTON, at WRITE_THE_SCENARIOS with WRITE_THE_CODE to
    come, and SPARKY's card WRITE_THE_HAND_OUT_RULE."""
    queue = Queue(CHAT, folder / QUEUE_FILE)
    queue.switch_sub_agent_mode_on()
    queue.new_bot(BOLT, "The queue band", [{"text": ADD_THE_PAUSE_BUTTON, "title": ADD_THE_PAUSE_BUTTON, "steps": [WRITE_THE_SCENARIOS, WRITE_THE_CODE]}])
    queue.new_bot(SPARKY, "Graph models", [{"text": WRITE_THE_HAND_OUT_RULE, "title": WRITE_THE_HAND_OUT_RULE}])
    return queue


def card_of(queue: Queue, robot: str) -> str:
    return queue.bot(robot).items[0].id


def step_at(queue: Queue, card: str) -> str:
    """The words of the step card stands at, its first step not done."""
    steps = queue.item(card).steps
    return steps.listed[steps.pointer]["text"]


# Story: Start And Pause Robot
# Actor: Person
with story("Start And Pause Robot"):
    with scenario("The person pauses a robot"):
        with given("Bolt is on step WRITE_THE_SCENARIOS of its card ADD_THE_PAUSE_BUTTON, with WRITE_THE_CODE still to come, and Sparky is working its own card"):
            self.queue = queue_with_bolt_and_sparky(Path(SPEC_FOLDERS.made()))
            self.handed = {BOLT: card_of(self.queue, BOLT), SPARKY: card_of(self.queue, SPARKY)}
            self.queue.item(self.handed[BOLT]).step(1).on()
        with when("the person pauses Bolt on its line in the queue band"):
            # Person -> bot.pause -> Bot.pause -> Queue.pause_robot
            self.queue.bot(BOLT).pause()
        with then("Bolt's line shows it paused, its card ADD_THE_PAUSE_BUTTON left at WRITE_THE_CODE"):
            expect(self.queue.paused_robots).to(equal([BOLT]))
            self.queue.item(self.handed[BOLT]).step(1).done()
            expect(step_at(self.queue, self.handed[BOLT])).to(equal(WRITE_THE_CODE))
        with and_("the queue hands Bolt no card, while Sparky goes on with its card"):
            # Band -> queue.hand_out -> Queue.hand_out -> Bot.is_paused
            handed_out = self.queue.hand_out(self.handed)
            expect([handed_out["cards"], handed_out["working"], handed_out["paused"]]).to(equal([[], [SPARKY], [BOLT]]))

    with scenario("The person starts a paused robot"):
        with given("Bolt is paused at step WRITE_THE_CODE of its card ADD_THE_PAUSE_BUTTON"):
            self.queue = queue_with_bolt_and_sparky(Path(SPEC_FOLDERS.made()))
            self.queue.item(card_of(self.queue, BOLT)).step(1).done()
            self.queue.bot(BOLT).pause()
        with when("the person starts Bolt on its line"):
            # Person -> bot.start -> Bot.start -> Queue.start_robot
            self.queue.bot(BOLT).start()
        with then("Bolt is handed ADD_THE_PAUSE_BUTTON at WRITE_THE_CODE, and its line shows it working"):
            handed_out = self.queue.hand_out({SPARKY: card_of(self.queue, SPARKY)})
            expect([card["text"] for card in handed_out["cards"]]).to(equal([ADD_THE_PAUSE_BUTTON]))
            expect(step_at(self.queue, card_of(self.queue, BOLT))).to(equal(WRITE_THE_CODE))
            expect(self.queue.paused_robots).to(equal([]))

    with scenario("A paused robot stays paused after a reload"):
        with given("the person has paused Bolt"):
            self.folder = Path(SPEC_FOLDERS.made())
            queue_with_bolt_and_sparky(self.folder).bot(BOLT).pause()
        with when("the chat restarts and its queue is read again"):
            self.queue = Queue(CHAT, self.folder / QUEUE_FILE)
        with then("Bolt's line still shows it paused, no sub-agent is started for Bolt's cards, and nobody is asked to check on Bolt"):
            expect(self.queue.bot(BOLT).is_paused).to(be_true)
            expect([card["bot"] for card in self.queue.hand_out({})["cards"]]).not_to(contain(BOLT))
