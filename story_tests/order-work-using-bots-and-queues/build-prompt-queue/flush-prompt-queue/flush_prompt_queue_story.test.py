from __future__ import annotations

import json
from pathlib import Path

from expects import equal, expect

from tools.prompt_queue.examples.prompt_queue_examples import RUN_THE_HEAVY_TIER, RUN_THE_UNIT_TIER, RUNS_THE_TIERS, SPARK, WRITE_THE_SCENARIOS, id_of, seed_queue_in
from tools.prompt_queue.prompt_queue import ARCHIVE_FOLDER
from story_test import and_, given, scenario, story, then, when
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# Epic: Order Work Using Bots and Queues
# Map: ../../../../.context/story-map.md#s-person----flush-prompt-queue
# Requested 2026-11-23 (the person): "add a flush button that does what I just asked when I click it, eg time stamped
# copy of queue file then delete finished bots". Changed 2026-12-08 (card c39d0e3391a5, a defect): flush takes off only
# the done cards, for the whole queue and for one robot, never an open card or a robot's theme.


def archived_texts(folder: Path) -> list[list[str]]:
    """The texts of the cards each copy in the queue archive holds."""
    return [[card["text"] for card in json.loads(saved.read_text(encoding="utf-8"))["prompts"]] for saved in sorted((folder / ARCHIVE_FOLDER).glob("*.json"))]


# Story: Flush Prompt Queue
# Actor: Person
with story("Flush Prompt Queue"):
    with scenario("Flush takes off only the finished cards, keeping every open card"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS (a), done, then RUN_THE_UNIT_TIER (b), given to SPARK, whose theme RUNS_THE_TIERS says it runs the test tiers"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.queue = seed_queue_in(self.folder, WRITE_THE_SCENARIOS)
            self.queue.item(id_of(self.queue, WRITE_THE_SCENARIOS)).done()
            self.queue.new_bot(SPARK, RUNS_THE_TIERS, [{"text": RUN_THE_UNIT_TIER, "title": RUN_THE_UNIT_TIER}])
        with when("the person flushes the queue"):
            # Prompt Queue mod flush button -> flushQueue -> queue.flush -> Queue.flush()
            self.queue.flush()
        with then("the queue holds only RUN_THE_UNIT_TIER, still given to SPARK, whose theme is still RUNS_THE_TIERS"):
            expect([[(card.text, card.robot) for card in self.queue.prompts], self.queue.themes]).to(equal([[(RUN_THE_UNIT_TIER, SPARK)], {SPARK: RUNS_THE_TIERS}]))
        with and_("the queue archive holds one copy, holding WRITE_THE_SCENARIOS"):
            expect(archived_texts(self.folder)).to(equal([[WRITE_THE_SCENARIOS]]))
    with scenario("Flush takes nothing off when no card is done"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS (a), then RUN_THE_UNIT_TIER (b), neither done"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.queue = seed_queue_in(self.folder, WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER)
        with when("the person flushes the queue"):
            self.queue.flush()
        with then("the queue still holds WRITE_THE_SCENARIOS, then RUN_THE_UNIT_TIER"):
            expect([card.text for card in self.queue.prompts]).to(equal([WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER]))
        with and_("the queue archive holds no copy"):
            expect(archived_texts(self.folder)).to(equal([]))
    with scenario("Flush one robot's finished cards, keeping its open cards and every other card"):
        with given("the chat's prompt queue holds WRITE_THE_SCENARIOS (a), done, then RUN_THE_UNIT_TIER (b) and RUN_THE_HEAVY_TIER, done, both given to SPARK"):
            self.folder = Path(SPEC_FOLDERS.made())
            self.queue = seed_queue_in(self.folder, WRITE_THE_SCENARIOS)
            self.queue.item(id_of(self.queue, WRITE_THE_SCENARIOS)).done()
            self.queue.new_bot(SPARK, RUNS_THE_TIERS, [{"text": RUN_THE_UNIT_TIER, "title": RUN_THE_UNIT_TIER}, {"text": RUN_THE_HEAVY_TIER, "title": RUN_THE_HEAVY_TIER}])
            self.queue.item(id_of(self.queue, RUN_THE_HEAVY_TIER)).done()
        with when("the person flushes SPARK on its line"):
            # Prompt Queue mod robot line flush button -> flushRobot -> bot.flush -> Bot.flush()
            self.queue.bot(SPARK).flush()
        with then("the queue holds WRITE_THE_SCENARIOS, then RUN_THE_UNIT_TIER"):
            expect([card.text for card in self.queue.prompts]).to(equal([WRITE_THE_SCENARIOS, RUN_THE_UNIT_TIER]))
        with and_("the queue archive holds one copy, holding RUN_THE_HEAVY_TIER"):
            expect(archived_texts(self.folder)).to(equal([[RUN_THE_HEAVY_TIER]]))
