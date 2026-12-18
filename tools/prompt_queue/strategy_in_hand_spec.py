"""Specs for the strategy a card names, kept in front of the lead as it cuts cards and of the robot each card is handed
to (story Cut Cards With Strategy In Hand, epic Plan Queue With Strategy). A card names its strategy on a line
``Strategy: <name>``; queue.new_item and bot.new answer that strategy's Cards and Rules unless the chat read it with
queue-planning.strategy since its last card was cut, and queue.hand_out names each card's strategy and its robot's other
open cards. The queue's file and the chat's record of what it read are kept in memory."""
from pathlib import Path

from expects import contain, equal, expect, have_key, start_with
from mamba import after, before, context, describe, it

import cdd_guidance.practices.kanban.strategy as strategy_module
import tools.prompt_queue.prompt_queue as prompt_queue_module
from cdd_guidance.practices.kanban.queue_planning import QueuePlanning
from cdd_guidance.practices.kanban.strategy import Strategies
from harness.installation.json_file import JsonFile, KeptJsonFile
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.prompt_queue.in_memory_json_file import InMemoryJsonFile
from tools.prompt_queue.prompt_queue import Queue

BUG_FIX = "bug-fix"
BUG_FIX_CARD = "Strategy: bug-fix. Level 2: the tree closes every open entry on a change."
SECOND_BUG_FIX_CARD = "Strategy: bug-fix. Level 2: the tree reads every file again on focus."
NO_STRATEGY_CARD = "Level 2: the band draws the robot's name twice."
UNKNOWN_STRATEGY_CARD = "Strategy: waterfall. Plan everything first."


def strategy_said(answer: dict) -> str:
    """What an answer says of the strategies of the cards it queued."""
    return answer["strategy"]


with describe(Queue):
    with before.all:
        prompt_queue_module.JsonFile = InMemoryJsonFile
        prompt_queue_module.KeptJsonFile = InMemoryJsonFile
        strategy_module.JsonFile = InMemoryJsonFile
        self.bug_fix = Strategies().load(BUG_FIX)

    with after.all:
        prompt_queue_module.JsonFile = JsonFile
        prompt_queue_module.KeptJsonFile = KeptJsonFile
        strategy_module.JsonFile = JsonFile

    with before.each:
        self.made = SPEC_FOLDERS.since()
        InMemoryJsonFile.forget_all()
        self.queue = Queue("chat-strategy", Path(SPEC_FOLDERS.made()) / "prompt-queue.json")

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that the lead cuts a card naming a strategy it has not read since its last card"):
        with before.each:
            self.queue.new_item("Write the scenarios", title="Write the scenarios")
            self.answer = self.queue.new_item(BUG_FIX_CARD, title="Keep open entries open")

        with it("answers the strategy's Cards"):
            expect(strategy_said(self.answer)).to(contain(self.bug_fix.part("Cards")))

        with it("answers the strategy's Rules"):
            expect(strategy_said(self.answer)).to(contain(self.bug_fix.part("Rules")))

        with it("names the whole path of the strategy's file"):
            expect(strategy_said(self.answer)).to(contain(str(self.bug_fix.file)))

        with it("still answers the new card's id"):
            expect(self.answer["id"]).to(equal(self.queue.prompts[-1].id))

    with context("that the lead read the strategy with queue-planning.strategy after its last card was cut"):
        with before.each:
            self.queue.new_item("Write the scenarios", title="Write the scenarios")
            QueuePlanning().strategy(BUG_FIX, chat="chat-strategy")
            self.answer = self.queue.new_item(BUG_FIX_CARD, title="Keep open entries open")

        with it("names the card's strategy"):
            expect(strategy_said(self.answer)).to(contain(BUG_FIX))

        with it("leaves out the strategy's Cards and Rules"):
            expect(strategy_said(self.answer)).not_to(contain(self.bug_fix.part("Rules")))

    with context("that the lead read the strategy before its last card was cut"):
        with before.each:
            QueuePlanning().strategy(BUG_FIX, chat="chat-strategy")
            self.queue.new_item("Write the scenarios", title="Write the scenarios")
            self.answer = self.queue.new_item(BUG_FIX_CARD, title="Keep open entries open")

        with it("answers the strategy's Cards and Rules again"):
            expect(strategy_said(self.answer)).to(contain(self.bug_fix.part("Rules")))

    with context("that the lead cuts a card naming no strategy"):
        with before.each:
            self.answer = self.queue.new_item(NO_STRATEGY_CARD, title="Draw the robot's name once")

        with it("still queues the card"):
            expect(self.queue.prompts[-1].text).to(equal(NO_STRATEGY_CARD))

        with it("tells the lead to name the card's strategy on a line of its own"):
            expect(strategy_said(self.answer)).to(contain("names no strategy", "Strategy: <name>"))

        with it("lists the strategies CDD keeps"):
            expect(strategy_said(self.answer)).to(contain(*Strategies().names))

    with context("that the lead cuts a card naming a strategy CDD does not keep"):
        with it("tells the lead the strategy is not kept and lists those that are"):
            answer = self.queue.new_item(UNKNOWN_STRATEGY_CARD, title="Plan everything first")
            expect(strategy_said(answer)).to(contain("waterfall", BUG_FIX))

    with context("that a robot already holds an open bug fix card"):
        with before.each:
            self.first = self.queue.new_bot("Graph", "the graph's reading", [{"text": BUG_FIX_CARD, "title": "Keep open entries open"}])["ids"][0]

        with context("and the lead gives it another"):
            with before.each:
                self.answer = self.queue.new_bot("Graph", "", [{"text": SECOND_BUG_FIX_CARD, "title": "Read files only when changed"}])

            with it("lists the open bug fix card the robot already holds"):
                expect(strategy_said(self.answer)).to(contain(f"[{self.first}] Keep open entries open"))

            with it("tells the lead to group the defects into themes and find the cause of each before cutting another"):
                expect(strategy_said(self.answer)).to(contain(self.bug_fix.before_second_card))

        with context("and that card is done"):
            with it("says nothing of a second card"):
                self.queue.item(self.first).done()
                answer = self.queue.new_bot("Graph", "", [{"text": SECOND_BUG_FIX_CARD, "title": "Read files only when changed"}])
                expect(strategy_said(answer)).not_to(contain(self.bug_fix.before_second_card))

        with context("and the lead gives another robot one"):
            with it("says nothing of a second card"):
                answer = self.queue.new_bot("Panel", "", [{"text": SECOND_BUG_FIX_CARD, "title": "Read files only when changed"}])
                expect(strategy_said(answer)).not_to(contain(self.bug_fix.before_second_card))

    with context("that the lead cuts two bug fix cards of its own in turn"):
        with it("lists the first when the second is cut"):
            first = self.queue.new_item(BUG_FIX_CARD, title="Keep open entries open")["id"]
            answer = self.queue.new_item(SECOND_BUG_FIX_CARD, title="Read files only when changed")
            expect(strategy_said(answer)).to(contain(f"[{first}] Keep open entries open", self.bug_fix.before_second_card))

    with context("that hands out a robot's card naming a strategy"):
        with before.each:
            ids = self.queue.new_bot("Graph", "the graph's reading", [{"text": BUG_FIX_CARD, "title": "Keep open entries open"}, {"text": NO_STRATEGY_CARD, "title": "Draw the robot's name once"}])["ids"]
            self.first, self.second = ids
            self.card = self.queue.hand_out({})["cards"][0]

        with it("names the card's strategy"):
            expect(self.card["strategy"]).to(equal(BUG_FIX))

        with it("names the whole path of the strategy's file"):
            expect(self.card["strategy_file"]).to(equal(str(self.bug_fix.file)))

        with it("names the robot's other open cards, to read for a cause they share"):
            expect(self.card["other_cards"]).to(equal([{"id": self.second, "title": "Draw the robot's name once"}]))

    with context("that hands out a card naming no strategy"):
        with it("names no strategy and no file"):
            self.queue.new_bot("Graph", "the graph's reading", [{"text": NO_STRATEGY_CARD, "title": "Draw the robot's name once"}])
            card = self.queue.hand_out({})["cards"][0]
            expect((card["strategy"], card["strategy_file"])).to(equal(("", "")))


with describe(QueuePlanning):
    with before.all:
        strategy_module.JsonFile = InMemoryJsonFile

    with after.all:
        strategy_module.JsonFile = JsonFile

    with before.each:
        InMemoryJsonFile.forget_all()

    with context("that a chat reads a strategy"):
        with it("still answers the whole strategy"):
            expect(QueuePlanning().strategy(BUG_FIX, chat="chat-strategy")).to(start_with("File: "))
