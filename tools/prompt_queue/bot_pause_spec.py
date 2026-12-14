from pathlib import Path

from mamba import after, before, context, describe, it
from expects import be_false, be_true, equal, expect, raise_error

from harness.installation.data_class import data_of
from tools.prompt_queue.prompt_queue import Queue, RobotNotFound
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with describe("a robot the person pauses"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made())
        self.queue = Queue("chat-1", self.folder / "prompt-queue.json")
        self.queue.switch_sub_agent_mode_on()
        self.queue.new_bot("Bolt", "The queue band", [{"text": "Add the pause button", "title": "Add the pause button", "steps": ["Write the scenarios", "Write the code"]}])
        self.queue.new_bot("Sparky", "Graph models", [{"text": "Write the hand-out rule", "title": "Write the hand-out rule"}])
        self.card = self.queue.bot("Bolt").next_item.id

    with after.each:
        self.made.remove()

    with it("is not paused until the person pauses it"):
        expect(self.queue.bot("Bolt").is_paused).to(be_false)

    with context("that the person paused it"):
        with before.each:
            self.answer = self.queue.bot(" bolt").pause()

        with it("answers only that it worked"):
            expect(self.answer).to(equal({"ok": True}))

        with it("is paused, matched with no regard to case"):
            expect(self.queue.bot("BOLT").is_paused).to(be_true)

        with it("is kept paused by the name the queue first spelled it"):
            expect(self.queue.paused_robots).to(equal(["Bolt"]))

        with it("is kept paused once when it is paused again"):
            self.queue.bot("Bolt").pause()
            expect(self.queue.paused_robots).to(equal(["Bolt"]))

        with it("stays paused after a reload, as after a chat restart"):
            expect(Queue("chat-1", self.folder / "prompt-queue.json").bot("Bolt").is_paused).to(be_true)

        with it("is named paused in the queue's answer, so the band shows it paused"):
            expect(data_of(self.queue)["paused_robots"]).to(equal(["Bolt"]))

        with it("is handed no card, while another robot is handed its own"):
            expect([card["bot"] for card in self.queue.hand_out({})["cards"]]).to(equal(["Sparky"]))

        with it("is listed paused by the hand-out"):
            expect(self.queue.hand_out({})["paused"]).to(equal(["Bolt"]))

        with it("is not counted working on the card it was handed, so it counts against none of the robots running at once"):
            expect(self.queue.hand_out({"Bolt": self.card})["working"]).to(equal([]))

        with it("keeps its card at the step it stands at"):
            expect([step["state"] for step in self.queue.item(self.card).record["steps"]]).to(equal(["pending", "pending"]))

        with it("stays paused under its new name when it is renamed"):
            self.queue.bot("Bolt").rename("Bolt Two")
            expect(self.queue.paused_robots).to(equal(["Bolt Two"]))

        with it("is no longer paused once it is removed"):
            self.queue.bot("Bolt").remove()
            expect(self.queue.paused_robots).to(equal([]))

        with it("is no longer paused once the lead clears the queue"):
            self.queue.clear()
            expect(self.queue.paused_robots).to(equal([]))

        with context("that the person started it again"):
            with before.each:
                self.answer = self.queue.bot("Bolt").start()

            with it("answers only that it worked"):
                expect(self.answer).to(equal({"ok": True}))

            with it("is no longer paused"):
                expect(self.queue.bot("Bolt").is_paused).to(be_false)

            with it("is handed its card to work again"):
                expect([card["id"] for card in self.queue.hand_out({})["cards"] if card["bot"] == "Bolt"]).to(equal([self.card]))

    with it("refuses to pause a name no robot on the queue has, naming it"):
        expect(lambda: self.queue.bot("Rivet").pause()).to(raise_error(RobotNotFound, "Rivet is no robot on the queue: pause one of Bolt, Sparky"))

    with it("keeps nothing paused for a name no robot has, so a robot created later with it does not start paused"):
        try:
            self.queue.bot("Rivet").pause()
        except RobotNotFound:
            pass
        expect(self.queue.paused_robots).to(equal([]))

    with it("starting a robot that is not paused leaves it as it was"):
        self.queue.bot("Sparky").start()
        expect(self.queue.paused_robots).to(equal([]))
