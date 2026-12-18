import json

import os
import time
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from mamba import after, context, describe, it, before, description
from expects import contain, expect, equal, match, raise_error

from harness.chat.chat import CHATS_FOLDER
from harness.installation.data_class import data_of
from harness.installation.json_file import JsonFile, KeptJsonFile
import tools.prompt_queue.prompt_queue as prompt_queue_module
from tools.prompt_queue.in_memory_json_file import InMemoryJsonFile
from harness.chat.chat import ChatNotConnectedError
from space.session.spec_support.spec_folders import SPEC_FOLDERS
def stored_json(path):
    return InMemoryJsonFile.json_of(path)


def text_of(path) -> str:
    return InMemoryJsonFile.text_of(path)


def put_text(path, text: str) -> None:
    InMemoryJsonFile.put_text(path, text)


from tools.prompt_queue.prompt_queue import AnswerEmpty, CardSubjectUnknown, DecisionNotWaiting, ChatIdNotAnId, ChatNotKnown, FullRunTiersUnknown, HumanStepIsThePersons, ItemTextEmpty, ItemTitleMissing, NoPromptsToSend, PromptNotQueued, PromptsSentToOwnChat, Queue, QueueFileUnreadable, RobotNotNamed, SavedOverHandoffQueue, SavedQueueNotFound, StepNotPlanned, StepStateUnknown



# The state the Claude app puts before a message sent while a board viewer is open: the viewer's live state, not
# anything the person typed.
VIEWER_STATE = (
    '<artifact-view-context artifact="c9a2df8e-628d-4905-9380-d29f23b38f13">\n'
    '{"context":{"mode":"board","dirty":false,"selected":[],"viewport":{"x":-4,"y":-11,"w":468,"h":1475}}}\n'
    "(The JSON line above is this viewer's live state in the artifact, not typed by the user.)\n"
    "<artifact-content-authored-by-others/>\n"
    "</artifact-view-context>"
)

with describe(Queue):
    # The queue's files are kept in memory: the real file's lock, swap and damaged-file behaviour are in prompt_queue_heavy_spec.py.
    with before.all:
        prompt_queue_module.JsonFile = InMemoryJsonFile
        prompt_queue_module.KeptJsonFile = InMemoryJsonFile

    with after.all:
        prompt_queue_module.JsonFile = JsonFile
        prompt_queue_module.KeptJsonFile = KeptJsonFile

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with before.each:
        self.made = SPEC_FOLDERS.since()
        InMemoryJsonFile.forget_all()
        from pathlib import Path

        self.folder = Path(SPEC_FOLDERS.made())
        self.queue = Queue("chat-1", self.folder / "prompt-queue.json")
        self.queue.new_item("Write the scenarios", title="Write the scenarios")
        self.queue.new_item("Run the unit tier", title="Run the unit tier")

    with it("queues each item in order"):
        expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier"]))

    with it("queues an item with the steps planned for it in the same call, each not started"):
        self.queue.new_item("Run the heavy tier", steps=["Run the specs", "Fix what fails"], title="Run the heavy tier")
        expect([(step["text"], step["state"]) for step in self.queue.prompts[-1].record["steps"]]).to(equal([("Run the specs", "pending"), ("Fix what fails", "pending")]))

    with it("answers only that it worked, the new item's id and what the lead is told of its strategy when it queues an item"):
        answer = self.queue.new_item("Run the heavy tier", title="Run the heavy tier")
        expect(sorted(answer)).to(equal(["id", "ok", "strategy"]))

    with it("refuses an item whose text is only spaces, queuing nothing"):
        expect(lambda: self.queue.new_item("   ", title="Nothing")).to(raise_error(ItemTextEmpty))
        expect(len(self.queue.prompts)).to(equal(2))

    # Card 464bc569a503: the person reads each card and decision at a glance by a real title of its own, opening it for
    # the rest: a title cut from the card's text read as an abbreviation of it.
    with context("that the band shows each card by its title"):
        with it("titles a card queued with a title by that title"):
            self.queue.new_item("Run the heavy tier and fix what fails. Then report.", title="Run the heavy tier")
            expect(self.queue.prompts[-1].title).to(equal("Run the heavy tier"))

        # Card a58efe10aa96: the person kept seeing untitled cards on the band.
        with it("refuses a card queued with no title, naming its text, and queues nothing"):
            expect(lambda: self.queue.new_item("Run the heavy tier and fix what fails.", title="")).to(raise_error(ItemTitleMissing, contain("Run the heavy tier and fix what fails.")))
            expect(len(self.queue.prompts)).to(equal(2))

        with it("refuses a bot's card given no title, and queues none of the bot's cards"):
            expect(lambda: self.queue.new_bot("Bolt", "", [{"text": "Write the stories", "title": "Stories"}, {"text": "Run the heavy tier"}])).to(raise_error(ItemTitleMissing, contain("Run the heavy tier")))
            expect(len(self.queue.prompts)).to(equal(2))

        with it("refuses an interruption filed with no title, filing nothing"):
            goal = self.queue.prompts[0].id
            expect(lambda: self.queue.item(goal).add_interruption("colour the path", title="")).to(raise_error(ItemTitleMissing, contain("colour the path")))
            expect("steps" in self.queue.prompts[0].record).to(equal(False))

        with it("cuts a long title from the person's words at a whole word, ending with an ellipsis"):
            self.queue.queue_once("handoff-1.md", ["Draw the story tree path in its own colour, set apart from the question and the rest of the text"])
            expect(self.queue.prompts[-1].title).to(equal("Draw the story tree path in its own colour, set apart from…"))

        with it("titles each card queued from a handoff's steps by its words"):
            self.queue.queue_once("handoff-1.md", ["Read this handoff", "Run the unit tier"])
            expect([prompt.title for prompt in self.queue.prompts[-2:]]).to(equal(["Read this handoff", "Run the unit tier"]))

        with it("titles a card split off an interruption filed before titles were asked for by its words, without the mark"):
            goal = self.queue.prompts[0].id
            self.queue.item(goal).set_steps([{"text": "[interruption] colour the path", "state": "pending"}])
            self.queue.item(goal).split()
            expect(self.queue.prompts[1].title).to(equal("colour the path"))

        with it("leaves every card titled, whichever way it was made"):
            goal = self.queue.prompts[0].id
            self.queue.new_item("Run the heavy tier", title="Run the heavy tier")
            self.queue.new_bot("Bolt", "", [{"text": "Write the stories", "title": "Stories"}])
            self.queue.queue_once("handoff-1.md", ["Read this handoff"])
            self.queue.ask_full_run(["unit"])
            self.queue.item(goal).add_interruption("colour the path", title="Colour the path")
            self.queue.item(goal).split()
            expect([prompt.title for prompt in self.queue.prompts[2:] if not prompt.title]).to(equal([]))

        with it("keeps a long title whole, on one line"):
            self.queue.new_item("Draw the path", title="Draw the story tree path in its own colour,\n set apart from the question and the rest of the decision's text")
            expect(self.queue.prompts[-1].title).to(equal("Draw the story tree path in its own colour, set apart from the question and the rest of the decision's text"))

        with it("gives a card already queued the title it is given"):
            self.queue.item(self.queue.prompts[0].id).set_title("Write the scenarios of the queue band")
            expect(Queue("chat-1", self.folder / "prompt-queue.json").prompts[0].title).to(equal("Write the scenarios of the queue band"))

        with it("takes a card's title off when it is given one of no words"):
            self.queue.item(self.queue.prompts[0].id).set_title("Write the scenarios")
            self.queue.item(self.queue.prompts[0].id).set_title("   ")
            expect(self.queue.prompts[0].title).to(equal(""))

        with it("answers only that it worked when it titles a card"):
            expect(self.queue.item(self.queue.prompts[0].id).set_title("Write the scenarios")).to(equal({"ok": True}))

        with it("titles a card split off its goal by the title its interruption was filed with"):
            self.queue.item(self.queue.prompts[0].id).add_interruption("The path in a decision is hard to see; colour it.", title="Colour the path")
            self.queue.item(self.queue.prompts[0].id).split()
            expect(self.queue.prompts[1].title).to(equal("Colour the path"))

        with it("titles the full-run card the person asks for"):
            self.queue.ask_full_run(["unit", "heavy"])
            expect(self.queue.prompts[-1].title).to(equal("Run the whole unit and heavy tiers and fix what fails"))

        with it("titles each card a bot is created with by the title given"):
            self.queue.new_bot("Bolt", "", [{"text": "Write the stories of the queue band, each rule one story.", "title": "Queue band stories"}])
            expect(self.queue.prompts[-1].title).to(equal("Queue band stories"))

        with it("keeps the title an interruption is filed with on its step"):
            self.queue.item(self.queue.prompts[0].id).add_interruption("The path in a decision is hard to see; colour it.", title="Colour the path")
            expect(self.queue.prompts[0].listed_steps[-1]["title"]).to(equal("Colour the path"))

        # Card 4249e9da5ee9, 2026-12-10: titled with item.set_title, the done card read "(untitled)" after item-step.back
        # on it. Every operation that rewrites a card keeps the title it was given.
        with context("that the card is titled, then changed"):
            with before.each:
                self.titled = self.queue.prompts[0].id
                self.queue.item(self.titled).set_steps([{"text": "Read the epic", "state": "done"}, {"text": "Write them", "state": "done"}, {"text": "[human review] Look at them.", "state": "pending"}])
                self.queue.item(self.titled).set_title("Write the scenarios of the queue band")

            def title_after(self, change):
                change(self.queue.item(self.titled))
                return next(prompt.title for prompt in Queue("chat-1", self.folder / "prompt-queue.json").prompts if prompt.id == self.titled)

            # The cause, 2026-12-10: the dev lane's server ran graph-fixes code from before titles, whose record wrote
            # only the keys it knew, so its write stripped the title the stable lane's server gave the card.
            with it("writes back as it read them the keys of a card it does not keep itself, as a field a newer server added"):
                held = self.queue._file.read()
                held["prompts"][0]["shown_as"] = "the band's own field"
                self.queue._file.write(held)
                self.queue.item(self.titled).step(0).back()
                expect(Queue("chat-1", self.folder / "prompt-queue.json")._file.read()["prompts"][0]["shown_as"]).to(equal("the band's own field"))

            with it("keeps its title through a step back on the card once done"):
                expect(self.title_after(lambda item: (item.done(), item.step(2).back()))).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through a step back with no number"):
                expect(self.title_after(lambda item: item.step(0).back())).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through a step done"):
                expect(self.title_after(lambda item: item.step(1).done())).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through opening it again once done"):
                expect(self.title_after(lambda item: (item.done(), item.reopen()))).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through marking it done"):
                expect(self.title_after(lambda item: item.done())).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through the person's answer to its decision"):
                expect(self.title_after(lambda item: item.answer(3, "Yes, they read well"))).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through the person's tick of its review"):
                expect(self.title_after(lambda item: item.step(3).review_done())).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through an edit of its text"):
                expect(self.title_after(lambda item: item.edit("Write every scenario of the queue band"))).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through new steps"):
                expect(self.title_after(lambda item: item.set_steps([{"text": "Read the epic", "state": "pending"}]))).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through a step added"):
                expect(self.title_after(lambda item: item.add_step("Validate them"))).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through an interruption filed and split off it"):
                expect(self.title_after(lambda item: (item.add_interruption("Colour the path", title="Colour the path"), item.split()))).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through a step removed"):
                expect(self.title_after(lambda item: item.step(1).remove())).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through a move"):
                expect(self.title_after(lambda item: item.move(1))).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through being given to a robot"):
                expect(self.title_after(lambda item: item.assign("Sparky"))).to(equal("Write the scenarios of the queue band"))

            with it("keeps its title through waiting on the person and then not"):
                expect(self.title_after(lambda item: (item.wait_on_person(), item.stop_waiting()))).to(equal("Write the scenarios of the queue band"))


        with it("shows a card closed to its title until the person opens it"):
            expect(self.queue.prompts[0].is_open).to(equal(False))

        with it("keeps a card open once the person opens it"):
            self.queue.item(self.queue.prompts[0].id).set_open(True)
            expect(Queue("chat-1", self.folder / "prompt-queue.json").prompts[0].is_open).to(equal(True))

        with it("closes a card to its title again when the person closes it"):
            self.queue.item(self.queue.prompts[0].id).set_open(True)
            self.queue.item(self.queue.prompts[0].id).set_open(False)
            expect(self.queue.prompts[0].is_open).to(equal(False))

        with context("with a decision waiting on the card"):
            with before.each:
                self.goal = self.queue.prompts[0].id
                self.queue.item(self.goal).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[human review] Look at the story map. Check each epic reads as a goal.", "state": "pending"}])

            with it("keeps no title for a decision whose step was given none, closed"):
                expect([(decision["title"], decision["is_open"]) for decision in self.queue.waiting_decisions]).to(equal([("", False)]))

            with it("titles the decision by the title its step is given, its question in one line"):
                self.queue.item(self.goal).step(2).set_title("Does each epic read as a goal?")
                expect(self.queue.waiting_decisions[0]["title"]).to(equal("Does each epic read as a goal?"))

            with it("titles the decision by the title its step was planned with"):
                self.queue.item(self.goal).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[human review] Look at the story map.", "state": "pending", "title": "Is the story map right?"}])
                expect(self.queue.waiting_decisions[0]["title"]).to(equal("Is the story map right?"))

            with it("titles a review summary's decision by the title it was added with"):
                self.queue.item(self.goal).add_step("[review summary] No problems found in the band's draw.", title="No problems found")
                expect([decision["title"] for decision in self.queue.waiting_decisions if decision["step"] == 3]).to(equal(["No problems found"]))

            with it("titles a card's own decision by the card's title"):
                other = self.queue.prompts[1].id
                self.queue.item(other).edit("[decision required] Merge to main now?")
                self.queue.item(other).set_title("Merge to main now?")
                expect([decision["title"] for decision in self.queue.waiting_decisions if decision["item"] == other]).to(equal(["Merge to main now?"]))

            with it("keeps the decision open once the person opens it"):
                self.queue.item(self.goal).set_decision_open(2, True)
                expect(Queue("chat-1", self.folder / "prompt-queue.json").waiting_decisions[0]["is_open"]).to(equal(True))

            with it("refuses opening a decision that does not wait"):
                expect(lambda: self.queue.item(self.goal).set_decision_open(1, True)).to(raise_error(DecisionNotWaiting))

    with context("with a card that is the one open card for slow calls"):
        with it("should keep what it is about, and say so when the queue is checked"):
            made = self.queue.new_item("Edits wait behind a read", title="Find why edits wait", about="slow-calls")
            expect([self.queue.item(made["id"]).about, self.queue.show().count("Find why edits wait (about slow-calls)")]).to(equal(["slow-calls", 1]))

        with it("should keep it on a card given to a bot, and take it off again"):
            made = self.queue.new_bot("Bolt", "", [{"text": "Edits wait", "title": "Edits wait", "about": "slow-calls"}])["ids"][0]
            before = self.queue.item(made).about
            self.queue.item(made).set_about("")
            expect([before, self.queue.item(made).about]).to(equal(["slow-calls", ""]))

        with it("should refuse a card about anything no card is found by"):
            expect(lambda: self.queue.new_item("Edits wait", title="Edits wait", about="slow edits")).to(raise_error(CardSubjectUnknown, contain("slow-calls or server-memory")))

    with context("that the agent checks the queue with queue.show, its first card done"):
        with before.each:
            self.queue.prompts[0].done()
            self.queue.new_item("Run the heavy tier", steps=["Run the specs", "Fix what fails"], title="Run the heavy tier")
            self.heavy = self.queue.prompts[-1].id

        with it("answers how many cards are done and which card is next"):
            expect(self.queue.show().splitlines()[0]).to(contain("1 done", f"next [{self.queue.prompts[1].id}]"))

        with it("answers one line for each open card, its id and its text"):
            expect(self.queue.show()).to(contain(f"[{self.queue.prompts[1].id}] Run the unit tier"))

        with it("answers each open card by its title, not the start of its text"):
            self.queue.new_item("[sent back] The person sent back step 2 of card [abc]: a long text", title="Act on the answer")
            expect(self.queue.show()).to(contain(f"[{self.queue.prompts[-1].id}] Act on the answer"))

        with it("answers no line for a done card"):
            expect(self.queue.show()).not_to(contain("Write the scenarios"))

        with it("answers no steps of a card none of whose steps is under way"):
            expect(self.queue.show()).not_to(contain("Run the specs"))

        with context("with a step of a card under way"):
            with before.each:
                self.queue.item(self.heavy).step(1).done()

            with it("answers that card's steps, each with its state"):
                expect(self.queue.show()).to(contain("✓ Run the specs", "→ Fix what fails"))

        with it("answers the whole queue, every card with its steps, to queue.show_whole"):
            expect([prompt.id for prompt in self.queue.show_whole().prompts]).to(equal([prompt.id for prompt in self.queue.prompts]))

    # Card 637f5cd9a177: Claude Code cuts a tool's answer off past about 100,000 characters, so a long queue reached the
    # band as text it could not read, and the queue never turned on. The band reads it in segments cut by size.
    with context("that the queue is longer than one tool's answer may be"):
        with before.each:
            for number in range(2):
                self.queue.new_item(f'Card {number}: "a\\b" … ' * 3000, title=f"Card {number}")
            self.first = self.queue.show_segment(1)
            self.segments = [self.queue.show_segment(number) for number in range(1, self.first["count"] + 1)]

        with it("answers it in several segments"):
            expect(self.first["count"] > 1).to(equal(True))

        with it("answers segments whose texts, joined in order, are the whole queue"):
            expect(json.loads("".join(segment["text"] for segment in self.segments))).to(equal(data_of(self.queue.show_whole())))

        with it("answers every segment short enough for Claude Code to pass on whole, its quotes escaped"):
            expect(max(len(json.dumps(segment)) for segment in self.segments) < 100_000).to(equal(True))

        with it("gives the segments of one queue one version"):
            expect(len({segment["version"] for segment in self.segments})).to(equal(1))

        with it("gives a queue changed since another version, so segments of two queues are never joined"):
            self.queue.prompts[0].done()
            expect(self.queue.show_segment(1)["version"]).not_to(equal(self.first["version"]))

        with it("answers a segment past the last with no text, as when the queue grew shorter between two reads"):
            expect(self.queue.show_segment(self.first["count"] + 1)["text"]).to(equal(""))

    with it("answers a short queue in one segment"):
        expect(self.queue.show_segment(1)["count"]).to(equal(1))

    with it("answers only that it worked when an item is changed"):
        expect(self.queue.prompts[0].done()).to(equal({"ok": True}))

    with it("holds the items given to no bot as its own items"):
        self.queue.prompts[0].assign("Bolt")
        expect([item.text for item in self.queue.items]).to(equal(["Run the unit tier"]))

    with it("holds each bot with the items given to it"):
        self.queue.prompts[0].assign("Bolt")
        expect([(bot.name, [item.text for item in bot.items]) for bot in self.queue.bots]).to(equal([("Bolt", ["Write the scenarios"])]))

    with it("keeps a prompt the agent marks done in its place, marked done, so the person sees it finish"):
        first = self.queue.prompts[0]
        self.queue.item(first.id).done()
        expect([(prompt.text, prompt.is_done) for prompt in self.queue.prompts]).to(equal([("Write the scenarios", True), ("Run the unit tier", False)]))

    with it("takes nothing off when no prompt is done, so a flush never throws away the work still to do"):
        self.queue.flush()
        expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier"]))

    with it("keeps no copy in the queue archive when flush takes nothing off"):
        self.queue.flush()
        expect((self.folder / "queue-archive").exists()).to(equal(False))

    with it("keeps the robot a prompt is assigned to on the queue, so its robot's queue comes back after a reload"):
        self.queue.item(self.queue.prompts[0].id).assign("Bolt")
        expect([prompt.robot for prompt in self.queue.prompts]).to(equal(["Bolt", ""]))

    with it("takes a prompt off its robot when it is assigned to no robot"):
        first = self.queue.prompts[0].id
        self.queue.item(first).assign("Bolt")
        self.queue.item(first).assign("")
        expect("robot" in self.queue.prompts[0].record).to(equal(False))

    with it("gives a card a robot already on the queue by its first spelling, matching the name with no regard to case or outer spaces"):
        first, second = (prompt.id for prompt in self.queue.prompts)
        self.queue.item(first).assign("Bolt")
        self.queue.item(second).assign("  bOLT ")
        expect([prompt.robot for prompt in self.queue.prompts]).to(equal(["Bolt", "Bolt"]))

    with context("that the lead gives a robot its theme"):
        with before.each:
            self.queue.item(self.queue.prompts[0].id).assign("Bolt")
            self.queue.bot("Bolt").set_theme("  Whiteboard class diagram arrows  ")

        with it("keeps the robot's theme on the queue, one sentence beside the robot's name"):
            expect(self.queue.themes).to(equal({"Bolt": "Whiteboard class diagram arrows"}))

        with it("keeps the theme after a reload, so the robot's theme comes back with its cards"):
            expect(Queue("chat-1", self.folder / "prompt-queue.json").themes).to(equal({"Bolt": "Whiteboard class diagram arrows"}))

        with it("gives the theme to the robot as the queue first spelled it, matching the name with no regard to case or outer spaces"):
            self.queue.bot(" bOLT").set_theme("Arrow routing")
            expect(self.queue.themes).to(equal({"Bolt": "Arrow routing"}))

        with it("takes the robot's theme off when it is set to only spaces"):
            self.queue.bot("Bolt").set_theme("  ")
            expect(self.queue.themes).to(equal({}))

        with it("keeps a theme given on several lines as one line, so the robot's row stays one line"):
            self.queue.bot("Bolt").set_theme("line one\n  line two\r\n")
            expect(self.queue.themes).to(equal({"Bolt": "line one line two"}))

        with it("refuses a theme for a robot with no name, keeping every theme"):
            expect(lambda: self.queue.bot("   ").set_theme("nobody")).to(raise_error(RobotNotNamed))
            expect(self.queue.themes).to(equal({"Bolt": "Whiteboard class diagram arrows"}))

    with it("gives a card the spelling of a robot the queue holds only a theme for, matching the name with no regard to case"):
        self.queue.bot("Gizmo").set_theme("Files menu")
        self.queue.item(self.queue.prompts[0].id).assign(" gizmo")
        expect(self.queue.prompts[0].robot).to(equal("Gizmo"))

    with it("holds no theme for a robot nobody gave one"):
        expect(self.queue.themes).to(equal({}))

    with it("reopens a done prompt so it runs again, its steps not started"):
        first = self.queue.prompts[0].id
        self.queue.item(first).set_steps([{"text": "Write them", "state": "done"}])
        self.queue.item(first).done()
        self.queue.item(first).reopen()
        expect((self.queue.prompts[0].is_done, self.queue.prompts[0].listed_steps)).to(equal((False, [{"text": "Write them", "state": "pending"}])))

    with it("leaves every other item's done state and steps as they were when one item is edited or given a task"):
        first, second = (prompt.id for prompt in self.queue.prompts)
        self.queue.item(first).set_steps([{"text": "Read the epic", "state": "done"}, {"text": "Write them", "state": "done"}])
        self.queue.item(first).done()
        self.queue.item(second).edit("Run the unit tier again")
        self.queue.item(second).add_step("Run the heavy tier too")
        held = self.queue.item(first)
        expect([held.is_done, held.listed_steps]).to(equal([True, [{"text": "Read the epic", "state": "done"}, {"text": "Write them", "state": "done"}]]))

    with it("refuses to mark done a prompt the queue does not hold"):
        expect(lambda: self.queue.item("gone").done()).to(raise_error(PromptNotQueued))

    with it("names the chat whose queue it read and the prompts that queue holds, when it refuses one it does not hold"):
        held = ", ".join(prompt.id for prompt in self.queue.prompts)
        expect(lambda: self.queue.item("gone").done()).to(raise_error(PromptNotQueued, f"no prompt 'gone' is on the queue of chat chat-1, which holds {held}"))

    with it("says when a prompt was taken off the queue, when it refuses one the archive holds"):
        removed = self.queue.prompts[0].id
        self.queue.item(removed).remove()
        expect(lambda: self.queue.item(removed).done()).to(raise_error(PromptNotQueued, contain(f"{removed} was taken off the queue at ")))

    with context("that the person flushes the queue"):
        with before.each:
            self.queue.item(self.queue.prompts[0].id).assign("Bolt")
            self.queue.bot("Bolt").set_theme("Writes the scenarios")
            self.queue.item(self.queue.prompts[0].id).done()
            self.taken = self.queue.prompts[0].id
            self.flushed = self.queue.flush()

        with it("takes off only the finished cards, keeping every open card"):
            expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Run the unit tier"]))

        with it("keeps every bot's theme"):
            expect(self.queue.themes).to(equal({"Bolt": "Writes the scenarios"}))

        with it("keeps a copy of the cards it took off, as JSON in the chat's queue archive"):
            archived = [stored_json(saved) for saved in (self.folder / "queue-archive").glob("*.json")]
            expect([[prompt["text"] for prompt in copy["prompts"]] for copy in archived]).to(equal([["Write the scenarios"]]))

        with it("answers only that it worked"):
            expect(self.flushed).to(equal({"ok": True}))

        with it("still says when a flushed prompt was taken off, when it refuses it"):
            expect(lambda: self.queue.item(self.taken).done()).to(raise_error(PromptNotQueued, contain(f"{self.taken} was taken off the queue at ")))

    with context("that the lead clears the queue"):
        with before.each:
            self.queue.item(self.queue.prompts[0].id).done()
            self.before_clear = stored_json((self.folder / "prompt-queue.json"))
            self.cleared = self.queue.clear()
            self.copies = sorted((self.folder / "queue-archive").glob("prompt-queue-*.json"))

        with it("keeps a copy of the whole queue file as it stood, named for when, in the chat's queue archive"):
            expect([stored_json(saved) for saved in self.copies]).to(equal([self.before_clear]))

        with it("names the copy prompt-queue and the time it was cleared"):
            expect(self.copies[0].name).to(match(r"^prompt-queue-\d{8}T\d{6}Z\.json$"))

        with it("empties the queue, every item, open or done, and every bot's theme"):
            expect([self.queue.prompts, self.queue.themes]).to(equal([[], {}]))

        with it("answers only that it worked"):
            expect(self.cleared).to(equal({"ok": True}))

        with it("still says when a cleared prompt was taken off, when it refuses it"):
            cleared = self.before_clear["prompts"][1]["id"]
            expect(lambda: self.queue.item(cleared).done()).to(raise_error(PromptNotQueued, contain(f"{cleared} was taken off the queue at ")))

    with context("that the queue is saved to a file"):
        with before.each:
            self.queue.prompts[0].assign("Bolt")
            self.queue.bot("Bolt").set_theme("Writes the scenarios")
            self.saved = self.folder / "saved" / "queue.json"
            self.answer = self.queue.save_to_file(str(self.saved))

        with it("answers only that it worked"):
            expect(self.answer).to(equal({"ok": True}))

        with it("writes the whole queue file there, as it stands"):
            expect(stored_json(self.saved)).to(equal(stored_json((self.folder / "prompt-queue.json"))))

    with context("that a queue is loaded from a saved file"):
        with before.each:
            self.other = Queue("chat-2", self.folder / "other" / "prompt-queue.json")
            self.other.new_item("Fix the Files app", steps=["Read the defect", "Fix it"], title="Fix the Files app")
            self.other.prompts[0].assign("Gizmo")
            self.other.bot("Gizmo").set_theme("Files menu")
            self.other.prompts[0].step(1).done()
            self.saved = self.folder / "saved.json"
            self.other.save_to_file(str(self.saved))
            self.answer = self.queue.load_from_file(str(self.saved))

        with it("answers only that it worked"):
            expect(self.answer).to(equal({"ok": True}))

        with it("builds the whole queue from the file in one call: its items, their bots, steps and states"):
            expect([(item.id, item.robot, item.listed_steps) for item in self.queue.prompts]).to(equal([(item.id, item.robot, item.listed_steps) for item in self.other.prompts]))

        with it("takes each bot's theme from the file"):
            expect(self.queue.themes).to(equal({"Gizmo": "Files menu"}))

        with context("with a done card in the file"):
            with before.each:
                self.other.new_item("Check the menu again", title="Check the menu again")
                self.other.prompts[1].done()
                self.other.save_to_file(str(self.saved))
                self.queue.load_from_file(str(self.saved))

            with it("keeps every card's title, the done card's too"):
                expect([item.title for item in self.queue.prompts]).to(equal(["Fix the Files app", "Check the menu again"]))

            with it("answers the done card's title in the whole queue, so the band shows it titled"):
                expect([card.get("title") for card in data_of(self.queue.show_whole())["prompts"]]).to(equal(["Fix the Files app", "Check the menu again"]))

        with it("keeps a copy of the queue it replaced in the chat's queue archive"):
            copies = list((self.folder / "queue-archive").glob("prompt-queue-*.json"))
            expect([[card["text"] for card in stored_json(copy)["prompts"]] for copy in copies]).to(equal([["Write the scenarios", "Run the unit tier"]]))

    with it("loads the items an archive copy holds, such as prompts taken off the queue"):
        self.queue.prompts[0].done()
        self.queue.flush()
        archived = next((self.folder / "queue-archive").glob("*.json"))
        Queue("chat-3", self.folder / "third" / "prompt-queue.json").load_from_file(str(archived))
        expect([item.text for item in Queue("chat-3", self.folder / "third" / "prompt-queue.json").prompts]).to(equal(["Write the scenarios"]))

    with context("that works in a session, whose work folder holds its queue archive, with an item done"):
        with before.each:
            self.work = self.folder / "session-work"
            self.queue = Queue("chat-1", self.folder / "prompt-queue.json", self.work / "queue-archive")
            self.queue.prompts[0].done()

        with it("saves the whole queue in the session's work folder, so a new chat starts from it without a handoff"):
            saved = stored_json(self.work / "latest-prompt-queue.json")
            expect([(card["text"], card.get("is_done", False)) for card in saved["prompts"]]).to(equal([("Write the scenarios", True), ("Run the unit tier", False)]))

        with it("builds the same queue in a new chat that loads that file"):
            Queue("chat-3", self.folder / "third" / "prompt-queue.json").load_from_file(str(self.work / "latest-prompt-queue.json"))
            expect([(item.text, item.is_done) for item in Queue("chat-3", self.folder / "third" / "prompt-queue.json").prompts]).to(equal([("Write the scenarios", True), ("Run the unit tier", False)]))

        with it("saves it again as the next item is done, so the file holds the queue as it stands"):
            self.queue.prompts[1].done()
            expect([card.get("is_done", False) for card in stored_json(self.work / "latest-prompt-queue.json")["prompts"]]).to(equal([True, True]))

    with it("saves no second copy of the queue when no session holds its archive, since its own file is beside it"):
        self.queue.prompts[0].done()
        expect(InMemoryJsonFile(self.folder / "latest-prompt-queue.json").exists()).to(equal(False))

    with it("refuses a file that is not there, changing nothing"):
        expect(lambda: self.queue.load_from_file(str(self.folder / "missing.json"))).to(raise_error(SavedQueueNotFound, contain("missing.json")))
        expect(len(self.queue.prompts)).to(equal(2))

    with it("refuses a file that holds no queue, changing nothing"):
        (self.folder / "damaged.json").write_text('{"prompts": [{"text": "no id"}]}', encoding="utf-8")
        expect(lambda: self.queue.load_from_file(str(self.folder / "damaged.json"))).to(raise_error(QueueFileUnreadable, contain("card 1 has no id")))
        expect(len(self.queue.prompts)).to(equal(2))

    with context("that the lead creates a bot with its theme and items in one call"):
        with before.each:
            self.answer = self.queue.new_bot("Spark", "Runs the tiers", [{"text": "Run the heavy tier", "steps": ["Run it", "Fix it"], "title": "Run the heavy tier"}, {"text": "Run the e2e tier", "title": "Run the e2e tier"}])

        with it("answers only that it worked, the new items' ids and what the lead is told of their strategies"):
            expect(sorted(self.answer)).to(equal(["ids", "ok", "strategy"]))

        with it("queues each of its items at the bottom, in order, given to the bot"):
            expect([(item.text, item.robot) for item in self.queue.prompts[2:]]).to(equal([("Run the heavy tier", "Spark"), ("Run the e2e tier", "Spark")]))

        with it("gives each item its steps, each not started"):
            expect(self.queue.prompts[2].listed_steps).to(equal([{"text": "Run it", "state": "pending"}, {"text": "Fix it", "state": "pending"}]))

        with it("keeps the bot's theme"):
            expect(self.queue.themes).to(equal({"Spark": "Runs the tiers"}))

        with it("adds the items of a bot already on the queue after its items, by the bot's first spelling"):
            self.queue.new_bot(" spark", "", [{"text": "Run the unit tier again", "title": "Run the unit tier again"}])
            expect([(item.text, item.robot) for item in self.queue.bot("Spark").items][-1]).to(equal(("Run the unit tier again", "Spark")))

        with it("keeps the bot's theme when a later call gives none"):
            self.queue.new_bot("Spark", "", [{"text": "Run the unit tier again", "title": "Run the unit tier again"}])
            expect(self.queue.themes).to(equal({"Spark": "Runs the tiers"}))

        with context("that one of its cards is done"):
            with before.each:
                self.queue.item(self.queue.prompts[2].id).done()
                self.queue.item(self.queue.prompts[0].id).done()

            with context("that the bot is flushed"):
                with before.each:
                    self.flushed = self.queue.bot("spark").flush()

                with it("answers only that it worked"):
                    expect(self.flushed).to(equal({"ok": True}))

                with it("keeps the bot's theme"):
                    expect(self.queue.themes).to(equal({"Spark": "Runs the tiers"}))

                with it("takes only that bot's done cards off, leaving its cards still to do and every other card"):
                    expect([item.text for item in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier", "Run the e2e tier"]))

                with it("keeps a copy of the cards it took off in the queue archive"):
                    archived = [stored_json(saved) for saved in (self.folder / "queue-archive").glob("*.json")]
                    expect([item["text"] for record in archived for item in record["prompts"]]).to(equal(["Run the heavy tier"]))

            with context("that the lead clears the bot"):
                with before.each:
                    self.cleared = self.queue.bot("spark").clear()

                with it("answers only that it worked"):
                    expect(self.cleared).to(equal({"ok": True}))

                with it("takes every card of that bot off, done or not, leaving every other card"):
                    expect([item.text for item in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier"]))

                with it("keeps a copy of every card it took off in the queue archive"):
                    archived = [stored_json(saved) for saved in (self.folder / "queue-archive").glob("*.json")]
                    expect([item["text"] for record in archived for item in record["prompts"]]).to(equal(["Run the heavy tier", "Run the e2e tier"]))

                with it("keeps the bot's theme, so the bot stays ready for new cards"):
                    expect(self.queue.themes).to(equal({"Spark": "Runs the tiers"}))

        with context("that the bot is removed"):
            with before.each:
                self.removed = self.queue.bot("spark").remove()

            with it("answers only that it worked"):
                expect(self.removed).to(equal({"ok": True}))

            with it("gives its items back to no bot, keeping their work"):
                expect([(item.text, item.robot) for item in self.queue.prompts[2:]]).to(equal([("Run the heavy tier", ""), ("Run the e2e tier", "")]))

            with it("takes its theme off"):
                expect(self.queue.themes).to(equal({}))

    with context("that the queue hands its bots their next cards"):
        with before.each:
            self.queue.prompts[0].assign("Bolt")
            self.queue.prompts[1].assign("Bolt")

        with it("hands each bot its first card that waits to be done"):
            expect([(card["bot"], card["text"]) for card in self.queue.hand_out({})["cards"]]).to(equal([("Bolt", "Write the scenarios")]))

        with it("never hands a bot a card asking the person a decision"):
            self.queue.item(self.queue.prompts[0].id).wait_on_person()
            expect([card["text"] for card in self.queue.hand_out({})["cards"]]).to(equal(["Run the unit tier"]))

        with it("never hands a bot a done card"):
            self.queue.item(self.queue.prompts[0].id).done()
            expect([card["text"] for card in self.queue.hand_out({})["cards"]]).to(equal(["Run the unit tier"]))

        with it("starts no bot whose cards all wait on the person"):
            for item in self.queue.prompts:
                item.wait_on_person()
            expect(self.queue.hand_out({})["cards"]).to(equal([]))

        with it("passes over a bot still working the card it was handed, counting it as working"):
            first = self.queue.prompts[0].id
            expect(self.queue.hand_out({"bolt": first})).to(equal({"unassigned": [], "working": ["Bolt"], "cards": [], "lead": None, "without_session": [], "paused": []}))

        with it("passes over a bot still working a later card it was handed, its steps under way, not handing it its first card again"):
            later = self.queue.prompts[1].id
            self.queue.item(later).set_steps([{"text": "Fix the flaky spec", "state": "in_progress"}])
            expect(self.queue.hand_out({"Bolt": later})).to(equal({"unassigned": [], "working": ["Bolt"], "cards": [], "lead": None, "without_session": [], "paused": []}))

        with it("hands a bot its first card, as one opened again, while the later card it was handed has no step under way"):
            later = self.queue.prompts[1].id
            expect([card["text"] for card in self.queue.hand_out({"Bolt": later})["cards"]]).to(equal(["Write the scenarios"]))

        with it("hands a bot whose handed card is done its next card"):
            first = self.queue.prompts[0].id
            self.queue.item(first).done()
            expect([card["text"] for card in self.queue.hand_out({"Bolt": first})["cards"]]).to(equal(["Run the unit tier"]))

        with context("with a small card the lead keeps for itself"):
            with before.each:
                self.queue.new_item("Fix a typo in the brief", title="Fix a typo in the brief")
                self.lead_card = self.queue.prompts[-1].id
                self.queue.item(self.lead_card).assign("lead")

            with it("hands the lead its own card, beside the bots' cards"):
                expect(self.queue.hand_out({})["lead"]).to(equal({"id": self.lead_card, "text": "Fix a typo in the brief"}))

            with it("counts the lead's card as on a bot, so nothing waits for it to be assigned"):
                expect(self.queue.hand_out({})["unassigned"]).to(equal([]))

            with it("never hands the lead's card to a robot"):
                expect([card["bot"] for card in self.queue.hand_out({})["cards"]]).to(equal(["Bolt"]))

            with it("hands the lead its card again after a turn that left it not done, so the lead never loses it"):
                self.queue.hand_out({})
                expect(self.queue.hand_out({})["lead"]["id"]).to(equal(self.lead_card))

            with it("hands the lead nothing once its card is done"):
                self.queue.item(self.lead_card).done()
                expect(self.queue.hand_out({})["lead"]).to(equal(None))

        with context("with eight bots each holding a card that waits"):
            with before.each:
                for name in ["Cog", "Zap", "Gizmo", "Pixel", "Rivet", "Sparky", "Gears"]:
                    self.queue.new_bot(name, "", [{"text": f"{name}'s card", "title": f"{name}'s card"}])

            with it("starts at most six bots at once, the first on the queue first"):
                expect([card["bot"] for card in self.queue.hand_out({})["cards"]]).to(equal(["Bolt", "Cog", "Zap", "Gizmo", "Pixel", "Rivet"]))

            with it("counts the bots already working against the six"):
                working = {"Bolt": self.queue.prompts[0].id, "Cog": self.queue.bot("Cog").items[0].id}
                expect([card["bot"] for card in self.queue.hand_out(working)["cards"]]).to(equal(["Zap", "Gizmo", "Pixel", "Rivet"]))

        with context("with an open card on no bot"):
            with before.each:
                self.queue.new_item("Read the handoff", title="Read the handoff")

            with it("hands out no card"):
                expect(self.queue.hand_out({})["cards"]).to(equal([]))

            with it("names each open card on no bot, to be given a bot first"):
                expect([card["text"] for card in self.queue.hand_out({})["unassigned"]]).to(equal(["Read the handoff"]))

            with it("hands out again once the card is given a bot"):
                self.queue.item(self.queue.prompts[-1].id).assign("Cog")
                expect([card["bot"] for card in self.queue.hand_out({})["cards"]]).to(equal(["Bolt", "Cog"]))

        with it("leaves a done card on no bot out of the cards to give a bot"):
            made = self.queue.new_item("Read the handoff", title="Read the handoff")["id"]
            self.queue.item(made).done()
            expect(self.queue.hand_out({})["unassigned"]).to(equal([]))

    with it("refuses a bot with no name, queuing nothing"):
        expect(lambda: self.queue.new_bot("  ", "nobody", [{"text": "Run the heavy tier", "title": "Run the heavy tier"}])).to(raise_error(RobotNotNamed))
        expect(len(self.queue.prompts)).to(equal(2))

    with it("answers only that it worked when a bot is given its theme"):
        expect(self.queue.bot("Bolt").set_theme("Arrow routing")).to(equal({"ok": True}))

    with context("that the chat hands its queue off with its session, two robots working it"):
        with before.each:
            first, second = (prompt.id for prompt in self.queue.prompts)
            self.queue.switch_on()
            self.queue.item(first).assign("Bolt")
            self.queue.bot("Bolt").set_theme("Writes the scenarios")
            self.queue.item(first).done()
            self.queue.item(second).assign("Spark")
            self.queue.item(second).set_steps([{"text": "Run the specs", "state": "done"}, {"text": "Fix the failures", "state": "in_progress"}])
            self.before_handoff = stored_json((self.folder / "prompt-queue.json"))
            self.section = self.queue.hand_off()
            self.copies = sorted((self.folder / "queue-archive").glob("prompt-queue-*.json"))

        with it("keeps a copy of the whole queue file as it stood in the chat's queue archive"):
            expect([stored_json(saved) for saved in self.copies]).to(equal([self.before_handoff]))

        with it("takes no card off the queue, not even a done one"):
            expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier"]))

        with it("names the copy in the handoff's prompt queue section"):
            expect(self.section).to(contain("## Prompt Queue", str(self.copies[0])))

        with it("tells the next chat to rebuild the queue whole from the copy in one call"):
            expect(self.section).to(contain(f"queue.load_from_file with path set to `{self.copies[0]}`", "queue.switch_on"))

        with it("gives each robot a section of its own, with its theme"):
            expect(self.section).to(contain("### Robot Bolt - Writes the scenarios", "### Robot Spark"))

        with it("lists each robot's cards by their place in the queue, whole, with each step in its state"):
            expect(self.section).to(contain("1. Write the scenarios", "2. Run the unit tier", "- [done] Run the specs", "- [in_progress] Fix the failures"))

        with it("says where each card stands, down to the step being worked"):
            expect(self.section).to(contain("stands at: [done]", "stands at: [step 2 of 2: Fix the failures]"))

        with it("tells the next chat to start each robot under its card, never through an agent id of this chat"):
            expect(self.section).to(contain('prompt opening "Card [<card id>]: "', "agent id"))

    with it("hands off a queue with no robots as one section for the main chat's cards"):
        expect(self.queue.hand_off()).to(contain("### Main chat", "stands at: [waiting]"))

    with it("keeps a copy of a prompt remove takes off, as JSON in the chat's queue archive"):
        self.queue.item(self.queue.prompts[1].id).remove()
        archived = [stored_json(saved) for saved in (self.folder / "queue-archive").glob("*.json")]
        expect([[prompt["text"] for prompt in copy["prompts"]] for copy in archived]).to(equal([["Run the unit tier"]]))

    with it("keeps its archive in the folder it is given, such as its session's folder"):
        session_archive = self.folder / ".sessions" / "simple-queue" / "queue-archive"
        queue = Queue("chat-1", self.folder / "prompt-queue.json", session_archive)
        queue.prompts[0].done()
        queue.flush()
        expect(len(list(session_archive.glob("*.json")))).to(equal(1))

    with it("archives into its session's work folder, in the ticket's worktree"):
        from types import SimpleNamespace
        worktree = self.folder / "worktree"
        call = SimpleNamespace(chat_id="chat-1", project=worktree, session=SimpleNamespace(work_folder=worktree / ".sessions" / "simple-queue"))
        queue = Queue.load("chat-1", call=call)
        queue.new_item("Write the scenarios", title="Write the scenarios")
        queue.prompts[0].done()
        queue.flush()
        expect(len(list((worktree / ".sessions" / "simple-queue" / "queue-archive").glob("*.json")))).to(equal(1))

    with it("files a message under a goal as a step not started, marked as the person's interruption"):
        goal = self.queue.prompts[0].id
        self.queue.item(goal).add_interruption("cut the text with an ellipsis", title="cut the text with an ellipsis")
        expect(self.queue.prompts[0].listed_steps).to(equal([{"text": "[interruption] cut the text with an ellipsis", "state": "pending", "title": "cut the text with an ellipsis"}]))

    with it("reopens a done goal a message is filed under, since it has work again"):
        goal = self.queue.prompts[0].id
        self.queue.item(goal).done()
        self.queue.item(goal).add_interruption("cut the text with an ellipsis", title="cut the text with an ellipsis")
        expect(self.queue.prompts[0].is_done).to(equal(False))

    with context("that the person adds a task to a card"):
        with before.each:
            self.goal = self.queue.prompts[0].id
            self.queue.item(self.goal).set_steps([{"text": "Read the epic", "state": "done"}, {"text": "Write the stories", "state": "done"}])

        with it("adds the task as the card's last step, not started"):
            self.queue.item(self.goal).add_step("Render the map")
            expect(self.queue.prompts[0].listed_steps[-1]).to(equal({"text": "Render the map", "state": "pending"}))

        with it("keeps the state of every step the card already had"):
            self.queue.item(self.goal).add_step("Render the map")
            expect([step["state"] for step in self.queue.prompts[0].listed_steps]).to(equal(["done", "done", "pending"]))

        with it("opens a done card again, since it has work again, its done steps still done"):
            self.queue.item(self.goal).done()
            self.queue.item(self.goal).add_step("Render the map")
            expect([self.queue.prompts[0].is_done, [step["state"] for step in self.queue.prompts[0].listed_steps]]).to(equal([False, ["done", "done", "pending"]]))

        with it("adds nothing and opens nothing for a task of only spaces"):
            self.queue.item(self.goal).done()
            self.queue.item(self.goal).add_step("   ")
            expect([self.queue.prompts[0].is_done, len(self.queue.prompts[0].listed_steps)]).to(equal([True, 2]))

    with context("that the person looks for the decisions waiting on them"):
        with it("finds none while no card asks a decision or holds a human step"):
            expect(self.queue.waiting_decisions).to(equal([]))

        with it("lists a card asking a decision with its question, and a human step not done with its question, in queue order"):
            first, second = (prompt.id for prompt in self.queue.prompts)
            self.queue.item(first).edit("[decision required] Merge to main now?")
            self.queue.item(second).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[human review] Look at the story map", "state": "pending"}])
            expect(self.queue.waiting_decisions).to(equal([
                {"item": first, "step": 0, "question": "Merge to main now?", "title": "Write the scenarios", "is_open": False, "context": {"card": "Write the scenarios", "follows": None, "done": []}},
                {"item": second, "step": 2, "question": "Look at the story map", "title": "", "is_open": False, "context": {"card": "Run the unit tier", "follows": None, "done": ["Write the stories"]}},
            ]))

        # Card 404fcfa01648: a review placed last on a card reached the person while its robot was still on step 1.
        with it("lists no [human review] step while work before it is not done"):
            goal = self.queue.prompts[0].id
            self.queue.item(goal).set_steps([{"text": "Write the stories", "state": "in_progress"}, {"text": "Render the map", "state": "pending"}, {"text": "[human review] Look at the story map", "state": "pending"}])
            expect(self.queue.waiting_decisions).to(equal([]))

        with it("lists the [human review] step once every step of work before it is done"):
            goal = self.queue.prompts[0].id
            self.queue.item(goal).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "Render the map", "state": "in_progress"}, {"text": "[human review] Look at the story map", "state": "pending"}])
            self.queue.item(goal).step(2).done()
            expect([decision["step"] for decision in self.queue.waiting_decisions]).to(equal([3]))

        with it("lists a [review summary] at once, as a reviewer adds it once the work is done"):
            goal = self.queue.prompts[0].id
            self.queue.item(goal).set_steps([{"text": "Render the map", "state": "pending"}, {"text": "[review summary] No problems found", "state": "pending"}])
            expect([decision["step"] for decision in self.queue.waiting_decisions]).to(equal([2]))

        with it("lists only the human step of a card asking a decision because it reached that step"):
            goal = self.queue.prompts[0].id
            self.queue.item(goal).set_steps([{"text": "Write the stories", "state": "in_progress"}, {"text": "[human review] Look at the story map", "state": "pending"}])
            self.queue.item(goal).step(1).done()
            expect(self.queue.waiting_decisions).to(equal([{"item": goal, "step": 2, "question": "Look at the story map", "title": "", "is_open": False, "context": {"card": "Write the scenarios", "follows": None, "done": ["Write the stories"]}}]))

        with it("leaves out a human step the person ticked and a done card"):
            first, second = (prompt.id for prompt in self.queue.prompts)
            self.queue.item(first).set_steps([{"text": "[human review] Look at the story map", "state": "pending"}])
            self.queue.item(first).step(1).review_done()
            self.queue.item(second).edit("[decision required] Merge to main now?")
            self.queue.item(second).done()
            expect(self.queue.waiting_decisions).to(equal([]))

        with it("answers the decisions waiting with the whole queue, for the band"):
            self.queue.item(self.queue.prompts[0].id).edit("[decision required] Merge to main now?")
            expect(data_of(self.queue.show_whole())["waiting_decisions"]).to(equal([{"item": self.queue.prompts[0].id, "step": 0, "question": "Merge to main now?", "title": "Write the scenarios", "is_open": False, "context": {"card": "Write the scenarios", "follows": None, "done": []}}]))

    # Card 520644b1e0a7: the person's answer saved in the band is handled in code, with no AI turn in between.
    with context("that the person answers a decision in the band"):
        with before.each:
            from datetime import date

            self.today = date.today().isoformat()
            self.goal = self.queue.prompts[0].id
            self.queue.item(self.goal).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[human review] Look at the story map", "state": "pending"}, {"text": "Render the map", "state": "pending"}])

        with context("with an approval"):
            with before.each:
                self.answered = self.queue.item(self.goal).answer(2, "Yes, it reads well.")

            with it("answers that the decision was approved"):
                expect(self.answered).to(equal({"ok": True, "outcome": "approved"}))

            with it("records the person's words and the date on the step, and ticks it"):
                expect(self.queue.prompts[0].listed_steps[1]).to(equal({"text": f'[human review] Look at the story map — answered {self.today}: "Yes, it reads well."', "state": "done"}))

            with it("works the step after it"):
                expect(self.queue.prompts[0].listed_steps[2]["state"]).to(equal("in_progress"))

            with it("takes the decision off the decisions waiting and the card off waiting on the person"):
                expect([self.queue.waiting_decisions, self.queue.prompts[0].text, self.queue.prompts[0].is_to_do]).to(equal([[], "Write the scenarios", True]))

        with context("with any other answer"):
            with before.each:
                self.queue.item(self.goal).assign("Bolt")
                self.answered = self.queue.item(self.goal).answer(2, "Yes, but move the legend left")
                self.opened = self.queue.prompts[1]

            with it("answers that the card was sent back, with the id of the card it opened for the further work"):
                expect(self.answered).to(equal({"ok": True, "outcome": "sent back", "id": self.opened.id}))

            with it("closes the decision as a done [sent back] step holding the person's words, the date and the card opened"):
                expect(self.queue.prompts[0].listed_steps[1]).to(equal({"text": f'[sent back] Look at the story map — answered {self.today}: "Yes, but move the legend left" → card [{self.opened.id}]', "state": "done"}))

            with it("goes on to the card's next step"):
                expect(self.queue.prompts[0].listed_steps[2]["state"]).to(equal("in_progress"))

            with it("takes the decision off the decisions waiting"):
                expect([self.queue.waiting_decisions, self.queue.prompts[0].human_steps]).to(equal([[], []]))

            with it("opens the card for the further work right after the card, given its robot"):
                expect([self.opened.robot, self.queue.prompts[2].text]).to(equal(["Bolt", "Run the unit tier"]))

            with it("titles the new card by the person's words and the question they answered"):
                expect(self.opened.title).to(equal('Act on "Yes, but move the legend left": Look at the story map'))

            with it("makes the new card refer to the decision that needs the further work, its question and the person's answer"):
                expect(self.opened.refers_to).to(equal({"item": self.goal, "step": 2, "question": "Look at the story map", "answer": "Yes, but move the legend left"}))

            with context("that the new card's work ends with a review for the person"):
                with before.each:
                    self.queue.item(self.opened.id).set_steps([{"text": "Move the legend left", "state": "done"}, {"text": "[human review] Is the legend where you want it?", "state": "pending"}])
                    self.waiting = data_of(self.queue.show_whole())["waiting_decisions"][0]

                with it("gives the review the card's goal, so the person sees what it is about"):
                    expect(self.waiting["context"]["card"]).to(equal('Act on "Yes, but move the legend left": Look at the story map'))

                with it("gives the review the decision it follows, its question and the person's answer word for word"):
                    expect(self.waiting["context"]["follows"]).to(equal({"question": "Look at the story map", "answer": "Yes, but move the legend left"}))

                with it("gives the review the work already done on the card"):
                    expect(self.waiting["context"]["done"]).to(equal(["Move the legend left"]))

        with it("gives a decision on a card with no title the card's text as its goal, without its mark"):
            self.queue.item(self.goal).edit("[decision required] Write the scenarios")
            self.queue.item(self.goal).set_title("")
            expect(self.queue.waiting_decisions[0]["context"]["card"]).to(equal("Write the scenarios"))

            with it("names the decision, its question and the person's answer in the new card's text"):
                expect(self.opened.text).to(equal(f'[sent back] The person sent back step 2 of card [{self.goal}]: "Yes, but move the legend left". It asked: Look at the story map'))

        with it("sends back a plain no"):
            expect(self.queue.item(self.goal).answer(2, "no")["outcome"]).to(equal("sent back"))

        with it("approves a plain ok"):
            expect(self.queue.item(self.goal).answer(2, "ok")["outcome"]).to(equal("approved"))

        # Card f79fec4addf4: the person accepts every review waiting at once, of one robot or of the whole queue.
        with context("that the person accepts all reviews"):
            with before.each:
                self.queue.item(self.goal).assign("Bolt")
                self.other = self.queue.prompts[1].id
                self.queue.item(self.other).assign("Sparky")
                self.queue.item(self.other).set_steps([{"text": "Run it", "state": "done"}, {"text": "[human review] Look at the report", "state": "pending"}])
                self.asking = self.queue.new_item("[decision required] Merge to main now?", title="Merge to main")["id"]
                self.queue.item(self.asking).assign("Bolt")

            with context("of one robot"):
                with before.each:
                    self.accepted = self.queue.bot("Bolt").accept_reviews()

                with it("answers how many reviews it accepted"):
                    expect(self.accepted["accepted"]).to(equal(1))

                with it("approves the robot's review, recording the acceptance with the date"):
                    expect(self.queue.item(self.goal).listed_steps[1]).to(equal({"text": f'[human review] Look at the story map — answered {self.today}: "Accepted"', "state": "done"}))

                with it("leaves another robot's review waiting"):
                    expect([decision["item"] for decision in self.queue.waiting_decisions]).to(contain(self.other))

                with it("leaves a decision the card asks itself for the person to answer"):
                    expect([decision["item"] for decision in self.queue.waiting_decisions]).to(contain(self.asking))

            with context("of the whole queue"):
                with before.each:
                    self.accepted = self.queue.accept_reviews()

                with it("approves every robot's review"):
                    expect(self.accepted["accepted"]).to(equal(2))

                with it("leaves only the decisions cards ask themselves"):
                    expect([decision["item"] for decision in self.queue.waiting_decisions]).to(equal([self.asking]))

        with it("refuses an answer to a step that asks nothing, changing nothing"):
            expect(lambda: self.queue.item(self.goal).answer(1, "Yes")).to(raise_error(DecisionNotWaiting))
            expect(self.queue.prompts[0].listed_steps[0]["text"]).to(equal("Write the stories"))

        with it("refuses an answer of only spaces, changing nothing"):
            expect(lambda: self.queue.item(self.goal).answer(2, "   ")).to(raise_error(AnswerEmpty))
            expect(self.queue.waiting_decisions).to(equal([{"item": self.goal, "step": 2, "question": "Look at the story map", "title": "", "is_open": False, "context": {"card": "Write the scenarios", "follows": None, "done": ["Write the stories"]}}]))

        with context("to a card that asks a decision itself"):
            with before.each:
                self.asking = self.queue.prompts[1].id
                self.queue.item(self.asking).edit("[decision required] Merge to main now?")
                self.answered = self.queue.item(self.asking).answer(0, "Merge it after the e2e run")

            with it("answers that the decision was answered"):
                expect(self.answered).to(equal({"ok": True, "outcome": "answered"}))

            with it("clears the card's wait, so it is work to do again"):
                expect([self.queue.prompts[1].text, self.queue.prompts[1].is_to_do]).to(equal(["Merge to main now?", True]))

            with it("records the question, the date and the person's words as a done step"):
                expect(self.queue.prompts[1].listed_steps).to(equal([{"text": f'[answered] Merge to main now? — answered {self.today}: "Merge it after the e2e run"', "state": "done"}]))

            with it("lists no decision waiting for it"):
                expect([decision["item"] for decision in self.queue.waiting_decisions]).not_to(contain(self.asking))

    with context("that a reviewer's summary is on a card"):
        with before.each:
            self.goal = self.queue.prompts[0].id
            self.queue.item(self.goal).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[review summary] No problems found", "state": "pending"}])

        with it("keeps the summary a human step, the person's to tick"):
            expect(self.queue.prompts[0].human_steps).to(equal([2]))

        with it("refuses the agent's tick of the summary"):
            expect(lambda: self.queue.item(self.goal).step(2).done()).to(raise_error(HumanStepIsThePersons))

        with it("leaves the card waiting on the person at its summary"):
            expect(self.queue.prompts[0].is_to_do).to(equal(False))

        with it("puts no decision mark on the card, since a summary asks nothing"):
            expect(self.queue.prompts[0].text).to(equal("Write the scenarios"))

        with it("passes the queue's pointer over the card to the next that waits"):
            expect(self.queue.next.text).to(equal("Run the unit tier"))

        with it("never hands the card to its bot, so a stopped robot holding it is not checked on"):
            self.queue.prompts[0].assign("Atlas")
            expect(self.queue.hand_out({})["cards"]).to(equal([]))

        with it("names the card at its summary when it is handed off, not as asking a decision"):
            expect(self.queue.prompts[0].handed_off_state).to(equal("[step 2 of 2: [review summary] No problems found]"))

        with it("puts no mark when the lead marks the card waiting on the person, since it waits already"):
            self.queue.item(self.goal).wait_on_person()
            expect([self.queue.prompts[0].text, self.queue.prompts[0].is_to_do]).to(equal(["Write the scenarios", False]))

        with it("still passes over the card when the lead clears its wait, until the person ticks the summary"):
            self.queue.item(self.goal).stop_waiting()
            expect(self.queue.prompts[0].is_to_do).to(equal(False))

        with it("waits to be done again once the person ticks the summary and work follows it"):
            self.queue.item(self.goal).add_step("Render the map")
            self.queue.item(self.goal).step(2).review_done()
            expect([self.queue.prompts[0].text, self.queue.prompts[0].is_to_do]).to(equal(["Write the scenarios", True]))

        with it("lists the summary among the decisions waiting, the person's to tick or answer like any other"):
            expect(self.queue.waiting_decisions).to(equal([{"item": self.goal, "step": 2, "question": "No problems found", "title": "", "is_open": False, "context": {"card": "Write the scenarios", "follows": None, "done": ["Write the stories"]}}]))

        with it("lists the summary and the question of a card holding both, in step order"):
            self.queue.item(self.goal).add_step("[human review] Merge to main now?")
            expect([decision["step"] for decision in self.queue.waiting_decisions]).to(equal([2, 3]))

        with it("takes the summary off the decisions waiting once the person approves it"):
            self.queue.item(self.goal).answer(2, "yes")
            expect([self.queue.waiting_decisions, self.queue.prompts[0].steps.listed[1]["state"]]).to(equal([[], "done"]))

        with it("closes a summary sent back as a [sent back] step naming the card opened for the further work"):
            opened = self.queue.item(self.goal).answer(2, "Look at the edge cases too")["id"]
            expect(self.queue.prompts[0].steps.listed[1]["text"]).to(match(rf"^\[sent back\] No problems found.*→ card \[{opened}\]$"))

    with context("that the person looks over the robots for one that needs them"):
        with before.each:
            self.first, self.second = (prompt.id for prompt in self.queue.prompts)
            self.queue.item(self.first).assign("Sparky")
            self.queue.item(self.second).assign("Sparky")

        with it("names no robot while none of its cards waits on the person"):
            expect(self.queue.robots_asking).to(equal({}))

        with it("lists a decision waiting on the card of every robot it says needs the person, a review summary's too"):
            self.queue.item(self.first).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[review summary] No problems found", "state": "pending"}])
            waiting_on = {prompt.robot for prompt in self.queue.prompts for decision in self.queue.waiting_decisions if decision["item"] == prompt.id}
            expect(waiting_on).to(equal(set(self.queue.robots_asking)))

        with it("says a robot whose card holds a question behind work not done needs nothing yet"):
            self.queue.item(self.first).set_steps([{"text": "Write the stories", "state": "in_progress"}, {"text": "[human review] Look at the story map", "state": "pending"}])
            expect(self.queue.robots_asking).to(equal({}))

        with it("says a robot whose card holds a question behind a review summary needs a decision, as the work is done"):
            self.queue.item(self.first).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[review summary] No problems found", "state": "pending"}, {"text": "[human review] Merge to main now?", "state": "pending"}])
            expect(self.queue.robots_asking).to(equal({"Sparky": "decision required"}))

        with it("says a robot whose card waits at a question needs a decision"):
            self.queue.item(self.first).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[human review] Look at the story map", "state": "pending"}])
            expect(self.queue.robots_asking).to(equal({"Sparky": "decision required"}))

        with it("says a robot whose card is marked [decision required] needs a decision"):
            self.queue.item(self.first).edit("[decision required] Merge to main now?")
            expect(self.queue.robots_asking).to(equal({"Sparky": "decision required"}))

        with it("says a robot whose card waits only on a review summary's tick needs a review"):
            self.queue.item(self.first).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[review summary] No problems found", "state": "pending"}])
            expect(self.queue.robots_asking).to(equal({"Sparky": "please review"}))

        with it("says a decision over a review when one card asks each"):
            self.queue.item(self.first).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[review summary] No problems found", "state": "pending"}])
            self.queue.item(self.second).edit("[decision required] Merge to main now?")
            expect(self.queue.robots_asking).to(equal({"Sparky": "decision required"}))

        with it("leaves out a question its robot has not reached yet"):
            self.queue.item(self.first).set_steps([{"text": "Write the stories", "state": "in_progress"}, {"text": "[human review] Look at the story map", "state": "pending"}])
            expect(self.queue.robots_asking).to(equal({}))

        with it("leaves out a done card"):
            self.queue.item(self.first).edit("[decision required] Merge to main now?")
            self.queue.item(self.first).done()
            expect(self.queue.robots_asking).to(equal({}))

        with it("answers what each robot needs with the whole queue, for the band"):
            self.queue.item(self.first).edit("[decision required] Merge to main now?")
            expect(data_of(self.queue.show_whole())["robots_asking"]).to(equal({"Sparky": "decision required"}))

    with context("that no card is left to work"):
        with before.each:
            self.goal = self.queue.prompts[0].id
            self.queue.item(self.queue.prompts[1].id).done()

        with context("with the lead's card at a question step its rewritten text no longer marks"):
            with before.each:
                self.queue.item(self.goal).assign("lead")
                self.queue.item(self.goal).set_steps([{"text": "Find why worktrees fail", "state": "done"}, {"text": "[human review] How does a robot reach its worktree?", "state": "pending"}, {"text": "Write the scenarios", "state": "pending"}])
                self.queue.item(self.goal).edit("Not now: robot worktrees")

            with it("leaves the card waiting on the person, read from the step its pointer stands on"):
                expect([self.queue.prompts[0].text, self.queue.prompts[0].is_to_do]).to(equal(["Not now: robot worktrees", False]))

            with it("hands the lead nothing"):
                expect(self.queue.hand_out({})["lead"]).to(equal(None))

            with it("hands the lead its card once the person ticks the question"):
                self.queue.item(self.goal).step(2).review_done()
                expect(self.queue.hand_out({})["lead"]["id"]).to(equal(self.goal))

        with context("with a robot's card done but a step it never ticked, then a reviewer's summary"):
            with before.each:
                self.queue.item(self.goal).assign("Atlas")
                self.queue.item(self.goal).set_steps([{"text": "Fix the model", "state": "done"}, {"text": "Commit and push", "state": "pending"}])
                self.queue.item(self.goal).done()
                self.queue.item(self.goal).add_step("[review summary] No problems found")

            with it("leaves the card waiting on the person's tick of the summary"):
                expect(self.queue.prompts[0].is_to_do).to(equal(False))

            with it("never hands the card to its bot, so its stopped robot is not checked on"):
                expect(self.queue.hand_out({})["cards"]).to(equal([]))

            with it("puts no decision mark on the card when the lead marks it waiting on the person"):
                self.queue.item(self.goal).wait_on_person()
                expect(self.queue.prompts[0].text).to(equal("Write the scenarios"))

            # Card 855678f71fcb (2026-12-11): each reviewer's summary opened its done card again, so cards done hours
            # before were listed as open work by queue.show.
            with it("leaves the card done"):
                expect(self.queue.prompts[0].is_done).to(equal(True))

            with it("lists the summary among the decisions waiting on the person"):
                expect([(decision["item"], decision["step"]) for decision in self.queue.waiting_decisions]).to(equal([(self.goal, 3)]))

            with it("says its robot needs a review"):
                expect(self.queue.robots_asking).to(equal({"Atlas": "please review"}))

            with it("lists the card as no work to do in the queue's brief"):
                expect(self.queue.show()).not_to(contain(self.goal))

            with it("keeps the card on a flush until the person ticks the summary"):
                self.queue.flush()
                expect([prompt.id for prompt in self.queue.prompts]).to(contain(self.goal))

            with it("takes the person's approval of the summary, the card still done"):
                self.queue.item(self.goal).answer(3, "Yes, looks good")
                expect([self.queue.prompts[0].is_done, self.queue.waiting_decisions]).to(equal([True, []]))

            with it("stays done once the person ticks the summary"):
                self.queue.item(self.goal).step(3).review_done()
                expect([self.queue.prompts[0].is_done, self.queue.prompts[0].is_to_do]).to(equal([True, False]))

            with it("comes off on a flush once the person ticked the summary"):
                self.queue.item(self.goal).step(3).review_done()
                self.queue.flush()
                expect([prompt.id for prompt in self.queue.prompts]).not_to(contain(self.goal))

        with context("with the lead's card sent to the lead"):
            with before.each:
                self.queue.item(self.goal).assign("lead")

            with it("hands the lead nothing while it still holds that card, naming the lead as working"):
                expect(self.queue.hand_out({"lead": self.goal})).to(equal({"unassigned": [], "working": ["lead"], "cards": [], "lead": None, "without_session": [], "paused": []}))

            with it("hands the lead its next card once that card is done"):
                made = self.queue.new_item("Reinstall", title="Reinstall")["id"]
                self.queue.item(made).assign("lead")
                self.queue.item(self.goal).done()
                expect(self.queue.hand_out({"lead": self.goal})["lead"]["id"]).to(equal(made))

            with it("counts the lead against none of the robots running at once"):
                for name in ["Cog", "Zap", "Gizmo", "Pixel"]:
                    self.queue.new_bot(name, "", [{"text": f"{name}'s card", "title": f"{name}'s card"}])
                expect([card["bot"] for card in self.queue.hand_out({"lead": self.goal})["cards"]]).to(equal(["Cog", "Zap", "Gizmo", "Pixel"]))

    with context("that the person asks the lead for a full run from the band"):
        with it("queues a card on the lead asking for the whole of each tier named, in tier order"):
            self.queue.ask_full_run(["e2e", "unit", "heavy"])
            expect([self.queue.prompts[-1].robot, self.queue.prompts[-1].text]).to(equal(["lead", "Full run, asked by the person: run the whole unit, heavy and e2e tiers once, then fix what they find"]))

        with it("asks for only the tiers named"):
            self.queue.ask_full_run(["unit", "heavy"])
            expect(self.queue.prompts[-1].text).to(equal("Full run, asked by the person: run the whole unit and heavy tiers once, then fix what they find"))

        with it("answers only that it worked, with the new card's id"):
            expect(self.queue.ask_full_run(["unit"])).to(equal({"ok": True, "id": self.queue.prompts[-1].id}))

        with it("refuses a request naming no tier it knows, queuing nothing"):
            expect(lambda: self.queue.ask_full_run(["smoke"])).to(raise_error(FullRunTiersUnknown, contain("smoke")))
            expect(len(self.queue.prompts)).to(equal(2))

    with it("refuses to file a message under a goal the queue does not hold"):
        expect(lambda: self.queue.item("gone").add_interruption("cut the text", title="cut the text")).to(raise_error(PromptNotQueued))

    with context("that a card's steps hold a human step"):
        with before.each:
            self.goal = self.queue.prompts[0].id
            self.queue.item(self.goal).set_steps([{"text": "Write the stories", "state": "in_progress"}, {"text": "[human review] Look at the story map", "state": "pending"}, {"text": "Render the map", "state": "pending"}])

        with it("names each human step by its number"):
            expect(self.queue.prompts[0].human_steps).to(equal([2]))

        with it("waits to be done while the pointer stands before the human step"):
            expect(self.queue.prompts[0].is_to_do).to(equal(True))

        with context("that the agent reaches the human step"):
            with before.each:
                self.queue.item(self.goal).step(1).done()

            with it("marks the card waiting on the person, as item.wait_on_person does"):
                expect(self.queue.prompts[0].text).to(equal("[decision required] Write the scenarios"))

            with it("no longer waits to be done, so the queue's pointer passes over it"):
                expect(self.queue.prompts[0].is_to_do).to(equal(False))

            with it("refuses the agent's item-step.done on the human step, naming it"):
                expect(lambda: self.queue.item(self.goal).step(2).done()).to(raise_error(HumanStepIsThePersons, contain("[human review] Look at the story map")))

            with it("leaves the human step it reached not started, as it is the person's"):
                expect(self.queue.item(self.goal).listed_steps[1]["state"]).to(equal("pending"))

            with it("refuses the agent's item-step.done with no number, on the human step the pointer stands on"):
                expect(lambda: self.queue.item(self.goal).step().done()).to(raise_error(HumanStepIsThePersons))

            with it("refuses steps the agent sets that mark the human step done"):
                expect(lambda: self.queue.item(self.goal).set_steps([{"text": "Write the stories", "state": "done"}, {"text": "[human review] Look at the story map", "state": "done"}, {"text": "Render the map", "state": "pending"}])).to(raise_error(HumanStepIsThePersons))

            with context("that the person ticks the human step done in the band"):
                with before.each:
                    self.queue.item(self.goal).step().review_done()

                with it("marks the human step done and works the step after it"):
                    expect([step["state"] for step in self.queue.prompts[0].listed_steps]).to(equal(["done", "done", "in_progress"]))

                with it("stops the card waiting on the person"):
                    expect([self.queue.prompts[0].text, self.queue.prompts[0].is_to_do]).to(equal(["Write the scenarios", True]))

    with context("that the person ticks a card's last step, a human step"):
        with before.each:
            self.queue.new_item("Check the band", steps=["Run the specs", "[human review] Look at the band"], title="Check the band")
            self.last_card = self.queue.prompts[-1].id
            self.queue.item(self.last_card).step(1).done()
            self.queue.item(self.last_card).step().review_done()

        with it("marks the card done, so a flush takes it off"):
            expect([self.queue.prompts[-1].is_done, self.queue.prompts[-1].text]).to(equal([True, "Check the band"]))

    with it("marks a card waiting on the person when it is queued with a human step first"):
        self.queue.new_item("Check the band", steps=["[human review] Look at the band"], title="Check the band")
        expect(self.queue.prompts[-1].text).to(equal("[decision required] Check the band"))

    with it("queues a handoff's steps once, however often the chat switches to its session"):
        steps = ["Read this handoff", "Run the unit tier", "Fix what it finds"]
        expect([self.queue.queue_once("handoff-1.md", steps), self.queue.queue_once("handoff-1.md", steps)]).to(equal([3, 0]))

    with context("that the chat writes a handoff, two bots working its queue"):
        with before.each:
            from space.session.handoffs import Handoff

            first, second = (prompt.id for prompt in self.queue.prompts)
            self.handed = [first, second]
            self.queue.switch_on()
            self.queue.item(first).assign("Bolt")
            self.queue.bot("Bolt").set_theme("Writes the scenarios")
            self.queue.item(first).done()
            self.queue.item(second).assign("Spark")
            self.queue.item(second).set_steps([{"text": "Run the specs", "state": "done"}, {"text": "Fix the failures", "state": "in_progress"}])
            self.queue.item(second).attach("failures.png", "image/png", "aGk=")
            self.attached = Path(self.queue.item(second).attachments[0])
            self.session_folder = self.folder / ".sessions" / "alpha"
            self.session_folder.mkdir(parents=True)
            self.handoff = Handoff(self.session_folder / "handoff-20261208T101500.md")
            self.handoff.path.write_text("# Handoff\n", encoding="utf-8")
            self.before_handoff = stored_json((self.folder / "prompt-queue.json"))
            self.saved = self.queue.keep_with_handoff(self.handoff)
            self.next_folder = self.folder / "next-chat"
            self.next_queue = Queue("chat-2", self.next_folder / "prompt-queue.json")
            self.next_queue.new_item("Read the handoff", title="Read the handoff")

        with it("saves the whole queue beside the handoff, named after it"):
            expect([self.saved.name, stored_json(self.saved)]).to(equal(["handoff-20261208T101500.prompt-queue.json", self.before_handoff]))

        # Card 74d64f49ecf1: once handed off, only the chat that takes the handoff up works the cards.
        with it("takes every card and theme off the chat's own queue"):
            expect([self.queue.prompts, self.queue.themes]).to(equal([[], {}]))

        with it("switches the chat's own queue off"):
            expect(self.queue.is_on).to(equal(False))

        # Card 2ad151d9599f: the band reads whether a note is due, so a chat that handed its queue off sends none.
        with it("notes no message the chat sends after, its queue off and empty"):
            expect(data_of(self.queue.show_whole())["is_message_note_due"]).to(equal(False))

        with it("keeps a copy of the chat's whole queue in its queue archive"):
            copies = [stored_json(saved) for saved in (self.folder / "queue-archive").glob("prompt-queue-*.json")]
            expect(copies).to(equal([self.before_handoff]))

        # Card aa3e6c4e03fd: one copy is enough, since queue.load_from_file builds the whole queue again from it.
        with it("keeps that one copy in its queue archive and no other"):
            expect([saved.name.startswith("prompt-queue-") for saved in (self.folder / "queue-archive").glob("*.json")]).to(equal([True]))

        # Card 71bc8d721f7a: a robot still working a card the handoff took is stopped plainly, not failed.
        with it("answers which cards went with the handoff, so the band tells each robot working one to stop"):
            expect(data_of(self.queue.show_whole())["handed_off_cards"]).to(equal(self.handed))

        # Card f2b2db7458cd: a robot stopping on a handed-off card writes where it stopped, and the handoff carries it.
        with context("that a robot still working a card that went with the handoff writes where it stopped"):
            with before.each:
                self.answer = self.queue.item(self.handed[1]).set_steps([{"text": "Run the specs", "state": "done"}, {"text": "Fix the failures: two left in story_map_spec.py", "state": "in_progress"}])
                self.queue.item(self.handed[1]).step(2).edit("Fix the failures: one left in story_map_spec.py, uncommitted")

            with it("keeps its steps on the card in the handoff's queue file"):
                card = next(card for card in stored_json(self.saved)["prompts"] if card["id"] == self.handed[1])
                expect([step["text"] for step in card["steps"]]).to(equal(["Run the specs", "Fix the failures: one left in story_map_spec.py, uncommitted"]))

            with it("answers that the card went with the handoff, so the robot stops once it has written it"):
                expect(self.answer).to(equal({"ok": True, "handed_off": self.handoff.name}))

            with it("leaves the chat's own queue empty"):
                expect(self.queue.prompts).to(equal([]))

            with it("gives the next chat the card as the robot left it"):
                self.next_queue.take_up_handoff(self.handoff)
                card = next(prompt for prompt in self.next_queue.prompts if prompt.id == self.handed[1])
                expect(card.handed_off_state).to(equal("[step 2 of 2: Fix the failures: one left in story_map_spec.py, uncommitted]"))

        with it("refuses a robot's call on a card that went with a handoff whose queue file is gone, saying so and telling it to stop"):
            InMemoryJsonFile.STORE.pop(str(self.saved))
            try:
                self.queue.item(self.handed[1]).step(1).done()
                refusal = ""
            except PromptNotQueued as refused:
                refusal = str(refused)
            expect(refusal).to(contain(f"went with the handoff {self.handoff.name}", "stop its work"))

        # Card f2b2db7458cd: the lead saved its emptied queue over the handoff's queue file, and the next chat got no card.
        with context("that the chat saves its emptied queue over the handoff's queue file"):
            with before.each:
                self.refused = None
                try:
                    self.queue.save_to_file(str(self.saved))
                except SavedOverHandoffQueue as refused:
                    self.refused = refused

            with it("refuses, naming the handoff that kept it"):
                expect(str(self.refused)).to(contain(self.handoff.name, "session.write_handoff"))

            with it("keeps the cards the handoff took in its queue file"):
                expect(stored_json(self.saved)).to(equal(self.before_handoff))

        with it("saves the emptied queue to a file no handoff kept"):
            elsewhere = self.folder / "elsewhere.json"
            self.queue.save_to_file(str(elsewhere))
            expect(stored_json(elsewhere)["prompts"]).to(equal([]))

        # Card f2b2db7458cd: the cards a queue loads are its own again, so the band stops no robot working one.
        with it("takes the cards it loads back off the cards handed off"):
            self.queue.load_from_file(str(self.saved))
            expect(data_of(self.queue.show_whole())["handed_off_cards"]).to(equal([]))

        with it("keeps a robot's run on a card that went with the handoff, as handed off"):
            self.queue.bot("Spark").record_run(self.handed[1], 8000, 60)
            run = json.loads((self.folder / "robot-runs.jsonl").read_text(encoding="utf-8").splitlines()[0])
            expect([run["card"], run["outcome"]]).to(equal([self.handed[1], "handed off"]))

        with it("leaves the file attached to a card where it was, for the next chat to read"):
            expect(self.attached.is_file()).to(equal(True))

        with it("gives the next chat the card with its attached file, still there to open"):
            self.next_queue.take_up_handoff(self.handoff)
            card = next(prompt for prompt in self.next_queue.prompts if prompt.text == "Run the unit tier")
            expect([card.attachments, Path(card.attachments[0]).is_file()]).to(equal([[str(self.attached)], True]))

        with context("that the chat hands off again, its queue already emptied"):
            with before.each:
                self.again = self.queue.keep_with_handoff(self.handoff)

            with it("saves nothing"):
                expect(self.again).to(equal(None))

            with it("keeps the queue the first handoff saved beside it"):
                expect(stored_json(self.saved)).to(equal(self.before_handoff))

            with it("leaves the chat's queue off"):
                expect(self.queue.is_on).to(equal(False))

            with it("keeps no second copy in its queue archive"):
                expect(len(list((self.folder / "queue-archive").glob("*.json")))).to(equal(1))

        with it("never gives the chat that wrote the handoff its own queue back"):
            expect(self.queue.take_up_handoff(self.handoff)).to(equal(0))

        with it("loads the saved queue exactly into the next chat's queue: same bots, themes, cards, steps and states"):
            self.next_queue.take_up_handoff(self.handoff)
            expect([[prompt.record for prompt in self.next_queue.prompts], self.next_queue.themes, self.next_queue.is_on]).to(equal([self.before_handoff["prompts"], self.before_handoff["themes"], True]))

        with it("answers how many cards not done it loaded"):
            expect(self.next_queue.take_up_handoff(self.handoff)).to(equal(1))

        with it("keeps the next chat's replaced queue in its queue archive"):
            self.next_queue.take_up_handoff(self.handoff)
            copies = [stored_json(saved) for saved in (self.next_folder / "queue-archive").glob("prompt-queue-*.json")]
            expect([[card["text"] for card in copy["prompts"]] for copy in copies]).to(equal([["Read the handoff"]]))

        with it("loads it once, however often the next chat takes the handoff up"):
            self.next_queue.take_up_handoff(self.handoff)
            self.next_queue.item(self.next_queue.prompts[1].id).done()
            expect([self.next_queue.take_up_handoff(self.handoff), self.next_queue.prompts[1].is_done]).to(equal([0, True]))

        with it("queues none of the handoff's steps once its queue is loaded"):
            self.next_queue.take_up_handoff(self.handoff)
            expect(self.next_queue.queue_once(self.handoff.name, ["Read this handoff"])).to(equal(0))

        with it("loads nothing from a saved queue whose cards are all done"):
            self.queue.load_from_file(str(self.saved))
            self.queue.item(self.queue.prompts[1].id).done()
            self.queue.keep_with_handoff(self.handoff)
            expect([self.next_queue.take_up_handoff(self.handoff), [prompt.text for prompt in self.next_queue.prompts]]).to(equal([0, ["Read the handoff"]]))

    with it("saves nothing beside a handoff while the queue holds no card"):
        from space.session.handoffs import Handoff

        empty = Queue("chat-3", self.folder / "empty" / "prompt-queue.json")
        handoff = Handoff(self.folder / "handoff-20261208T101500.md")
        expect([empty.keep_with_handoff(handoff), empty.take_up_handoff(handoff)]).to(equal([None, 0]))

    with it("keeps a card's text when it is edited to only spaces"):
        self.queue.item(self.queue.prompts[1].id).edit("   ")
        expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier"]))

    with it("files nothing under a goal for a message of only spaces"):
        self.queue.item(self.queue.prompts[0].id).add_interruption("   ", title="Nothing")
        expect("steps" in self.queue.prompts[0].record).to(equal(False))

    with it("files only the person's words of a message sent from a board viewer, leaving out the viewer's state"):
        goal = self.queue.prompts[0].id
        self.queue.item(goal).add_interruption(f"{VIEWER_STATE}\n\nwhy do the first 2 epics have no sub epics", title="Why the first epics have no sub-epics")
        expect(self.queue.prompts[0].listed_steps).to(equal([{"text": "[interruption] why do the first 2 epics have no sub epics", "state": "pending", "title": "Why the first epics have no sub-epics"}]))

    with it("files nothing under a goal for a message that holds only a board viewer's state"):
        self.queue.item(self.queue.prompts[0].id).add_interruption(VIEWER_STATE, title="The viewer's state")
        expect("steps" in self.queue.prompts[0].record).to(equal(False))

    with it("queues only the person's words of a card sent from a board viewer"):
        self.queue.new_item(f"[interruption] {VIEWER_STATE}\n\nrepin to dev lane", title=f"[interruption] {VIEWER_STATE}\n\nrepin to dev lane")
        expect(self.queue.prompts[-1].text).to(equal("[interruption] repin to dev lane"))

    with it("leaves a done goal done for a message of only spaces"):
        goal = self.queue.prompts[0].id
        self.queue.item(goal).done()
        self.queue.item(goal).add_interruption("   ", title="Nothing")
        expect(self.queue.prompts[0].is_done).to(equal(True))

    with it("leaves out a step whose text is only spaces"):
        goal = self.queue.prompts[0].id
        self.queue.item(goal).set_steps([{"text": "Read the epic", "state": "done"}, {"text": "  ", "state": "pending"}])
        expect(self.queue.prompts[0].listed_steps).to(equal([{"text": "Read the epic", "state": "done"}]))

    with it("keeps only the person's words of a step sent from a board viewer, leaving out the viewer's state"):
        goal = self.queue.prompts[0].id
        self.queue.item(goal).set_steps([{"text": f"{VIEWER_STATE} make the header blue", "state": "pending"}])
        expect(self.queue.prompts[0].listed_steps).to(equal([{"text": "make the header blue", "state": "pending"}]))

    with it("leaves out a step that holds only a board viewer's state"):
        goal = self.queue.prompts[0].id
        self.queue.item(goal).set_steps([{"text": "Read the epic", "state": "done"}, {"text": VIEWER_STATE, "state": "pending"}])
        expect(self.queue.prompts[0].listed_steps).to(equal([{"text": "Read the epic", "state": "done"}]))

    with it("refuses a step whose state is not pending, in_progress or done, naming the state and the three it takes"):
        goal = self.queue.prompts[0].id
        expect(lambda: self.queue.item(goal).set_steps([{"text": "Read the epic", "state": "completed"}])).to(raise_error(StepStateUnknown, contain("'completed'", "pending, in_progress, done")))

    with it("keeps the steps a prompt had when it refuses a step state"):
        goal = self.queue.prompts[0].id
        self.queue.item(goal).set_steps([{"text": "Read the epic", "state": "done"}])
        try:
            self.queue.item(goal).set_steps([{"text": "Read the epic", "state": "completed"}])
        except StepStateUnknown:
            pass
        expect(self.queue.prompts[0].listed_steps).to(equal([{"text": "Read the epic", "state": "done"}]))

    with context("whose first prompt has three steps planned, the first done"):
        with before.each:
            self.goal = self.queue.prompts[0].id
            self.queue.item(self.goal).set_steps([{"text": "Read the epic", "state": "done"}, {"text": "Write them", "state": "in_progress"}, {"text": "Check them", "state": "pending"}])

        def steps(self) -> list[tuple[str, str]]:
            return [(step["text"], step["state"]) for step in self.queue.item(self.goal).listed_steps]

        with it("points its steps at the first step not done"):
            expect(self.queue.item(self.goal).step_pointer).to(equal(1))

        with it("moves a step to another place, counted from 1"):
            self.queue.item(self.goal).step(3).move(1)
            expect([text for text, _ in self.steps()]).to(equal(["Check them", "Read the epic", "Write them"]))

        with it("moves nothing for a place past the last step"):
            self.queue.item(self.goal).step(1).move(4)
            expect([text for text, _ in self.steps()]).to(equal(["Read the epic", "Write them", "Check them"]))

        with it("takes a step off"):
            self.queue.item(self.goal).step(2).remove()
            expect([text for text, _ in self.steps()]).to(equal(["Read the epic", "Check them"]))

        with it("refuses a step the prompt does not have"):
            expect(lambda: self.queue.item(self.goal).step(4).remove()).to(raise_error(StepNotPlanned))

        with it("marks the step the pointer stands on done when given no number, and works the next"):
            self.queue.item(self.goal).step().done()
            expect([state for _, state in self.steps()]).to(equal(["done", "done", "in_progress"]))

        with it("changes a step's text"):
            self.queue.item(self.goal).step(2).edit("Write the scenarios")
            expect([text for text, _ in self.steps()]).to(equal(["Read the epic", "Write the scenarios", "Check them"]))

        with it("keeps a step's text when it is edited to only spaces"):
            self.queue.item(self.goal).step(2).edit("  ")
            expect([text for text, _ in self.steps()]).to(equal(["Read the epic", "Write them", "Check them"]))

        with it("marks a step done"):
            self.queue.item(self.goal).step(3).done()
            expect([state for _, state in self.steps()]).to(equal(["done", "in_progress", "done"]))

        with it("answers only that it worked when a step is changed"):
            expect(self.queue.item(self.goal).step(2).done()).to(equal({"ok": True}))

        with it("marks a step done and works the next step not started, so a robot ticks its steps with one call"):
            self.queue.item(self.goal).step(2).done()
            expect([state for _, state in self.steps()]).to(equal(["done", "done", "in_progress"]))

        with it("moves the pointer back: the done step above worked again, every later step not started"):
            self.queue.item(self.goal).step().back()
            expect([state for _, state in self.steps()]).to(equal(["in_progress", "pending", "pending"]))

    with context("whose first goal gathered the person's interruptions, one of them done"):
        with before.each:
            self.goal = self.queue.prompts[0].id
            self.queue.item(self.goal).assign("Bolt")
            self.queue.item(self.goal).set_steps([
                {"text": "Read the epic", "state": "done"},
                {"text": "[interruption] cut the text with an ellipsis", "state": "done"},
                {"text": "[interruption] Fix the Files app", "state": "pending"},
                {"text": "Write the stories", "state": "in_progress"},
                {"text": "[interruption] Run the heavy tier", "state": "pending"},
            ])

        with context("that the goal is split"):
            with before.each:
                self.queue.item(self.goal).split()

            with it("puts each interruption not done on a card of its own, in order, right after the goal"):
                expect([prompt.text for prompt in self.queue.prompts]).to(equal([
                    "Write the scenarios", "[interruption] Fix the Files app", "[interruption] Run the heavy tier", "Run the unit tier"]))

            with it("leaves the goal its own steps and the interruptions already done"):
                expect([step["text"] for step in self.queue.item(self.goal).listed_steps]).to(equal([
                    "Read the epic", "[interruption] cut the text with an ellipsis", "Write the stories"]))

            with it("gives each card split off the goal's robot, so it stays in that robot's queue"):
                expect([prompt.robot for prompt in self.queue.prompts[1:3]]).to(equal(["Bolt", "Bolt"]))

        with it("changes nothing when the goal holds no interruption still to do"):
            other = self.queue.prompts[1].id
            self.queue.item(other).split()
            expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier"]))

        with it("refuses to split a goal the queue does not hold"):
            expect(lambda: self.queue.item("gone").split()).to(raise_error(PromptNotQueued))

    with context("whose first prompt has a file attached"):
        with before.each:
            self.goal = self.queue.prompts[0].id
            self.queue.item(self.goal).attach("screenshot.png", "image/png", "aGk=")
            self.attached = Path(self.queue.prompts[0].attachments[0])

        def archived_card(self) -> dict:
            return stored_json(next((self.folder / "queue-archive").glob("*.json")))["prompts"][0]

        with it("deletes the file with its card when the card is removed"):
            self.queue.item(self.goal).remove()
            expect(self.attached.exists()).to(equal(False))

        with it("deletes the file with its card when the card is flushed"):
            self.queue.item(self.goal).done()
            self.queue.flush()
            expect(self.attached.exists()).to(equal(False))

        with it("keeps the file of a card flush leaves on the queue"):
            self.queue.item(self.queue.prompts[1].id).done()
            self.queue.flush()
            expect(self.attached.exists()).to(equal(True))

        with it("names the file in the archived copy as deleted, no longer as attached"):
            self.queue.item(self.goal).remove()
            expect({key: self.archived_card().get(key) for key in ("attachments", "deleted_attachments")}).to(equal({"attachments": None, "deleted_attachments": [str(self.attached)]}))

        with it("leaves a file the card names outside the chat's attachments folder"):
            outside = self.folder / "notes.txt"
            outside.write_text("keep me", encoding="utf-8")
            record = stored_json((self.folder / "prompt-queue.json"))
            record["prompts"][0]["attachments"].append(str(outside))
            put_text(self.folder / "prompt-queue.json", json.dumps(record))
            self.queue.item(self.goal).remove()
            expect(outside.exists()).to(equal(True))

    with context("whose first prompt is done and second asks a decision"):
        with before.each:
            self.queue.item(self.queue.prompts[0].id).done()
            self.queue.item(self.queue.prompts[1].id).edit("[decision required] Keep the old name?")
            self.queue.new_item("Run the heavy tier", title="Run the heavy tier")

        with it("has the first prompt that waits next, passing over the one asking a decision"):
            expect(self.queue.next.text).to(equal("Run the heavy tier"))

        with it("has none next once no prompt waits"):
            self.queue.item(self.queue.next.id).done()
            expect(self.queue.next).to(equal(None))

    with context("whose card is marked waiting"):
        with before.each:
            self.prior_chats = os.environ.get("CDD_CHATS_FOLDER")
            os.environ["CDD_CHATS_FOLDER"] = str(self.folder / "chats")
            (CHATS_FOLDER.path / "chat-2").mkdir(parents=True)
            self.first = self.queue.prompts[0].id

        with after.each:
            if self.prior_chats is None:
                os.environ.pop("CDD_CHATS_FOLDER", None)
            else:
                os.environ["CDD_CHATS_FOLDER"] = self.prior_chats

        with it("never hands a bot a card that waits on another chat"):
            for item in self.queue.prompts:
                item.assign("Bolt")
            self.queue.item(self.first).wait_on_chat("chat-2")
            expect([card["text"] for card in self.queue.hand_out({})["cards"]]).to(equal(["Run the unit tier"]))

        with it("marks a card waiting on the person as asking a decision, so the pointer passes over it"):
            self.queue.item(self.first).wait_on_person()
            expect([self.queue.prompts[0].text, self.queue.prompts[0].is_to_do]).to(equal(["[decision required] Write the scenarios", False]))

        with it("marks a card waiting on the person only once"):
            self.queue.item(self.first).wait_on_person()
            self.queue.item(self.first).wait_on_person()
            expect(self.queue.prompts[0].text).to(equal("[decision required] Write the scenarios"))

        with it("keeps the chat a card waits on, so the pointer passes over it"):
            self.queue.item(self.first).wait_on_chat(on_chat="chat-2")
            expect([self.queue.prompts[0].waits_on_chat, self.queue.prompts[0].is_to_do, self.queue.next.text]).to(equal(["chat-2", False, "Run the unit tier"]))

        with it("refuses to wait on a chat no chat folder is kept for, naming it"):
            expect(lambda: self.queue.item(self.first).wait_on_chat(on_chat="chat-9")).to(raise_error(ChatNotKnown, contain("no chat 'chat-9' is known")))

        with it("refuses to wait on a chat id that is a path"):
            expect(lambda: self.queue.item(self.first).wait_on_chat("..\\escape-chat")).to(raise_error(ChatIdNotAnId))

        with it("waits on one thing at a time: waiting on a chat ends its wait on the person"):
            self.queue.item(self.first).wait_on_person()
            self.queue.item(self.first).wait_on_chat(on_chat="chat-2")
            expect([self.queue.prompts[0].text, self.queue.prompts[0].waits_on_chat]).to(equal(["Write the scenarios", "chat-2"]))

        with it("waits on one thing at a time: waiting on the person ends its wait on a chat"):
            self.queue.item(self.first).wait_on_chat(on_chat="chat-2")
            self.queue.item(self.first).wait_on_person()
            expect([self.queue.prompts[0].text, self.queue.prompts[0].waits_on_chat]).to(equal(["[decision required] Write the scenarios", ""]))

        with it("waits to be done again once its wait on the person is cleared"):
            self.queue.item(self.first).wait_on_person()
            self.queue.item(self.first).stop_waiting()
            expect([self.queue.prompts[0].text, self.queue.prompts[0].is_to_do]).to(equal(["Write the scenarios", True]))

        with it("waits to be done again once its wait on a chat is cleared"):
            self.queue.item(self.first).wait_on_chat(on_chat="chat-2")
            self.queue.item(self.first).stop_waiting()
            expect([self.queue.prompts[0].waits_on_chat, self.queue.prompts[0].is_to_do]).to(equal(["", True]))

        with it("writes the chat it waits on in the queue's file only while it waits"):
            self.queue.item(self.first).wait_on_chat(on_chat="chat-2")
            self.queue.item(self.first).stop_waiting()
            held = stored_json((self.folder / "prompt-queue.json"))["prompts"][0]
            expect(sorted(held)).to(equal(["id", "text", "title"]))

        with it("says in a handoff which chat the card waits on"):
            self.queue.item(self.first).wait_on_chat(on_chat="chat-2")
            expect(self.queue.hand_off()).to(contain("waits on chat: chat-2", "stands at: [waiting on chat chat-2]"))

    # The stable and dev lanes' servers read one queue file, so a prompt is written in the keys both read.
    with it("writes a prompt in the keys the queue's file has always held, an optional one only when it has it"):
        self.queue.item(self.queue.prompts[0].id).assign("Bolt")
        held = stored_json((self.folder / "prompt-queue.json"))["prompts"]
        expect([sorted(card) for card in held]).to(equal([["id", "robot", "text", "title"], ["id", "text", "title"]]))


    with context("whose file is cut off half way"):
        with before.each:
            self.file = self.folder / "prompt-queue.json"
            self.damaged = text_of(self.file)[:40]
            put_text(self.file, self.damaged)

        with it("refuses to show the queue, naming the file"):
            expect(lambda: self.queue.prompts).to(raise_error(QueueFileUnreadable, contain(str(self.file))))

        with it("refuses to queue a prompt"):
            expect(lambda: self.queue.new_item("Run the heavy tier", title="Run the heavy tier")).to(raise_error(QueueFileUnreadable))

        with it("writes nothing over the file, so what it holds stays for a person to repair"):
            try:
                self.queue.new_item("Run the heavy tier", title="Run the heavy tier")
            except QueueFileUnreadable:
                pass
            expect(text_of(self.file)).to(equal(self.damaged))

    with context("whose file is empty"):
        with it("refuses to show the queue"):
            put_text(self.folder / "prompt-queue.json", "")
            expect(lambda: self.queue.prompts).to(raise_error(QueueFileUnreadable))

    with context("whose file holds a list in place of a queue"):
        with it("refuses to show the queue"):
            put_text(self.folder / "prompt-queue.json", "[1, 2]")
            expect(lambda: self.queue.prompts).to(raise_error(QueueFileUnreadable))

    with context("whose file holds prompts that are not a list of cards"):
        with it("refuses to show the queue, naming the file and what its prompts are"):
            file = self.folder / "prompt-queue.json"
            put_text(file, '{"prompts": null}')
            expect(lambda: self.queue.prompts).to(raise_error(QueueFileUnreadable, contain(str(file), "its prompts are NoneType, not a list of cards")))

        with it("refuses to queue a prompt after the letters of a text"):
            put_text(self.folder / "prompt-queue.json", '{"prompts": "abc"}')
            expect(lambda: self.queue.new_item("Run the heavy tier", title="Run the heavy tier")).to(raise_error(QueueFileUnreadable, contain("its prompts are str, not a list of cards")))

    with context("whose file holds a card with no id"):
        with it("refuses a change to another card, naming the file and the card"):
            file = self.folder / "prompt-queue.json"
            put_text(file, '{"prompts": [{"id": "a", "text": "Write the scenarios"}, {"text": "Run the unit tier"}]}')
            expect(lambda: self.queue.item("a").done()).to(raise_error(QueueFileUnreadable, contain(str(file), "card 2 has no id", "Run the unit tier")))

    with context("whose file holds two cards with one id"):
        with it("refuses a change to that id, naming the file and the id the cards share"):
            file = self.folder / "prompt-queue.json"
            put_text(file, '{"prompts": [{"id": "a", "text": "Write the scenarios"}, {"id": "a", "text": "Run the unit tier"}]}')
            expect(lambda: self.queue.item("a").done()).to(raise_error(QueueFileUnreadable, contain(str(file), "cards 1 and 2 share the id 'a'")))

    with context("that is asked for by a chat id"):
        with before.each:
            self.prior_chats = os.environ.get("CDD_CHATS_FOLDER")
            os.environ["CDD_CHATS_FOLDER"] = str(self.folder / "chats")

        with after.each:
            if self.prior_chats is None:
                os.environ.pop("CDD_CHATS_FOLDER", None)
            else:
                os.environ["CDD_CHATS_FOLDER"] = self.prior_chats

        with it("is kept in that chat's own folder"):
            Queue.of_chat("chat-2").new_item("Write the scenarios", title="Write the scenarios")
            expect(InMemoryJsonFile(CHATS_FOLDER.path / "chat-2" / "prompt-queue.json").exists()).to(equal(True))

        with it("refuses a chat id that climbs out of the chats folder, naming it"):
            expect(lambda: Queue.of_chat("..\\escape-chat")).to(raise_error(ChatIdNotAnId, contain("escape-chat' is not a chat id")))

        with it("refuses a chat id that holds a folder separator"):
            expect(lambda: Queue.of_chat("chats/chat-2")).to(raise_error(ChatIdNotAnId))

        with it("refuses a chat id that names a drive"):
            expect(lambda: Queue.of_chat("C:chat-2")).to(raise_error(ChatIdNotAnId))

        with it("refuses a chat id of two dots"):
            expect(lambda: Queue.of_chat("..")).to(raise_error(ChatIdNotAnId))

        with it("refuses an empty chat id from a call that came from no chat"):
            expect(lambda: Queue.load(" ", call=SimpleNamespace(chat_id="", session=None))).to(raise_error(ChatIdNotAnId))

        with it("refuses a chat no chat folder is kept for, when the call came from another chat, naming it"):
            call = SimpleNamespace(chat_id="chat-1", session=None)
            expect(lambda: Queue.load("chat-9", call=call)).to(raise_error(ChatNotKnown, contain("no chat 'chat-9' is known")))

        with it("makes no folder for a chat it does not know"):
            try:
                Queue.load("chat-9", call=SimpleNamespace(chat_id="chat-1", session=None)).new_item("Report the defect", title="Report the defect")
            except ChatNotKnown:
                pass
            expect((CHATS_FOLDER.path / "chat-9").exists()).to(equal(False))

        with it("queues on another chat whose folder is kept"):
            (CHATS_FOLDER.path / "chat-2").mkdir(parents=True)
            Queue.load("chat-2", call=SimpleNamespace(chat_id="chat-1", session=None)).new_item("Report the defect", title="Report the defect")
            expect([prompt.text for prompt in Queue.of_chat("chat-2").prompts]).to(equal(["Report the defect"]))

        with it("queues on the calling chat's own queue the first time, before its folder is there"):
            Queue.load("chat-1", call=SimpleNamespace(chat_id="chat-1", session=None)).new_item("Write the scenarios", title="Write the scenarios")
            expect(InMemoryJsonFile(CHATS_FOLDER.path / "chat-1" / "prompt-queue.json").exists()).to(equal(True))

        with it("writes no queue outside the chats folder for a chat id it refuses"):
            try:
                Queue.of_chat("..\\escape-chat").new_item("Write the scenarios", title="Write the scenarios")
            except ChatIdNotAnId:
                pass
            expect((self.folder / "escape-chat").exists()).to(equal(False))

    with context("that the person sent a message to the chat"):
        with it("reads a question that asks for no work as only talk"):
            expect(self.queue.is_only_talk("why is there no flush button?")).to(equal({"is_only_talk": True}))

        with it("reads a question without its question mark as only talk"):
            expect(self.queue.is_only_talk("where is the flush button")).to(equal({"is_only_talk": True}))

        with it("reads an answer as only talk"):
            expect(self.queue.is_only_talk("yes")).to(equal({"is_only_talk": True}))

        with it("reads an acknowledgement as only talk"):
            expect(self.queue.is_only_talk("ok")).to(equal({"is_only_talk": True}))

        with it("reads a message of only marks as only talk"):
            expect(self.queue.is_only_talk("???")).to(equal({"is_only_talk": True}))

        with it("reads a question sent from a board viewer by the person's words alone, as only talk"):
            expect(self.queue.is_only_talk(f"{VIEWER_STATE}\n\n?")).to(equal({"is_only_talk": True}))

        with it("reads a request for work as work"):
            expect(self.queue.is_only_talk("Fix the Files app")).to(equal({"is_only_talk": False}))

        with it("reads a question that also asks for work as work"):
            expect(self.queue.is_only_talk("why is there no flush button? please add one")).to(equal({"is_only_talk": False}))

        with it("reads a long question as work, since it is likely to ask for something"):
            question = "why does the board show every epic twice when I open it from the chat bar after a repin of the lane?"
            expect(self.queue.is_only_talk(question)).to(equal({"is_only_talk": False}))

        with it("reads a message holding a paste as work, since a paste is the person's material for work"):
            expect(self.queue.is_only_talk('<pasted_content id="1">notes</pasted_content> ok?')).to(equal({"is_only_talk": False}))

        with it("reads a request for work sent from a board viewer as work"):
            expect(self.queue.is_only_talk(f"{VIEWER_STATE}\n\nPlease add a flush button")).to(equal({"is_only_talk": False}))

    with context("of a chat whose queue was never switched on"):
        with it("is off, so the chat's messages, hand-outs and robots stay out of the way"):
            expect(self.queue.is_on).to(equal(False))

        # Card 2ad151d9599f: the queue's answer says whether a message is noted, so the band decides nothing.
        with it("notes no message the person sends, its queue off"):
            expect(data_of(self.queue.show_whole())["is_message_note_due"]).to(equal(False))

        with context("that the person switches the queue on"):
            with before.each:
                self.queue.switch_on()

            with it("is on"):
                expect(self.queue.is_on).to(equal(True))

            with it("remembers it is on for the chat, read again from its file"):
                expect(Queue("chat-1", self.folder / "prompt-queue.json").is_on).to(equal(True))

            with it("keeps the prompts queued"):
                expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier"]))

            with it("stays on when a prompt is queued after"):
                self.queue.new_item("Fix the Files app", title="Fix the Files app")
                expect(self.queue.is_on).to(equal(True))

            with it("notes each message the person sends with the queue's goals"):
                expect(data_of(self.queue.show_whole())["is_message_note_due"]).to(equal(True))

            with context("that holds no card"):
                with before.each:
                    self.queue.clear()

                # A chat with no card got no rules, so its lead started the first goal with no strategy suggested.
                with it("notes each message the person sends, so the first goal is planned as every later one is"):
                    expect(data_of(self.queue.show_whole())["is_message_note_due"]).to(equal(True))

            with context("that the person then switches it off"):
                with before.each:
                    self.queue.switch_off()

                with it("is off"):
                    expect(self.queue.is_on).to(equal(False))

        with it("has sub-agent mode on, as a chat that never chose has it"):
            expect(self.queue.is_sub_agent_mode).to(equal(True))

        with context("that the person switches sub-agent mode off"):
            with before.each:
                self.queue.item(self.queue.prompts[0].id).assign("Sparky")
                self.queue.switch_sub_agent_mode_off()

            with it("remembers sub-agent mode is off for the chat, read again from its file"):
                expect(Queue("chat-1", self.folder / "prompt-queue.json").is_sub_agent_mode).to(equal(False))

            with it("leaves every card on its robot"):
                expect(self.queue.prompts[0].robot).to(equal("Sparky"))

            with it("keeps sub-agent mode off when the queue is switched on"):
                self.queue.switch_on()
                expect(self.queue.is_sub_agent_mode).to(equal(False))

            with context("that the person switches sub-agent mode on again"):
                with before.each:
                    self.queue.switch_sub_agent_mode_on()

                with it("has sub-agent mode on"):
                    expect(self.queue.is_sub_agent_mode).to(equal(True))

    with context("that the person sends cards to another chat"):
        with before.each:
            self.prior_chats = os.environ.get("CDD_CHATS_FOLDER")
            os.environ["CDD_CHATS_FOLDER"] = str(self.folder / "chats")
            self.other_chat = CHATS_FOLDER.path / "chat-2"
            self.other_chat.mkdir(parents=True)
            (self.other_chat / "chat.json").write_text(json.dumps({"name": "Fixes", "seen": time.time()}), encoding="utf-8")
            self.queue.new_item("Report the defect", title="Report the defect")
            self.first, self.second, self.third = (prompt.id for prompt in self.queue.prompts)
            self.queue.item(self.first).assign("Bolt")
            self.queue.bot("Bolt").set_theme("Whiteboard class diagram arrows")
            self.queue.item(self.first).set_steps([{"text": "Read the epic", "state": "done"}, {"text": "Write the stories", "state": "pending"}])
            self.queue.item(self.first).done()

        with after.each:
            if self.prior_chats is None:
                os.environ.pop("CDD_CHATS_FOLDER", None)
            else:
                os.environ["CDD_CHATS_FOLDER"] = self.prior_chats

        def sent_messages(self) -> list[dict]:
            return [stored_json(sent) for sent in sorted((self.other_chat / "waiting").glob("*.json"))]

        with context("that are selected, one done and one not"):
            with before.each:
                self.queue.send_to_chat([self.first, self.third], "chat-2")
                self.message = self.sent_messages()[0]["text"]

            with it("sends them to the chosen chat as one message it submits"):
                expect([sent["kind"] for sent in self.sent_messages()]).to(equal(["submit"]))

            with it("tells the chat to file each card on its own prompt queue with the queue's tools, doing none of its work now"):
                expect(self.message).to(contain("bot.new", "queue.new_item", "item.done", "item-step.done", "do none of their work now"))

            with it("tells the chat that a card naming no robot stays on the main chat's own queue"):
                expect(self.message).to(contain("stays on the main chat's queue"))

            with it("carries each card's text, in queue order"):
                expect(self.message.index("1. Write the scenarios") < self.message.index("2. Report the defect")).to(equal(True))

            with it("names a card's robot and the robot's theme"):
                expect(self.message).to(contain("robot: Bolt - Whiteboard class diagram arrows"))

            with it("carries each card's steps with their states, and whether it is done"):
                expect(self.message).to(contain("done: yes", "- [done] Read the epic", "- [pending] Write the stories"))

            with it("takes the sent cards off this queue, done or not"):
                expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Run the unit tier"]))

            with it("keeps a copy of the sent cards in the queue archive"):
                archived = [stored_json(saved) for saved in (self.folder / "queue-archive").glob("*.json")]
                expect([[prompt["text"] for prompt in copy["prompts"]] for copy in archived]).to(equal([["Write the scenarios", "Report the defect"]]))

        with context("whose first card has a file attached"):
            with before.each:
                self.queue.item(self.first).attach("screenshot.png", "image/png", "iVBORw0KGgo=")
                self.attached = self.queue.item(self.first).attachments[0]
                self.queue.send_to_chat([self.first], "chat-2")

            with it("keeps the file, since the other chat is told where it is"):
                expect(Path(self.attached).is_file()).to(equal(True))

            with it("names the file in the message"):
                expect(self.sent_messages()[0]["text"]).to(contain(f"attachments: {self.attached}"))

        with it("names the theme of a card's robot that the queue spells otherwise, matching the name with no regard to case"):
            kept = InMemoryJsonFile(self.folder / "prompt-queue.json")
            held = kept.read()
            held["prompts"][1]["robot"] = "gizmo"
            kept.write({**held, "themes": {"Gizmo": "Files menu"}})
            self.queue.send_to_chat([self.second], "chat-2")
            expect(self.sent_messages()[0]["text"]).to(contain("robot: gizmo - Files menu"))

        with context("whose card's text and step hold several lines"):
            with before.each:
                self.queue.item(self.third).edit("Do these:\n1. first thing\n2. second thing\n   done: yes")
                self.queue.item(self.third).set_steps([{"text": "s1\n- [done] s2", "state": "in_progress"}])
                self.queue.send_to_chat([self.third], "chat-2")
                self.message = self.sent_messages()[0]["text"]

            with it("sends the card's text whole, each later line marked as going on from the line above"):
                expect(self.message).to(contain("1. Do these:\n   > 1. first thing\n   > 2. second thing\n   >    done: yes\n   done: no\n"))

            with it("sends a step's text whole, each later line marked as going on from the line above"):
                expect(self.message).to(contain("   - [in_progress] s1\n     > - [done] s2"))

            with it("tells the chat that a line marked > goes on from the line above, in the same card"):
                expect(self.message).to(contain("A line starting > goes on from the line above it"))

        with context("whose queue archive cannot be written"):
            with before.each:
                blocked = self.folder / "not-a-folder"
                blocked.write_text("x", encoding="utf-8")
                self.blocked_queue = Queue("chat-1", self.folder / "prompt-queue.json", archive=blocked)

            with it("sends nothing, so a send that fails never leaves the card on both queues"):
                expect(lambda: self.blocked_queue.send_to_chat([self.first], "chat-2")).to(raise_error(OSError))
                expect(self.sent_messages()).to(equal([]))

            with it("keeps every card on this queue"):
                expect(lambda: self.blocked_queue.send_to_chat([self.first], "chat-2")).to(raise_error(OSError))
                expect(len(self.queue.prompts)).to(equal(3))

        with context("that the other chat stops being connected as the cards are sent"):
            with before.each:
                (self.other_chat / "chat.json").write_text(json.dumps({"name": "Fixes", "seen": 0}), encoding="utf-8")

            with it("keeps no copy of the cards in the queue archive, since none left the queue"):
                expect(lambda: self.queue.send_to_chat([self.first], "chat-2")).to(raise_error(ChatNotConnectedError))
                expect(list((self.folder / "queue-archive").glob("*.json"))).to(equal([]))

        with it("refuses a card the queue does not hold, sending nothing and taking nothing off"):
            expect(lambda: self.queue.send_to_chat([self.first, "gone"], "chat-2")).to(raise_error(PromptNotQueued))
            expect([len(self.sent_messages()), len(self.queue.prompts)]).to(equal([0, 3]))

        with it("refuses a send with no card selected"):
            expect(lambda: self.queue.send_to_chat([], "chat-2")).to(raise_error(NoPromptsToSend))

        with it("refuses to send the cards to the chat whose queue they are on"):
            expect(lambda: self.queue.send_to_chat([self.first], "chat-1")).to(raise_error(PromptsSentToOwnChat))

        with it("refuses a chat that is not connected, keeping every card"):
            (self.other_chat / "chat.json").write_text(json.dumps({"name": "Fixes", "seen": 0}), encoding="utf-8")
            expect(lambda: self.queue.send_to_chat([self.first], "chat-2")).to(raise_error(ChatNotConnectedError))
            expect(len(self.queue.prompts)).to(equal(3))

        with it("refuses a chat id that climbs out of the chats folder"):
            expect(lambda: self.queue.send_to_chat([self.first], "..\\escape-chat")).to(raise_error(ChatIdNotAnId))

    with context("that the queue holds a long history of done prompts"):
        with before.each:
            steps = [{"text": f"Step {number} of the work, said in a whole sentence", "state": "done"} for number in range(1, 6)]
            done = [{"id": f"done{place:08d}", "text": f"Done prompt {place}, with the whole of what was asked in it", "steps": steps, "attachments": [f"attachments/done{place}.png"], "is_done": True} for place in range(100)]
            open_steps = [{"text": "Write the failing spec", "state": "pending"}, {"text": "Fix the code", "state": "pending"}]
            open_prompts = [{"id": f"open{place:08d}", "text": f"Open prompt {place}", "steps": open_steps, "is_done": False} for place in range(3)]
            put_text(self.folder / "prompt-queue.json", json.dumps({"prompts": [*done, *open_prompts], "is_on": True}))
            self.answer = data_of(self.queue)

        with it("answers under 20,000 characters, so the chat's tool result limit never refuses it"):
            expect(len(json.dumps(self.answer)) < 20_000).to(equal(True))

        with it("answers every open prompt in full, with its steps"):
            opened = [prompt for prompt in self.answer["prompts"] if not prompt["is_done"]]
            expect([len(prompt["steps"]) for prompt in opened]).to(equal([2, 2, 2]))

        with it("answers only the latest ten done prompts, each as its id, text, title, that it is done, its robot and its steps"):
            done = [prompt for prompt in self.answer["prompts"] if prompt["is_done"]]
            expect([(prompt["id"], sorted(prompt)) for prompt in done]).to(equal([(f"done{place:08d}", ["id", "is_done", "robot", "steps", "text", "title"]) for place in range(90, 100)]))

        # Card 837b2f905d8b: the person's tick of a card's last review step marks it done, and its steps vanished from the band.
        with it("answers each of the latest done prompts with its steps, so the band still shows the work it did"):
            done = [prompt for prompt in self.answer["prompts"] if prompt["is_done"]]
            expect({len(prompt["steps"]) for prompt in done}).to(equal({5}))

        with it("counts the done prompts it left out"):
            expect(self.answer["done_left_out"]).to(equal(90))

        with it("keeps every done prompt's steps in the queue's file, for reopen to start again"):
            expect(len(self.queue.prompts[0].listed_steps)).to(equal(5))

        with it("moves a prompt to a place counted among the prompts it answers"):
            self.queue.item("open00000002").move(0)
            expect([prompt["id"] for prompt in data_of(self.queue)["prompts"]][:2]).to(equal(["open00000002", "done00000090"]))


with describe("the words the prompt queue mod sends"):

    with context("that the mod tests answer with their own copy of the words"):

        with it("holds the same words as queue-instructions.md, so a test of a sent message tests the words the mod sends"):
            hooks = Path(__file__).parent / "hooks" / "queue"
            fixture = (hooks / "queue-instructions.test.fixture.ts").read_text(encoding="utf-8")
            copied = json.loads(fixture.split("export const QUEUE_INSTRUCTIONS_COPY = ", 1)[1])
            expect(copied).to(equal((hooks / "queue-instructions.md").read_text(encoding="utf-8")))


with describe("the lead's rule for heavy and e2e specs while robots work"):

    with context("that the queue's instructions tell the lead when to run them"):

        with before.all:
            words = (Path(__file__).parent / "hooks" / "queue" / "queue-instructions.md").read_text(encoding="utf-8")
            self.rule = words.split("## Test only what changed", 1)[1].split("\n## ", 1)[0]

        with it("lists the heavy and e2e specs a robot's reports name, and runs none while it still has cards"):
            expect(self.rule).to(contain("the lead adds the heavy and e2e specs its report names to that robot's list and runs none of them."))

        with it("asks the person once a robot has finished all its cards, and runs only the specs of what it changed"):
            expect(self.rule).to(contain("When a robot has finished all its cards, the lead asks the person", "on their yes runs those specs alone: the ones of the code that robot changed, and no others."))

        with it("batches anything else that takes over a minute the same way"):
            expect(self.rule).to(contain("Anything else that takes over a minute, such as a timing script, an install or a server restart, is batched the same way."))

        with it("keeps the whole heavy and e2e tiers for when the person asks"):
            expect(self.rule).to(contain("The whole heavy and e2e tiers run only when the person asks"))


# Card 53dbd3b2912d (the person, 2026-12-14): "accept messages and decision messages aren't clear ... this needs to be
# readable by a person!" A review summary that opened with a commit id, class names and file:line made the person read
# the code to learn whether the work was safe.
PLAIN_FORM_IN_ORDER = r"(?s)the verdict or the question, in one sentence.*what could go wrong, and for whom.*the one you recommend first.*References:"

with describe("the words the lead is told to write for the person"):

    with context("that the queue's instructions give one plain form for a summary, a decision and a question"):

        with before.all:
            words = (Path(__file__).parent / "hooks" / "queue" / "queue-instructions.md").read_text(encoding="utf-8")
            self.sections = {section.split("\n", 1)[0]: section for section in words.split("\n## ")[1:]}

        with it("puts the verdict or the question first, each problem as what could go wrong for whom, the recommended choice first, and the references last"):
            expect(self.sections.get("Write for the person", "")).to(match(PLAIN_FORM_IN_ORDER))

        with it("gives the reviewer's summary that form, so the [review summary] step opens with whether the work is safe"):
            expect(self.sections["Review a robot's card"]).to(contain("{write for the person}"))

        with it("gives a decision put back on the queue that form, its question first and its recommendation first among the choices"):
            expect(self.sections["No answer to a decision"]).to(contain("{write for the person}"))

        with it("gives the lead that form with the queue's rules, in sub-agent mode and at each hand-out alike"):
            expect([name for name in ("Queue", "Sub-agent mode", "Hand out") if "{write for the person}" not in self.sections[name]]).to(equal([]))


# Card 0b97ea5540f5 (the person, 2026-12-14): "size items in queue so an individual item is done in about an hour ...
# shape items so there are discrete units of feedback and review ... focus around the feedback the practice can provide".
with describe("the size of each card the lead and robots make"):

    with context("that the queue's instructions say how big a card is"):

        with before.all:
            words = (Path(__file__).parent / "hooks" / "queue" / "queue-instructions.md").read_text(encoding="utf-8")
            self.sections = {section.split("\n", 1)[0]: section for section in words.split("\n## ")[1:]}
            self.rule = self.sections.get("Size each card", "")

        with it("makes each card about an hour of work"):
            expect(self.rule).to(contain("about an hour of work"))

        with it("shapes each card around one piece of feedback the person gives"):
            expect(self.rule).to(contain("one piece of feedback"))

        with it("cuts cards along what the practice in use shows the person for review"):
            expect(self.rule).to(contain("what that practice shows the person for review"))

        with it("makes work of days several cards and folds work of minutes into the card beside it"):
            expect(self.rule).to(match(r"(?s)days becomes several cards.*minutes folds into the card beside it"))

        with it("shows a worked split"):
            expect(self.rule).to(contain("For example"))

        with it("has the lead give a robot's card its goal, what done looks like and its code area, its steps only a draft"):
            expect(self.rule).to(contain("any steps on it are a draft"))

        with it("is given with the queue's rules, in sub-agent mode, at each hand-out and when a review queues fixes"):
            expect([name for name in ("Queue", "Sub-agent mode", "Hand out", "Review a robot's card") if "{size each card}" not in self.sections[name]]).to(equal([]))

    with context("that the tools making cards say it"):

        with it("tells queue.new_item, bot.new and item.split to make each card about an hour"):
            from tools.prompt_queue.prompt_queue import Bot, Item
            expect([tool.__qualname__ for tool in (Queue.new_item, Bot.new, Item.split) if "about an hour" not in (tool.__doc__ or "")]).to(equal([]))

    with context("that the robot brief says what a robot does with a card far bigger"):

        with it("has the robot split it into cards of its own and tell the lead"):
            brief = (Path(__file__).parent / "hooks" / "queue" / "robot-brief.md").read_text(encoding="utf-8")
            expect(brief).to(contain("much bigger than about an hour"))


with describe("the words a robot is told to write for the person"):

    with context("that the global robot instructions give the plain form for a question, a decision and a report"):

        with before.all:
            from tools.prompt_queue.robot_brief import GLOBAL_BRIEF
            self.rule = GLOBAL_BRIEF.read_text(encoding="utf-8").partition("## Writing what the person reads")[2].split("\n## ", 1)[0]

        with it("puts the verdict or the question first, each problem as what could go wrong for whom, the recommended choice first, and the references last"):
            expect(self.rule).to(match(PLAIN_FORM_IN_ORDER))

        with it("names the open question, the decision and the done report as what it covers"):
            expect([kind for kind in ("open question", "decision", "report") if kind not in self.rule]).to(equal([]))


with describe("the robot brief every robot reads"):

    with context("that the hand-out names it by its whole path instead of copying its rules"):

        with before.all:
            self.brief = (Path(__file__).parent / "hooks" / "queue" / "robot-brief.md").read_text(encoding="utf-8")

        with it("tells the robot to put its own task list on its card with item.set_steps before it starts"):
            expect(self.brief).to(contain("item.set_steps"))

        with it("tells a robot that steps the lead wrote are a draft it rewrites once it has read the code"):
            expect(self.brief).to(contain("Steps the lead wrote are a draft"))

        with it("keeps the card as the robot's only task list"):
            expect(self.brief).to(contain("The card is your only task list"))

        with it("tells a robot to add a step it finds along the way with item.add_step"):
            expect(self.brief).to(contain("Add a step you find along the way with item.add_step"))

        with it("tells the robot to report a failing test in another robot's area to the lead, never fix it"):
            expect(self.brief).to(contain("A failing test in another robot's area is that robot's: never fix it, and report it to the lead"))

        with it("tells the robot to tick each task with item-step.done"):
            expect(self.brief).to(contain("item-step.done"))

        with it("tells the robot to write what it found and decided into its step's text, so a robot after a reload picks up from it"):
            expect(self.brief).to(contain("Write what you find or decide into that step with item-step.edit"))

        with it("tells the robot to commit each finished step's files before ticking it"):
            expect(self.brief).to(contain("commit that step's files"))

        with it("keeps generated practice content uncommitted until the person accepts it"):
            expect(self.brief).to(contain("leave it uncommitted until the person accepts it"))

        with it("has the report link each file for the person to review by its whole path"):
            expect(self.brief).to(contain("each file as a link to its whole path"))

        with it("has the robot answer an open question from the sources before it goes to the person"):
            expect(self.brief).to(contain("Answer each question a source answers yourself"))

        with it("tells a robot that behaviour a story carries over is answered by the code that does it today, never asked"):
            expect(self.brief).to(contain("What a story carries over is answered by the code"))

        with it("tells a robot started on a card another robot left to read its steps first and go on from the first not done"):
            expect(self.brief).to(contain("read its steps first and go on from the first step not done"))

        with it("tells the robot to name each step's CDD tool from the robots' official CDD tool list, unless the card names one"):
            expect(self.brief).to(contain("robot-cdd-tools.md"))

        with it("has the robot tick each step with item-step.done alone, which starts the next, as the tool does"):
            expect(self.brief).not_to(contain("item-step.on"))

        with it("leaves a [human review] step to the person"):
            expect(self.brief).to(contain('"[human review]" is the person\'s'))

        with it("tells the robot to run no heavy or e2e spec while robots are working"):
            expect(self.brief).to(contain("Run no heavy or e2e spec while robots are working"))

        with it("keeps a restart, reload, redeploy or retest off its small cards, for its final card"):
            expect(self.brief).to(contain("as your final card"))

        with it("has every report give card, robot, commits, files, specs run, heavy and e2e still to run, and open questions, in that order"):
            fields = ["Card:", "Robot:", "Commits:", "Files:", "Specs run:", "Heavy and e2e still to run:", "Open questions:"]
            places = [self.brief.index(field) for field in fields]
            expect(places).to(equal(sorted(places)))

with describe("the robots' official CDD tool list"):

    with context("that the lead and every robot choose each step's CDD tool from"):

        with before.all:
            self.tools = (Path(__file__).parent / "hooks" / "queue" / "robot-cdd-tools.md").read_text(encoding="utf-8")

        with it("names a fidelity tool of each practice for each stage it has"):
            fidelities = ["stories-story-map", "stories-scenarios", "stories-acceptance-tests", "stories-hardening", "ddd-bounded-context", "ddd-model", "ddd-tactics", "ux-ia", "ux-mockup", "ux-front-end-code", "clean-engineering-modules", "clean-engineering-model", "clean-engineering-code", "bdd-behavior", "bdd-realization", "bdd-development", "bdd-hardening"]
            expect([fidelity for fidelity in fidelities if f"`{fidelity}`" not in self.tools]).to(equal([]))

        with it("names the actions a step runs on a fidelity"):
            expect([action for action in ["generate.generate", "validate.validate", "render.render", "sketch.sketch", "satisfy.satisfy"] if action not in self.tools]).to(equal([]))

        with it("gives the format each stage writes: drawio for discovery a person looks at, markdown for specification, code for implementation"):
            expect([words in self.tools for words in ["Discovery: `drawio` for a diagram a person will look at", "Specification: `markdown`", "Implementation: code"]]).to(equal([True, True, True]))

        with it("names the pattern overlays the lead chooses from the architecture"):
            expect([overlay in self.tools for overlay in ["`cdd_architecture`", "`cdd_claude_mod`", "`lern_domain_driven`"]]).to(equal([True, True, True]))



with describe("a robot's runs"):

    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made())
        self.queue = Queue("chat-1", self.folder / "prompt-queue.json")
        self.ids = self.queue.new_bot("Sparky", "Scenarios", [{"text": "Write the scenarios", "title": "Write the scenarios"}, {"text": "Validate them", "title": "Validate them"}])["ids"]

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("that its sub-agent ends a turn with its card done"):

        with before.each:
            self.queue.item(self.ids[0]).done()
            self.queue.bot("Sparky").record_run(self.ids[0], 42000, 300)

        with it("keeps the run beside the queue: the robot, its card, its tokens, its seconds and done"):
            run = json.loads((self.folder / "robot-runs.jsonl").read_text(encoding="utf-8").splitlines()[0])
            expect({key: run[key] for key in ("robot", "card", "tokens", "seconds", "outcome")}).to(equal({"robot": "Sparky", "card": self.ids[0], "tokens": 42000, "seconds": 300, "outcome": "done"}))

    with context("that its sub-agent ends a turn with its card not done"):

        with it("keeps the run as stopped with the card not done"):
            self.queue.bot("Sparky").record_run(self.ids[1], 8000, 60)
            run = json.loads((self.folder / "robot-runs.jsonl").read_text(encoding="utf-8").splitlines()[0])
            expect(run["outcome"]).to(equal("stopped, card not done"))

    with context("that its card waits on the person"):

        with it("keeps the run as waiting on the person"):
            self.queue.item(self.ids[1]).wait_on_person()
            self.queue.bot("Sparky").record_run(self.ids[1], 8000, 60)
            run = json.loads((self.folder / "robot-runs.jsonl").read_text(encoding="utf-8").splitlines()[0])
            expect(run["outcome"]).to(equal("waiting on the person"))

    with context("that the lead asks for every robot's runs"):

        with it("adds up each robot's runs, tokens and seconds, and counts how each run ended"):
            self.queue.item(self.ids[0]).done()
            self.queue.bot("Sparky").record_run(self.ids[0], 42000, 300)
            self.queue.bot("Sparky").record_run(self.ids[1], 8000, 60)
            expect(self.queue.robot_runs()).to(equal({"robots": [{"robot": "Sparky", "runs": 2, "tokens": 50000, "seconds": 360, "outcomes": {"done": 1, "stopped, card not done": 1}}]}))

        with it("answers no robots while none has run"):
            expect(self.queue.robot_runs()).to(equal({"robots": []}))


# Card d81405192281: every robot's band asks the cdd server for each segment of the queue, and making one read the
# queue's file 97 times, holding the interpreter while every edit and check of the server waited behind it.
with description("a queue answered in segments to every robot polling it"):
    with before.all:
        prompt_queue_module.KeptJsonFile = InMemoryJsonFile

    with after.all:
        prompt_queue_module.KeptJsonFile = KeptJsonFile

    with before.each:
        InMemoryJsonFile.forget_all()
        self.made = SPEC_FOLDERS.since()
        self.path = Path(SPEC_FOLDERS.made()) / "prompt-queue.json"
        self.queue = Queue("chat-1", self.path)
        for number in range(2):
            self.queue.new_item(f"Card {number}: " + "a step to work " * 4000, title=f"Card {number}")
        self.first = self.queue.show_segment(1)

    with after.each:
        self.made.remove()

    with context("that six robots ask for every segment, the queue unchanged"):
        with before.each:
            reads = InMemoryJsonFile._read_kept
            self.reads = []
            with patch.object(InMemoryJsonFile, "_read_kept", autospec=True, side_effect=lambda file: (self.reads.append(file.path), reads(file))[1]):
                self.answers = [[Queue("chat-1", self.path).show_segment(number) for number in range(1, self.first["count"] + 1)] for _robot in range(6)]

        with it("should read the queue's file for none of them after the first segment"):
            expect(self.reads).to(equal([]))

        with it("should answer each robot the same segments"):
            expect([[segment["text"] for segment in answer] for answer in self.answers[1:]]).to(equal([[segment["text"] for segment in self.answers[0]]] * 5))

    with context("that a card changes between two robots' segments"):
        with it("should answer the second robot the changed card"):
            Queue("chat-1", self.path).prompts[0].done()
            segments = [Queue("chat-1", self.path).show_segment(number) for number in range(1, self.first["count"] + 1)]
            expect(json.loads("".join(segment["text"] for segment in segments))["prompts"][0]["is_done"]).to(equal(True))


# Real questions put to the person, as their cards asked them (cards 1d7ebeb7ac96, be16aedd4456 and 29eec4f84d4a).
CHOICES_ON_LINES = "[human review] Should the file menu add to an area?\nProblems:\n1. It is slow.\nChoices:\n1. Yes, as written (recommended).\n2. No: the story goes.\nReferences: story-map.md."
CHOICES_IN_A_SENTENCE = "[human review] Safe to keep.\nChoices: 1) Refuse it, on one small card (recommended). 2) Keep it allowed.\nReferences: building_blocks.py ~322."
CHOICES_BY_LETTER = "[human review] What target should a refresh have?\n   a. (recommended) 5 seconds a file.\n   b. 1 second, as an edit."


def queue_of(*cards: tuple[str, list[tuple[str, str]]]) -> Queue:
    """A queue of cards, each its text and its steps, a step its words and its state."""
    folder = SPEC_FOLDERS.made()
    queue = Queue("chat-1", Path(folder) / "prompt-queue.json")
    for text, steps in cards:
        card = queue.new_item(text, title=text)["id"]
        queue.item(card).set_steps([{"text": words, "state": state} for words, state in steps])
    return queue


def answered(question: str, answer: str) -> SimpleNamespace:
    """The person's answer to question, the one step of a card: what item.answer answered, the step as it stands after
    it, and how many cards the queue then holds."""
    queue = queue_of(("Build the menu", [(question, "pending")]))
    outcome = queue.item(queue.prompts[0].id).answer(1, answer)
    return SimpleNamespace(outcome=outcome, step=queue.prompts[0].listed_steps[0], cards=len(queue.prompts))


with description("the person's answer to a decision that asks several questions or lists choices"):
    with before.all:
        prompt_queue_module.JsonFile = InMemoryJsonFile
        prompt_queue_module.KeptJsonFile = InMemoryJsonFile

    with after.all:
        prompt_queue_module.JsonFile = JsonFile
        prompt_queue_module.KeptJsonFile = KeptJsonFile

    with before.each:
        self.made = SPEC_FOLDERS.since()

    with after.each:
        self.made.remove()

    with context("with a yes on every line"):
        with it("should approve the decision, however each line is numbered"):
            outcomes = {answer: answered(CHOICES_ON_LINES, answer).outcome["outcome"] for answer in ("1 yes\n2 yes", "1. yes\n\n2) ok", "yes\nyes", "1 yes")}
            expect(outcomes).to(equal(dict.fromkeys(outcomes, "approved")))

        with it("should open no card"):
            expect(answered(CHOICES_ON_LINES, "1 yes\n2 yes").cards).to(equal(1))

    with context("with a yes on one line and something else on another"):
        with it("should send the card back"):
            outcomes = {answer: answered(CHOICES_ON_LINES, answer).outcome["outcome"] for answer in ("1 yes\n2 no", "1 yes\n2 yes, but move the legend", "1 yes\n2 the second one is slow")}
            expect(outcomes).to(equal(dict.fromkeys(outcomes, "sent back")))

    with context("with only the number or the letter of a choice"):
        with it("should answer the words of the choice made, for its robot to act on"):
            choices = [answered(question, answer).outcome for question, answer in ((CHOICES_ON_LINES, "1"), (CHOICES_ON_LINES, "2."), (CHOICES_IN_A_SENTENCE, "1"), (CHOICES_IN_A_SENTENCE, "option 2"), (CHOICES_BY_LETTER, "A"))]
            expect(choices).to(equal([{"ok": True, "outcome": "choice made", "choice": choice} for choice in (
                "Yes, as written (recommended).", "No: the story goes.", "Refuse it, on one small card (recommended).", "Keep it allowed.", "(recommended) 5 seconds a file.")]))

        with it("should tick the step, keeping the choice's words beside the person's"):
            step = answered(CHOICES_BY_LETTER, "b").step
            expect([step["state"], step["text"].removeprefix(CHOICES_BY_LETTER)]).to(equal(["done", f' — answered {time.strftime("%Y-%m-%d")}: "b", choosing: 1 second, as an edit.']))

        with it("should open no card for further work"):
            expect(answered(CHOICES_IN_A_SENTENCE, "2").cards).to(equal(1))

    with context("with a number the question gives no choice"):
        with it("should send the card back"):
            outcomes = [answered(question, answer).outcome["outcome"] for question, answer in ((CHOICES_ON_LINES, "3"), (CHOICES_BY_LETTER, "c"), ("[human review] Two faults:\n1. It is slow.\n2. It is wrong.", "1"))]
            expect(outcomes).to(equal(["sent back"] * 3))


with description("the person's Accept all on a queue holding reviews it does not reach"):
    with before.all:
        prompt_queue_module.JsonFile = InMemoryJsonFile
        prompt_queue_module.KeptJsonFile = InMemoryJsonFile

    with after.all:
        prompt_queue_module.JsonFile = JsonFile
        prompt_queue_module.KeptJsonFile = KeptJsonFile

    with before.each:
        self.made = SPEC_FOLDERS.since()

    with after.each:
        self.made.remove()

    with it("should name a review left on a card marked done before the work in front of it was"):
        queue = queue_of(("Refuse the rename", [("Read it", "done"), ("Fix it", "in_progress"), ("Commit it", "pending"), ("[human review] Is it refused now?", "pending")]))
        card = queue.prompts[0].id
        queue.item(card).done()
        expect(queue.accept_reviews()).to(equal({"ok": True, "accepted": 0, "left": [
            {"item": card, "step": 4, "question": "Is it refused now?", "why": "its card is marked done, with steps 2, 3 before it not done", "is_card_done": True}]}))

    with it("should name a review left behind work not done on an open card"):
        queue = queue_of(("Draw the map", [("Draw it", "in_progress"), ("[human review] Does it read well?", "pending")]))
        expect(queue.accept_reviews()["left"]).to(equal([{"item": queue.prompts[0].id, "step": 2, "question": "Does it read well?", "why": "step 1 before it is not done", "is_card_done": False}]))

    with it("should name a decision a card asks itself, which only an answer settles"):
        queue = queue_of(("[decision required] Merge to main now?", []))
        expect(queue.accept_reviews()["left"]).to(equal([{"item": queue.prompts[0].id, "step": 0, "question": "[decision required] Merge to main now?", "why": "the card asks it itself, so it needs the person's answer", "is_card_done": False}]))

    with it("should name nothing when it accepted every review"):
        queue = queue_of(("Draw the map", [("Draw it", "done"), ("[human review] Does it read well?", "pending")]))
        expect(queue.accept_reviews()).to(equal({"ok": True, "accepted": 1, "left": []}))
