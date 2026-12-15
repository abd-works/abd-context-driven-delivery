import json
from pathlib import Path

from mamba import after, before, context, describe, it
from expects import contain, equal, expect

from tools.prompt_queue.prompt_queue import Queue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def data_in(page: str) -> dict:
    """The queue the page draws: the JSON its script holds, as the browser reads it."""
    held = page.split("const DATA=", 1)[1].split(";\n", 1)[0]
    return json.loads(held.replace("<\\/", "</"))


with describe("Queue.display"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made())
        self.queue = Queue("chat-1", self.folder / "prompt-queue.json")
        self.queue.new_bot("Gizmo", "saving", [{"text": "Save every format", "steps": ["Write it", "[review summary] Notes kept?"], "title": "Save every format"}], "strategic")
        self.queue.new_item("Warn on unsaved changes", title="Warn on unsaved changes")
        self.answer = self.queue.display()
        self.page = Path(self.answer["path"]).read_text(encoding="utf-8")

    with after.each:
        self.made.remove()

    with it("writes the queue as a page beside the queue's own file"):
        expect(Path(self.answer["path"]).parent).to(equal(self.folder))

    with it("answers that it worked with the page's path"):
        expect(self.answer["ok"]).to(equal(True))

    with it("draws every card of the queue, a bot's and a loose one"):
        expect([prompt["text"] for prompt in data_in(self.page)["prompts"]]).to(equal(["Save every format", "Warn on unsaved changes"]))

    with it("draws each bot with its kind and theme"):
        expect((data_in(self.page)["kinds"], data_in(self.page)["themes"])).to(equal(({"Gizmo": "strategic"}, {"Gizmo": "saving"})))

    with it("draws each decision waiting on the person with its question"):
        expect(data_in(self.page)["waiting_decisions"][0]["question"]).to(equal("Notes kept?"))

    with context("with a review summary waiting on a done card older than the latest done cards"):
        with before.each:
            self.queue.new_bot("Old", "old", [{"text": "Old work", "steps": ["[review summary] Old notes kept?"], "title": "Old work"}], "strategic")
            self.old = self.queue.prompts[-1].id
            for number in range(12):
                self.queue.new_item(f"Later {number}", title=f"Later {number}")
            for prompt in self.queue.prompts[2:]:
                prompt.done()
            self.page = Path(self.queue.display()["path"]).read_text(encoding="utf-8")

        with it("holds the done card the decision waits on, so the page finds it"):
            data = data_in(self.page)
            waiting = [decision["item"] for decision in data["waiting_decisions"]]
            expect([prompt["id"] for prompt in data["prompts"]]).to(contain(self.old))
            expect(waiting).to(contain(self.old))

        with it("draws a decision whose card it lacks instead of throwing"):
            expect(self.page).to(contain("||{}"))

    with context("with a card whose text closes a script"):
        with before.each:
            self.queue.new_item("Check </script><b>bold</b> stays text", title="Check </script><b>bold</b> stays text")
            self.page = Path(self.queue.display()["path"]).read_text(encoding="utf-8")

        with it("keeps the card's text inside the page's script"):
            expect(self.page).not_to(contain("Check </script>"))

        with it("still draws the card's text as it was written"):
            expect(data_in(self.page)["prompts"][-1]["text"]).to(equal("Check </script><b>bold</b> stays text"))
