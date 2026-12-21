from __future__ import annotations

from expects import contain, end_with, equal, expect, raise_error, start_with

from cdd_guidance.practices.kanban.examples.strategy_examples import (
    BUG_FIX,
    HALF_WRITTEN,
    HALF_WRITTEN_FILE,
    NEW_THIN_SLICE,
    NEW_USER_STORY,
    PAY_BY_INVOICE,
    PAY_BY_INVOICE_INCREMENT,
    REGULATORY,
    WATERFALL,
)
from cdd_guidance.practices.kanban.queue_planning import QueuePlanning
from cdd_guidance.practices.kanban.strategy import Strategies, Strategy, StrategyNotKept, StrategyPartsMissing
from harness.agent_tools.agent_tools import AgentInstructions
from story_test import and_, given, scenario, story, then, when

# Epic: Order Work Using Bots and Queues
# Sub-epic: Plan Queue With Strategy
# Scenarios: plan_queue_with_strategy_story.test.md

# Story: List Strategies
# Actor: Lead
with story("List Strategies"):
    with scenario("The lead lists the strategies to choose from"):
        with given("CDD keeps the strategies NEW_USER_STORY and NEW_THIN_SLICE"):
            self.kept = Strategies()
            expect(self.kept.names).to(contain(NEW_USER_STORY, NEW_THIN_SLICE))
        with when("the lead lists the strategies"):
            self.listed = QueuePlanning().strategies()
        with then("the list names NEW_USER_STORY and says when it fits"):
            expect(self.listed).to(contain(f"{NEW_USER_STORY}: {self.kept.load(NEW_USER_STORY).when_it_fits}"))
        with and_("it says the lead does the work of NEW_USER_STORY with no bots"):
            expect(self.listed).to(contain("None. The lead works the stories itself"))
        with and_("it says one bot does the discovery of NEW_THIN_SLICE"):
            expect(self.listed).to(contain("Discovery: One bot for the whole slice"))

# Story: Read Strategy
# Actor: Lead
with story("Read Strategy"):
    with scenario("The lead reads the strategy that fits"):
        with given("CDD keeps the strategy BUG_FIX"):
            self.kept = Strategies().load(BUG_FIX)
        with when("the lead reads BUG_FIX"):
            self.read = QueuePlanning().strategy(BUG_FIX)
        with then("the lead gets the whole strategy"):
            expect(self.read).to(end_with(self.kept.text))
        with and_("the whole path of the file BUG_FIX is kept in, to link in the bots' instructions"):
            expect(self.read).to(start_with(f"File: {self.kept.file}"))
            expect(self.kept.file.is_absolute()).to(equal(True))
    with scenario("A strategy CDD does not keep is refused"):
        with given("CDD keeps the strategy NEW_USER_STORY, and none called WATERFALL"):
            expect(Strategies().names).to(contain(NEW_USER_STORY))
            expect(Strategies().names).not_to(contain(WATERFALL))
        with when("the lead reads WATERFALL"):
            self.reading = lambda: QueuePlanning().strategy(WATERFALL)
        with then("it is refused, naming the strategies there are"):
            expect(self.reading).to(raise_error(StrategyNotKept, contain(NEW_USER_STORY)))
    with scenario("A strategy that leaves out who does the work is refused"):
        with given("the file of the strategy HALF_WRITTEN says when it fits and its cards, but has no increment, context, bots, practices, checks, rules or change of strategy"):
            self.text = HALF_WRITTEN
        with when("the lead reads HALF_WRITTEN"):
            self.reading = lambda: Strategy(HALF_WRITTEN_FILE, self.text)
        with then("it is refused, naming each part that is missing"):
            expect(self.reading).to(raise_error(StrategyPartsMissing, end_with("Increment, Context, Bots, Practices, Tests, Checks, Rules, Change strategy when")))

# Story: Suggest Strategy For Goal
# Actor: Lead
with story("Suggest Strategy For Goal"):
    with scenario("The lead suggests one strategy before queuing a goal"):
        with given("CDD keeps the strategy NEW_THIN_SLICE"):
            expect(Strategies().names).to(contain(NEW_THIN_SLICE))
        with and_("the person sends the goal PAY_BY_INVOICE"):
            self.planning = QueuePlanning()
        with when("the lead asks how to suggest a strategy for it"):
            self.told = AgentInstructions.for_callable(QueuePlanning.suggest_strategy, self.planning).expand({"goal": PAY_BY_INVOICE}).instructions
        with then("the lead is told to pick one strategy for PAY_BY_INVOICE and say why it fits"):
            expect(self.told).to(contain("one strategy", PAY_BY_INVOICE, "why it fits"))
        with and_("to say exactly who does the work: the lead itself, or each bot by name with what it owns"):
            expect(self.told).to(contain("I work it myself", "each bot by name with what it owns"))
        with and_("to say what context is missing and how to get it"):
            expect(self.told).to(contain("what context is missing"))
        with and_("to wait for the person's yes when the goal takes several cards"):
            expect(self.told).to(contain("wait for their yes"))

# Story: Apply Agreed Strategy
# Actor: Lead
with story("Apply Agreed Strategy"):
    with scenario("The lead sets up the queue with the strategy the person agreed to"):
        with given("the person agreed to the strategy NEW_THIN_SLICE for the goal PAY_BY_INVOICE, delivered by the increment PAY_BY_INVOICE_INCREMENT"):
            self.planning = QueuePlanning()
        with when("the lead asks how to apply it"):
            self.told = AgentInstructions.for_callable(QueuePlanning.apply_strategy, self.planning).expand({"name": NEW_THIN_SLICE, "goal": PAY_BY_INVOICE, "increment": PAY_BY_INVOICE_INCREMENT}).instructions
        with then("the lead is told to get the strategy's context in before any card that needs it"):
            expect(self.told).to(contain("Context part", "before any card that needs it"))
        with and_("to put PAY_BY_INVOICE_INCREMENT and its stories on the story map before any card builds one"):
            expect(self.told).to(contain(PAY_BY_INVOICE_INCREMENT, "story-map.new_increment", "increment.add_story"))
        with and_("to queue only the cards up to the strategy's first proof"):
            expect(self.told).to(contain(NEW_THIN_SLICE, "only the cards up to the strategy's first proof"))
        with and_("to create only the bots that start now"):
            expect(self.told).to(contain("only the bots that can start now"))
        with and_("to link the strategy's file in the session's bot instructions"):
            expect(self.told).to(contain("robot-brief.md", "link to the strategy's file"))
        with then("the lead is told each card runs only the tests of what it changed, and to ask the person before the heavy and end-to-end specs of what a bot changed, once it has finished all its cards"):
            expect(self.told).to(contain("each card runs only the tests of what it changed", "finished all its cards, ask the person", "it changed, and no others"))

# Story: List Next Strategies
# Actor: Lead
with story("List Next Strategies"):
    with scenario("The lead finds what to change to when the work no longer fits"):
        with given("the work of BUG_FIX turns out to be new behaviour"):
            self.next = Strategies().load(NEW_USER_STORY)
        with when("the lead lists the next strategies of BUG_FIX"):
            self.listed = QueuePlanning().next_strategies(BUG_FIX)
        with then("the lead sees when to change from it"):
            expect(self.listed).to(contain("is really new behaviour"))
        with and_("NEW_USER_STORY with when it fits and who does its work"):
            expect(self.listed).to(contain(self.next.brief))
    with scenario("A strategy that links no other says only when to change"):
        with given("the strategy REGULATORY names no strategy to change to"):
            self.kept = Strategies().load(REGULATORY)
            expect(self.kept.next_names).to(equal([]))
        with when("the lead lists its next strategies"):
            self.listed = QueuePlanning().next_strategies(REGULATORY)
        with then("the lead sees only when to change from it"):
            expect(self.listed).to(equal(self.kept.part("Change strategy when")))
