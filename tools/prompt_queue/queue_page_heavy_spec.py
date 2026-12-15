import json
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

# Press the page's answer button with words typed beside it, then print what it copied and what it told the person.
PRESS_ANSWER = """
const copied=[],said={style:{}};
globalThis.toast=said;globalThis.setTimeout=()=>0;globalThis.clearTimeout=()=>{};
window.isSecureContext=true;
Object.defineProperty(globalThis,'navigator',{value:{clipboard:{writeText:t=>(copied.push(t),Promise.resolve())}}});
const pressed=/<b title="Answer" onclick="([^"]*)"/.exec(band.innerHTML)[1].replace(/&quot;/g,'"').replace(/&lt;/g,'<').replace(/&gt;/g,'>').replace(/&amp;/g,'&');
const field={value:WORDS,focus(){}};
new Function('event',pressed).call({closest:()=>({querySelector:()=>field})},{stopPropagation(){}});
Promise.resolve().then(()=>console.log(JSON.stringify({copied,said:said.textContent||said.innerHTML})));
"""


def answer_pressed(page: str, words: str) -> dict:
    """What pressing the page's answer button copies and says, with words typed beside it."""
    run = in_node(page, PRESS_ANSWER.replace("WORDS", json.dumps(words)))
    expect(run.stderr).to(equal(""))
    return json.loads(run.stdout)


def drawn_by_node(page: str) -> subprocess.CompletedProcess:
    """The page's one script run in node, printing what it draws."""
    return in_node(page, "console.log(band.innerHTML)")


def in_node(page: str, then: str) -> subprocess.CompletedProcess:
    """The page's one script run in node with a stand-in document, and then the script then."""
    script = re.search(r"<script>(.*)</script>", page, re.S).group(1)
    return subprocess.run(
        [shutil.which("node"), "-e", STAND_IN_DOCUMENT + script + ";" + then],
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

    with context("with a decision whose answer button the person presses"):
        with before.each:
            queue = Queue("chat-1", Path(SPEC_FOLDERS.made()) / "prompt-queue.json")
            queue.new_bot("Sparky", "reports", [{"text": "Write the report", "steps": ["[human review] Is the report clear?"], "title": "Write the report"}], "strategic")
            self.item = queue.prompts[0].id
            self.page = Path(queue.display()["path"]).read_text(encoding="utf-8")

        with it("should say to type the answer first, copying nothing, while no words are typed"):
            expect(answer_pressed(self.page, "  ")).to(equal({"copied": [], "said": "Type your answer first."}))

        with it("should copy the answer call holding the words typed"):
            copied = answer_pressed(self.page, "1 yes\n2 no, it's <too> long")["copied"]
            expect([text.split(" ", 1)[0] for text in copied]).to(equal(["answer"]))
            expect(json.loads(copied[0].split(" ", 1)[1])).to(equal({"item": self.item, "step": 1, "answer": "1 yes\n2 no, it's <too> long"}))
