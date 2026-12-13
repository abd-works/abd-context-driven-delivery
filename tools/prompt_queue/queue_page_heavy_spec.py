import re
import shutil
import subprocess
from pathlib import Path

from mamba import before, context, describe, it
from expects import contain, equal, expect

from tools.prompt_queue.prompt_queue import Queue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STAND_IN_DOCUMENT = (
    "globalThis.band={innerHTML:''};"
    "globalThis.document={getElementById:()=>({classList:{toggle(){}}}),createElement:()=>({}),body:{appendChild(){}}};"
    "globalThis.navigator={};globalThis.window={};"
)


def drawn_by_node(page: str) -> subprocess.CompletedProcess:
    """The page's one script run in node with a stand-in document, printing what it draws."""
    script = re.search(r"<script>(.*)</script>", page, re.S).group(1)
    return subprocess.run(
        [shutil.which("node"), "-e", STAND_IN_DOCUMENT + script + ";console.log(band.innerHTML)"],
        capture_output=True, text=True, encoding="utf-8", timeout=30)


with describe("Queue.display drawn in a browser's script"):
    with context("with a review summary waiting on a done card the page's data would leave out"):
        with before.each:
            self.queue = Queue("chat-1", Path(SPEC_FOLDERS.made()) / "prompt-queue.json")
            self.queue.new_bot("Old", "old", [{"text": "Old work", "steps": ["[review summary] Old notes kept?"], "title": "Old work"}], "strategic")
            for number in range(12):
                self.queue.new_item(f"Later {number}", title=f"Later {number}")
            for prompt in self.queue.prompts:
                prompt.done()
            self.run = drawn_by_node(Path(self.queue.display()["path"]).read_text(encoding="utf-8"))

        with it("runs without a script error"):
            expect(self.run.stderr).to(equal(""))

        with it("draws the decision with its question"):
            expect(self.run.stdout).to(contain("Old notes kept?"))
