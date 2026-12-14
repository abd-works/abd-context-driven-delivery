from pathlib import Path

from mamba import after, before, context, describe, it
from expects import equal, expect, raise_error

from harness.installation.data_class import data_of
from tools.prompt_queue.prompt_queue import BotKindUnknown, Queue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with describe("a robot's kind, strategic or tactical"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made())
        self.queue = Queue("chat-1", self.folder / "prompt-queue.json")
        self.queue.new_bot("Sparky", "Graph and practice models", [{"text": "Write the hand-out rule", "title": "Write the hand-out rule"}], kind="strategic")
        self.queue.new_bot("Scout", "The session board", [{"text": "Compare agent pools", "title": "Compare agent pools"}])

    with after.each:
        self.made.remove()

    with it("keeps the kind the lead gave the robot as it created it, beside its theme"):
        expect(self.queue.kinds).to(equal({"Sparky": "strategic"}))

    with it("holds no kind for a robot nobody gave one"):
        expect(self.queue.bot("Scout").kind).to(equal(""))

    with it("keeps the kind after a reload, so the robot is drawn the same after a restart"):
        expect(Queue("chat-1", self.folder / "prompt-queue.json").bot("sparky").kind).to(equal("strategic"))

    with it("brings each robot's kind in the queue's answer, so the band draws it"):
        expect(data_of(self.queue)["kinds"]).to(equal({"Sparky": "strategic"}))

    with context("that the lead gives a robot its kind as it starts it"):
        with before.each:
            self.answer = self.queue.bot(" scout").set_kind("Tactical ")

        with it("answers only that it worked"):
            expect(self.answer).to(equal({"ok": True}))

        with it("keeps the kind by the robot's name as the queue first spelled it, in lower case"):
            expect(self.queue.kinds).to(equal({"Sparky": "strategic", "Scout": "tactical"}))

        with it("takes the kind off when it is set to only spaces"):
            self.queue.bot("Scout").set_kind("  ")
            expect(self.queue.kinds).to(equal({"Sparky": "strategic"}))

    with it("refuses a kind that is neither strategic nor tactical, keeping the kind the robot had"):
        expect(lambda: self.queue.bot("Sparky").set_kind("clever")).to(raise_error(BotKindUnknown))
        expect(self.queue.bot("Sparky").kind).to(equal("strategic"))

    with it("refuses such a kind when the bot is created, queuing none of its cards"):
        expect(lambda: self.queue.new_bot("Bolt", "", [{"text": "Run the unit tier", "title": "Run the unit tier"}], kind="clever")).to(raise_error(BotKindUnknown))
        expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Write the hand-out rule", "Compare agent pools"]))

    with it("keeps the robot's kind when a later bot.new gives none"):
        self.queue.new_bot("Sparky", "", [{"text": "Run the unit tier", "title": "Run the unit tier"}])
        expect(self.queue.kinds).to(equal({"Sparky": "strategic"}))

    with it("keeps the robot's kind under its new name when it is renamed"):
        self.queue.bot("Sparky").rename("Spark")
        expect(self.queue.kinds).to(equal({"Spark": "strategic"}))

    with it("takes the robot's kind off when the robot is removed"):
        self.queue.bot("Sparky").remove()
        expect(self.queue.kinds).to(equal({}))

    with it("takes every robot's kind off when the lead clears the queue"):
        self.queue.clear()
        expect(self.queue.kinds).to(equal({}))

    with it("brings each robot's kind back when the queue is built again from a saved file"):
        saved = self.folder / "saved.json"
        self.queue.save_to_file(str(saved))
        self.queue.clear()
        self.queue.load_from_file(str(saved))
        expect(self.queue.kinds).to(equal({"Sparky": "strategic"}))
