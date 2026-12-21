from __future__ import annotations

from datetime import date

from expects import contain, equal, expect

from tools.prompt_queue.examples.prompt_queue_examples import RUN_THE_UNIT_TIER, WRITE_THE_SCENARIOS, WRITE_THE_STORIES, id_of, seed_queue, steps, steps_of
from story_test import and_, given, scenario, story, then, when

# Epic: Order Work Using Bots and Queues
# Map: ../../../../.context/story-map.md#s-person----accept-all-reviews
# Sub-epic: Nest Prompt Steps In Queue
# Scenarios: accept_all_reviews_story.test.md
# Requested 2026-12-11 (card f79fec4addf4): "accept all - per bot and at top --> accepts all reviews". Accept all takes
# only the [human review] and [review summary] steps reached; a card asking a decision itself stays the person's.

# Seed: the robots whose cards wait on the person.
BOLT = "Bolt"
SPARKY = "Sparky"
# Interaction: the reviews each card reaches, the step after Bolt's, and the card asking a decision itself.
LOOK_AT_THE_STORY_MAP = "[human review] Look at the story map"
RENDER_THE_MAP = "Render the map"
RUN_IT = "Run it"
LOOK_AT_THE_REPORT = "[human review] Look at the report"
MERGE_TO_MAIN = "[decision required] Merge to main now?"
# Interaction: what Accept all records on each review it approves.
ACCEPTED = "Accepted"


def _waiting_queue() -> tuple:
    """Bolt's WRITE_THE_SCENARIOS at LOOK_AT_THE_STORY_MAP, Sparky's RUN_THE_UNIT_TIER at LOOK_AT_THE_REPORT, and Bolt's
    card asking MERGE_TO_MAIN; answers the queue and the three cards' ids."""
    queue = seed_queue(WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER, MERGE_TO_MAIN)
    scenarios, unit_tier, merge = (id_of(queue, text) for text in (WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER, MERGE_TO_MAIN))
    queue.item(scenarios).assign(BOLT)
    queue.item(scenarios).set_steps(steps((WRITE_THE_STORIES, "done"), (LOOK_AT_THE_STORY_MAP, "pending"), (RENDER_THE_MAP, "pending")))
    queue.item(unit_tier).assign(SPARKY)
    queue.item(unit_tier).set_steps(steps((RUN_IT, "done"), (LOOK_AT_THE_REPORT, "pending")))
    queue.item(merge).assign(BOLT)
    return queue, scenarios, unit_tier, merge


def _waiting_items(queue) -> list[str]:
    """The id of each card a decision waits on, in queue order."""
    return [decision["item"] for decision in queue.waiting_decisions]


def _accepted(review: str) -> str:
    """review's text once Accept all approved it today."""
    return f'{review} — answered {date.today().isoformat()}: "{ACCEPTED}"'


# Story: Accept All Reviews
# Actor: Person
with story("Accept All Reviews"):
    with scenario("The person accepts every review of one robot"):
        with given("Bolt's WRITE_THE_SCENARIOS reached LOOK_AT_THE_STORY_MAP, Sparky's RUN_THE_UNIT_TIER reached LOOK_AT_THE_REPORT, and Bolt's card asks MERGE_TO_MAIN"):
            self.queue, self.scenarios, self.unit_tier, self.merge = _waiting_queue()
        with when("the person presses Accept all on Bolt's line in the queue band"):
            # Person -> band Accept all on the robot line -> bot.accept_reviews -> Bot.accept_reviews -> Queue.accept_reviews_of
            self.queue.bot(BOLT).accept_reviews()
        with then("LOOK_AT_THE_STORY_MAP is done, answered Accepted with today's date"):
            expect(steps_of(self.queue, WRITE_THE_SCENARIOS)[1]).to(equal({"text": _accepted(LOOK_AT_THE_STORY_MAP), "state": "done"}))
        with and_("WRITE_THE_SCENARIOS goes on to RENDER_THE_MAP"):
            expect(steps_of(self.queue, WRITE_THE_SCENARIOS)[2]["state"]).to(equal("in_progress"))
        with and_("Sparky's review still waits on the person"):
            expect(_waiting_items(self.queue)).to(contain(self.unit_tier))
        with and_("MERGE_TO_MAIN still waits on the person"):
            expect(_waiting_items(self.queue)).to(contain(self.merge))

    with scenario("The person accepts every review on the queue"):
        with given("Bolt's and Sparky's cards each wait on a review, and Bolt's card asks MERGE_TO_MAIN"):
            self.queue, self.scenarios, self.unit_tier, self.merge = _waiting_queue()
        with when("the person presses Accept all on the Outstanding decisions heading"):
            # Person -> band Accept all on Outstanding decisions -> queue.accept_reviews -> Queue.accept_reviews_of
            self.accepted = self.queue.accept_reviews()
        with then("both reviews are done, answered Accepted"):
            expect([steps_of(self.queue, WRITE_THE_SCENARIOS)[1]["text"], steps_of(self.queue, RUN_THE_UNIT_TIER)[1]["text"]]).to(
                equal([_accepted(LOOK_AT_THE_STORY_MAP), _accepted(LOOK_AT_THE_REPORT)]))
        with and_("each robot goes on with its card"):
            expect(steps_of(self.queue, WRITE_THE_SCENARIOS)[2]["state"]).to(equal("in_progress"))
        with and_("only MERGE_TO_MAIN still waits on the person"):
            expect(_waiting_items(self.queue)).to(equal([self.merge]))

    with scenario("Accept all names each review it leaves, and why"):
        with given("Sparky's card ++Run the unit tier++ was marked done while its step ++Run it++ and its review ++[human review] Look at the report++ were not"):
            self.queue = seed_queue(RUN_THE_UNIT_TIER)
            self.unit_tier = id_of(self.queue, RUN_THE_UNIT_TIER)
            self.queue.item(self.unit_tier).assign(SPARKY)
            self.queue.item(self.unit_tier).set_steps(steps((RUN_IT, "pending"), (LOOK_AT_THE_REPORT, "pending")))
            self.queue.item(self.unit_tier).done()
        with when("the person presses Accept all on the Outstanding decisions heading"):
            self.accepted = self.queue.accept_reviews()
        with then("++Look at the report++ is not accepted, and the band names it as left, because its card is marked done with step 1 before it not done"):
            expect(self.accepted["accepted"]).to(equal(0))
            expect(steps_of(self.queue, RUN_THE_UNIT_TIER)[1]["state"]).to(equal("pending"))
            expect([(left["item"], left["step"], left["why"]) for left in self.accepted["left"]]).to(equal([(self.unit_tier, 2, "its card is marked done, with step 1 before it not done")]))
