"""Specs for the strategy a card names, kept in front of the lead as it cuts cards and of the robot each card is handed
to (story Cut Cards With Strategy In Hand, epic Plan Queue With Strategy). A card names its strategy on a line of its
own starting ``Strategy: <name>``; queue.new_item and bot.new answer that strategy's Cards and Rules unless the chat holds
it in hand, having read it with queue-planning.strategy or been given it with an earlier card since the chat started and
since the strategy's file last changed, and queue.hand_out names each card's strategy, or the strategy it names that is
not found, and its robot's other cards to work. The queue's file and the chat's record of what it read are kept in
memory."""
import json
import os
import shutil
import time
from pathlib import Path

from expects import contain, equal, expect, have_key, start_with
from mamba import after, before, context, describe, it

import cdd_guidance.practices.kanban.strategy as strategy_module
import tools.prompt_queue.prompt_queue as prompt_queue_module
from cdd_guidance.practices.kanban.queue_planning import QueuePlanning
from cdd_guidance.practices.kanban.strategy import STRATEGIES, Strategies, StrategyReadings
from harness.chat.chat import CHATS_FOLDER
from harness.installation.json_file import JsonFile, KeptJsonFile
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from tools.prompt_queue.in_memory_json_file import InMemoryJsonFile
from tools.prompt_queue.prompt_queue import Queue

BUG_FIX = "bug-fix"
BUG_FIX_CARD = "Strategy: bug-fix. Level 2: the tree closes every open entry on a change."
SECOND_BUG_FIX_CARD = "Strategy: bug-fix. Level 2: the tree reads every file again on focus."
NO_STRATEGY_CARD = "Level 2: the band draws the robot's name twice."
UNKNOWN_STRATEGY_CARD = "Strategy: waterfall. Plan everything first."
MISSPELT_STRATEGY_CARD = "Strategy: bugfix. Level 2: the tree reads every file again on focus."
IN_A_SENTENCE_CARD = "Level 5: say what a card means by Strategy: bug-fix when the words sit inside a sentence."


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

    with context("that the lead read the strategy before it cut other cards"):
        with before.each:
            QueuePlanning().strategy(BUG_FIX, chat="chat-strategy")
            self.queue.new_item("Write the scenarios", title="Write the scenarios")
            self.answer = self.queue.new_item(BUG_FIX_CARD, title="Keep open entries open")

        with it("leaves out the strategy's Cards and Rules, which the chat holds in hand"):
            expect(strategy_said(self.answer)).not_to(contain(self.bug_fix.part("Rules")))

    with context("that the lead cuts two cards of a strategy one call at a time"):
        with before.each:
            self.queue.new_item(BUG_FIX_CARD, title="Keep open entries open")
            self.answer = self.queue.new_item(SECOND_BUG_FIX_CARD, title="Read files only when changed")

        with it("leaves out the strategy's Cards and Rules on the second, given with the first"):
            expect(strategy_said(self.answer)).not_to(contain(self.bug_fix.part("Rules")))

        with it("names the strategy and the whole path of its file on the second"):
            expect(strategy_said(self.answer)).to(contain(BUG_FIX, str(self.bug_fix.file)))

    with context("that the chat started again after it was given a strategy"):
        with before.each:
            self.queue.new_item(BUG_FIX_CARD, title="Keep open entries open")
            self.queue.chat_started()
            self.answer = self.queue.new_item(SECOND_BUG_FIX_CARD, title="Read files only when changed")

        with it("answers the strategy's Cards again, whole"):
            expect(strategy_said(self.answer)).to(contain(self.bug_fix.part("Cards")))

        with it("answers the strategy's Rules again, whole"):
            expect(strategy_said(self.answer)).to(contain(self.bug_fix.part("Rules")))

    with context("that the queue's file was kept before a chat's strategies were kept in hand, with the time its last card was cut"):
        with before.each:
            self.file = Path(SPEC_FOLDERS.made()) / "old-prompt-queue.json"
            InMemoryJsonFile.put_text(self.file, json.dumps({"prompts": [{"id": "open00000001", "text": "Write the scenarios", "title": "Write the scenarios", "robot": "Gears"}], "themes": {"Gears": "The band's view"}, "last_card_cut": "2026-12-17T10:00:00+00:00"}))
            Queue("chat-strategy", self.file).new_item(BUG_FIX_CARD, title="Keep open entries open")
            self.saved = json.loads(InMemoryJsonFile.text_of(self.file))

        with it("leaves that time out of the file when it next saves the queue"):
            expect(self.saved).not_to(have_key("last_card_cut"))

        with it("keeps the cards it held and the new card in the same save"):
            expect([prompt["text"] for prompt in self.saved["prompts"]]).to(equal(["Write the scenarios", BUG_FIX_CARD]))

        with it("keeps each robot's theme in the same save"):
            expect(self.saved["themes"]).to(equal({"Gears": "The band's view"}))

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

    with context("that the lead cuts a card saying Strategy: only inside a sentence"):
        with it("tells the lead the card names no strategy"):
            answer = self.queue.new_item(IN_A_SENTENCE_CARD, title="Say what a strategy inside a sentence means")
            expect(strategy_said(answer)).to(contain("names no strategy"))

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
        with before.each:
            self.queue.new_bot("Graph", "the graph's reading", [{"text": NO_STRATEGY_CARD, "title": "Draw the robot's name once"}])
            self.card = self.queue.hand_out({})["cards"][0]

        with it("names no strategy and no file"):
            expect((self.card["strategy"], self.card["strategy_file"])).to(equal(("", "")))

        with it("says no strategy was not found"):
            expect(self.card["strategy_not_found"]).to(equal(""))

    with context("that hands out a card naming a strategy CDD does not keep"):
        with before.each:
            self.queue.new_bot("Graph", "the graph's reading", [{"text": MISSPELT_STRATEGY_CARD, "title": "Read files only when changed"}])
            self.card = self.queue.hand_out({})["cards"][0]

        with it("says the strategy the card names was not found"):
            expect(self.card["strategy_not_found"]).to(contain("bugfix"))

        with it("lists the strategies CDD keeps"):
            expect(self.card["strategy_not_found"]).to(contain(*Strategies().names))

    with context("that hands out a robot's card while its other cards wait on the person and on another chat"):
        with before.each:
            self.prior_chats = os.environ.get("CDD_CHATS_FOLDER")
            os.environ["CDD_CHATS_FOLDER"] = str(Path(SPEC_FOLDERS.made()) / "chats")
            (CHATS_FOLDER.path / "chat-2").mkdir(parents=True)
            ids = self.queue.new_bot("Graph", "the graph's reading", [{"text": BUG_FIX_CARD, "title": "Keep open entries open"}, {"text": NO_STRATEGY_CARD, "title": "Draw the robot's name once"}, {"text": SECOND_BUG_FIX_CARD, "title": "Read files only when changed"}, {"text": "Write the scenarios", "title": "Write the scenarios"}])["ids"]
            self.queue.item(ids[1]).wait_on_person()
            self.queue.item(ids[2]).wait_on_chat("chat-2")
            self.to_work = ids[3]
            self.card = self.queue.hand_out({})["cards"][0]

        with after.each:
            if self.prior_chats is None:
                os.environ.pop("CDD_CHATS_FOLDER", None)
            else:
                os.environ["CDD_CHATS_FOLDER"] = self.prior_chats

        with it("names only the other card to work"):
            expect(self.card["other_cards"]).to(equal([{"id": self.to_work, "title": "Write the scenarios"}]))


with describe(StrategyReadings):
    with before.all:
        strategy_module.JsonFile = InMemoryJsonFile

    with after.all:
        strategy_module.JsonFile = JsonFile

    with before.each:
        self.made = SPEC_FOLDERS.since()
        InMemoryJsonFile.forget_all()
        folder = Path(SPEC_FOLDERS.made())
        shutil.copy(STRATEGIES / f"{BUG_FIX}.md", folder / f"{BUG_FIX}.md")
        self.strategy = Strategies(folder).load(BUG_FIX)
        self.readings = StrategyReadings(folder / "chat")
        self.readings.read(BUG_FIX)

    with after.each:
        self.made.remove()

    with context("that the chat read a strategy"):
        with it("holds it in hand"):
            expect(self.readings.is_in_hand(self.strategy)).to(equal(True))

        with context("and the strategy's file changed since"):
            with it("no longer holds it in hand"):
                later = time.time() + 60
                os.utime(self.strategy.file, (later, later))
                expect(self.readings.is_in_hand(self.strategy)).to(equal(False))

        with context("and the chat started again since"):
            with it("no longer holds it in hand"):
                self.readings.forget()
                expect(self.readings.is_in_hand(self.strategy)).to(equal(False))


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
