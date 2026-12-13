"""Heavy spec: an agent's chat queues and works through its prompts with the queue, bot, item and item-step tools of a real cdd server."""
import json
import os
import sys
import shutil
from unittest.mock import patch
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.chat.chat import CHATS_FOLDER
from harness.installation.json_file import JsonFile, JsonFileBusy
from harness.mcp.spec_support import SpecChat, SpecServer
from tools.prompt_queue.prompt_queue import Queue, QueueFileUnreadable
from space.session.spec_support.spec_folders import SPEC_FOLDERS

TOOLSETS = tuple(f"tools.prompt_queue.prompt_queue:{toolset}" for toolset in ("Queue", "Bot", "Item", "ItemStep"))


def texts(queue: dict) -> list[str]:
    return [prompt["text"] for prompt in queue["prompts"]]


# (S) Agent --> Queue Prompts Through The Cdd Server
with description("a chat's prompt queue through the cdd server") as self:
    with before.all:
        # Chat folders go to a throwaway folder, never the person's own ~/.claude/cdd-chats.
        self.prior_chats = os.environ.get("CDD_CHATS_FOLDER")
        os.environ["CDD_CHATS_FOLDER"] = SPEC_FOLDERS.made(prefix="queue-chats-")
        self.server = SpecServer(TOOLSETS)
        self.server.start()
        self.project = Path(SPEC_FOLDERS.made(prefix="queue-project-"))
        self.chat = SpecChat(self.server, self.project)

    with after.all:
        self.server.stop()
        if self.prior_chats is None:
            os.environ.pop("CDD_CHATS_FOLDER", None)
        else:
            os.environ["CDD_CHATS_FOLDER"] = self.prior_chats

    with context("that the agent queues a list of work naming no chat"):
        with before.all:
            self.queued = [self.chat.answer("queue.new_item", chat="", text=text, title=text)["id"] for text in ["Write the scenarios", "Run the unit tier"]]

        with it("should hold the work on the calling chat's queue, in order"):
            expect(texts(self.chat.answer("queue.show_whole", chat=""))).to(equal(["Write the scenarios", "Run the unit tier"]))

        with context("that the agent marks the first prompt done"):
            with before.all:
                self.chat.answer("item.done", chat="", item=self.queued[0])
                self.left = self.chat.answer("queue.show_whole", chat="")

            with it("should keep the prompt in its place, marked done"):
                expect([(prompt["text"], prompt.get("is_done", False)) for prompt in self.left["prompts"]]).to(equal([("Write the scenarios", True), ("Run the unit tier", False)]))

            with context("that the person sends a message about the done goal"):
                with before.all:
                    self.chat.answer("item.add_interruption", chat="", item=self.queued[0], text="cut the text with an ellipsis", title="cut the text with an ellipsis")
                    self.filed = self.chat.answer("queue.show_whole", chat="")

                with it("should file it under that goal as a step not started, marked as the person's interruption, and open the goal again"):
                    goal = self.filed["prompts"][0]
                    expect([goal["steps"], goal.get("is_done", False)]).to(equal([[{"text": "[interruption] cut the text with an ellipsis", "state": "pending", "title": "cut the text with an ellipsis"}], False]))

                with after.all:
                    self.chat.answer("item.done", chat="", item=self.queued[0])

            with context("that the person flushes the queue"):
                with before.all:
                    self.chat.answer("queue.flush", chat="")
                    self.flushed = self.chat.answer("queue.show_whole", chat="")

                # The chat works in its project's main session, whose work folder keeps the queue archive.
                with it("should keep a copy of the prompts flush takes off, as JSON in the queue archive of the session the chat works in"):
                    archive = self.project / ".sessions" / "main" / "queue-archive"
                    archived = [json.loads(saved.read_text(encoding="utf-8")) for saved in archive.glob("*.json")]
                    expect([[prompt["text"] for prompt in copy["prompts"]] for copy in archived]).to(equal([["Write the scenarios"]]))

                with it("should leave the work still to do"):
                    expect(texts(self.flushed)).to(equal(["Run the unit tier"]))

        with context("that the lead clears the queue"):
            with before.all:
                self.answered = self.chat.answer("queue.clear", chat="")
                self.cleared = self.chat.answer("queue.show_whole", chat="")

            with it("should keep a copy of the whole queue file in the queue archive of the session the chat works in"):
                archive = self.project / ".sessions" / "main" / "queue-archive"
                copies = [json.loads(saved.read_text(encoding="utf-8")) for saved in archive.glob("prompt-queue-*.json")]
                expect([texts(copy) for copy in copies]).to(equal([["Run the unit tier"]]))

            with it("should empty the queue"):
                expect(texts(self.cleared)).to(equal([]))

            with it("should answer only that it worked"):
                expect(self.answered).to(equal({"ok": True}))

        with context("that another chat reads its own queue"):
            with it("should hold none of this chat's work"):
                expect(texts(SpecChat(self.server, self.project).answer("queue.show_whole", chat=""))).to(equal([]))

    with context("that an agent names a chat by a path out of the chats folder"):
        with before.all:
            _, self.refusal = self.chat.call("queue.new_item", chat="..\\escape-chat", text="Run the heavy tier", title="Run the heavy tier")

        with it("should refuse the call, since a chat id is never a path"):
            expect(self.refusal).to(contain("escape-chat' is not a chat id"))

        with it("should write no queue outside the chats folder"):
            expect((CHATS_FOLDER.path.parent / "escape-chat").exists()).to(equal(False))

    # Exploratory testing, sparky-09: a mistyped chat id made a new queue nobody reads, and the call answered success.
    with context("that an agent queues work on a chat the server has never seen"):
        with before.all:
            _, self.unknown_refusal = self.chat.call("queue.new_item", chat="some-other-chat", text="Report the defect", title="Report the defect")

        with it("should refuse the call, naming the chat"):
            expect(self.unknown_refusal).to(contain("no chat 'some-other-chat' is known"))

        with it("should make no folder for that chat"):
            expect((CHATS_FOLDER.path / "some-other-chat").exists()).to(equal(False))

    with context("that an agent splits a goal that gathered the person's interruptions"):
        with before.all:
            self.split_chat = SpecChat(self.server, self.project)
            goal = self.split_chat.answer("queue.new_item", chat="", text="Write the scenarios", title="Write the scenarios")["id"]
            self.split_chat.answer("queue.new_item", chat="", text="Run the unit tier", title="Run the unit tier")
            self.split_chat.answer("item.add_interruption", chat="", item=goal, text="Fix the Files app", title="Fix the Files app")
            self.split_chat.answer("item.split", chat="", item=goal)
            self.split = self.split_chat.answer("queue.show_whole", chat="")

        with it("should put the interruption on a card of its own right after the goal"):
            expect(texts(self.split)).to(equal(["Write the scenarios", "[interruption] Fix the Files app", "Run the unit tier"]))

        with it("should leave the goal no step from it"):
            expect(self.split["prompts"][0]["steps"]).to(equal([]))

    with context("that the person edits in place on a done card whose steps are all done"):
        with before.all:
            self.edit_chat = SpecChat(self.server, self.project)
            self.goal = self.edit_chat.answer("queue.new_item", chat="", text="Write the scenarios", title="Write the scenarios")["id"]
            self.edit_chat.answer("item.set_steps", chat="", item=self.goal, steps=[{"text": "Read the epic", "state": "done"}, {"text": "Write them", "state": "done"}])
            self.edit_chat.answer("item.done", chat="", item=self.goal)
            self.edit_chat.answer("item-step.edit", chat="", item=self.goal, step=2, text="Write them all")
            self.edit_chat.answer("item.add_step", chat="", item=self.goal, text="Render the map")
            self.edited = self.edit_chat.answer("queue.show_whole", chat="")["prompts"][0]

        with it("should change the step's text and add the new task last, every done step still done"):
            expect(self.edited["steps"]).to(equal([{"text": "Read the epic", "state": "done"}, {"text": "Write them all", "state": "done"}, {"text": "Render the map", "state": "pending"}]))

        with it("should open the card again, since it has work again"):
            expect(self.edited.get("is_done", False)).to(equal(False))

    with context("that an agent gives a step a state a step does not have"):
        with before.all:
            self.steps_chat = SpecChat(self.server, self.project)
            self.goal = self.steps_chat.answer("queue.new_item", chat="", text="Write the scenarios", title="Write the scenarios")["id"]
            _, self.refusal = self.steps_chat.call("item.set_steps", chat="", item=self.goal, steps=[{"text": "Read the epic", "state": "completed"}])

        with it("should refuse the call, naming the state and the three a step has"):
            expect(self.refusal).to(contain("'completed' is not a step's state, which is one of pending, in_progress, done"))

        with it("should leave the prompt without steps"):
            expect(self.steps_chat.answer("queue.show_whole", chat="")["prompts"][0]["steps"]).to(equal([]))

    with context("that an agent creates a bot with its items, then saves the queue and builds another chat's queue from it"):
        with before.all:
            self.bot_chat = SpecChat(self.server, self.project)
            self.created = self.bot_chat.answer("bot.new", chat="", name="Spark", theme="Runs the tiers", items=[{"text": "Run the heavy tier", "title": "Run the heavy tier", "steps": ["Run it", "Fix it"]}])
            self.saved = self.project / "saved-queue.json"
            self.bot_chat.answer("queue.save_to_file", chat="", path=str(self.saved))
            self.loading_chat = SpecChat(self.server, self.project)
            self.loading_chat.answer("queue.load_from_file", chat="", path=str(self.saved))
            self.loaded = self.loading_chat.answer("queue.show_whole", chat="")

        with it("should answer only that it worked, with the new item's id"):
            expect(sorted(self.created)).to(equal(["ids", "ok"]))

        with it("should build the other chat's queue with the bot's item, its steps and its theme"):
            card = self.loaded["prompts"][0]
            expect([card["text"], card["robot"], [step["text"] for step in card["steps"]], self.loaded["themes"]]).to(equal(["Run the heavy tier", "Spark", ["Run it", "Fix it"], {"Spark": "Runs the tiers"}]))



# The queue's real file on a disk: its lock, its byte-order mark and a damaged file. The unit spec keeps the queue's files
# in memory (tools/prompt_queue/in_memory_json_file.py), so the real file's behaviour is checked here.
with description("a chat's prompt queue kept in its real file") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="queue-real-file-"))
        self.file = self.folder / "prompt-queue.json"
        self.queue = Queue("chat-1", self.file)
        self.queue.new_item("Write the scenarios", title="Write the scenarios")
        self.queue.new_item("Run the unit tier", title="Run the unit tier")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("is written whole, leaving no staged text beside it"):
        expect(sorted(entry.name for entry in self.folder.iterdir() if entry.suffix == ".json")).to(equal(["prompt-queue.json"]))

    with context("whose file another caller holds for a change"):
        with it("refuses a change it waited for in vain, saying the file is held"):
            another_caller = JsonFile(self.file).held()
            with another_caller:
                with patch("harness.installation.json_file._HOLD_SECONDS", 0):
                    expect(lambda: self.queue.new_item("Run the heavy tier", title="Run the heavy tier")).to(raise_error(JsonFileBusy, contain("prompt-queue.json is held for a change")))

    with context("whose file a person saved with a byte-order mark"):
        with before.each:
            self.file.write_text(self.file.read_text(encoding="utf-8"), encoding="utf-8-sig")

        with it("holds the prompts the file holds"):
            expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier"]))

        with it("queues a new prompt after the prompts the file holds"):
            self.queue.new_item("Run the heavy tier", title="Run the heavy tier")
            expect([prompt.text for prompt in self.queue.prompts]).to(equal(["Write the scenarios", "Run the unit tier", "Run the heavy tier"]))

    with context("whose file is cut off half way"):
        with before.each:
            self.damaged = self.file.read_text(encoding="utf-8")[:40]
            self.file.write_text(self.damaged, encoding="utf-8")

        with it("refuses to read it, naming the file"):
            expect(lambda: self.queue.prompts).to(raise_error(QueueFileUnreadable, contain(str(self.file))))

        with it("writes nothing over it, so what it holds stays for a person to repair"):
            try:
                self.queue.new_item("Run the heavy tier", title="Run the heavy tier")
            except QueueFileUnreadable:
                pass
            expect(self.file.read_text(encoding="utf-8")).to(equal(self.damaged))

    with context("whose file holds something other than an object"):
        with it("refuses a file holding a list"):
            self.file.write_text("[1, 2]", encoding="utf-8")
            expect(lambda: self.queue.prompts).to(raise_error(QueueFileUnreadable))

        with it("refuses an empty file"):
            self.file.write_text("", encoding="utf-8")
            expect(lambda: self.queue.prompts).to(raise_error(QueueFileUnreadable))
