"""A file an edit could not write because another program holds it open: the edit is made, every read shows it, later edits
go on from it, and the file is written once it can be (card 9e638dacde0f)."""

import json
import sys
import traceback
from pathlib import Path
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from harness.graph.change_log import FidelityFormat
from harness.graph.refused_writes_spec_support import files_held_open
from space.session.session_graph import SessionGraph
from space.session.spec_support.throwaway_project import ThrowawayProject

_CARD, _CALLER = "work/.context/work-model.md", "use/second.py"
_FILES = {
    "work/job.py": "class Job:\n    def run(self) -> None:\n        pass\n",
    "use/first.py": "from work.job import Job\n\n\ndef first(job: Job) -> None:\n    job.run()\n",
    _CALLER: "from work.job import Job\n\n\ndef second(job: Job) -> None:\n    job.run()\n",
    _CARD: "# work\n\n## Job\n\n------\n----\n+ run(): None\n",
}
_MINE = _FILES[_CALLER].replace("second", "mine")


def _called(*names: tuple[str, str]) -> dict[str, str]:
    """The project's files with each of names, an old one and its new one, in place of the old."""
    files = dict(_FILES)
    for old, new in names:
        files = {file: text.replace(old, new) for file, text in files.items()}
    return files


_TASK = _called(("Job", "Task"))
_TASK_GO = _called(("Job", "Task"), ("run(", "go("))


class _Shop:
    """A project whose session's chat is told what its graph says."""

    def __init__(self, project: EditedProject | None = None) -> None:
        self.project = project or EditedProject(_FILES)
        self.told: list[str] = []

    def renamed(self, name: str = "Task", path: str = "work/job", file: str = "work/job.py") -> dict:
        return self.called("ooad-class.rename", file=file, read_path=path, name=name)

    def member_renamed(self) -> dict:
        return self.called("ooad-class.rename_member", file="work/job.py", read_path="work/task", member="work/task/run", name="go")

    def called(self, tool: str, **arguments: object) -> dict:
        with self._telling():
            return self.project.call(tool, **arguments)

    def _telling(self) -> object:
        return patch.object(SessionGraph, "_told", lambda _, said, context, chat="": self.told.append(said))

    def next_server(self, root: Path | None = None) -> "_Shop":
        """The project as the next server finds it, this one gone: its files and change log, in root."""
        shop = _Shop(self.project.copied(root))
        with shop._telling():
            shop.project.operations_logged
        return shop

    def checked_out(self, branch: str, files: dict[str, str]) -> None:
        """Check branch out as git does, with files as it has them, which the graph then reads."""
        _checked_out(self, branch)
        for file, text in files.items():
            (self.project.root / file).write_text(text, encoding="utf-8", newline="\n")
        self.project.graph.refresh([str(self.project.root / file) for file in files])

    def write(self, text: str) -> None:
        (self.project.root / _CALLER).write_text(text, encoding="utf-8", newline="\n")

    @property
    def callers(self) -> list[str]:
        """The path of each operation the graph says calls one of the class, read from its code."""
        graph = self.project.graph
        self.project._session_graph.current_of("clean_engineering", [self.project.root / file for file in _FILES])
        in_graph = next(each for each in graph.practices.opened.values() if each.key == "clean_engineering").reading.in_graph
        return sorted({f"{edge.parent.path} {edge.child.path}" for node in in_graph.nodes() if node.source is not None and node.source.file == _CALLER for edge in in_graph.edge_index.leaving(node) if edge.kind == "invokes"})

    @property
    def lines_shown(self) -> str:
        """The first line the graph shows of the caller."""
        in_graph = next(each for each in self.project.graph.practices.opened.values() if each.key == "clean_engineering").reading.in_graph
        node = next(node for node in in_graph.nodes() if node.source is not None and node.source.file == _CALLER and node.type.endswith("Operation"))
        node.source.forget_text()
        return node.source.text.splitlines()[0]


def _checked_out(shop: _Shop, branch: str) -> None:
    (shop.project.root / ".git" / "HEAD").write_text(f"ref: refs/heads/{branch}\n", encoding="utf-8")


def held_open(shop: _Shop, file: str) -> object:
    return shop.project.held_open(file)


def refusing(shop: _Shop, file: str) -> object:
    return shop.project.refusing(file)


_READ_FROM_DISK: list[str] = []
_WATCHED: set[str] = set()
# What may look at a file that waits as the disk has it: what tries to write it, and the spec.
_MAY_READ = ("files_waiting.py", "file_texts.py", "files_waiting_spec.py", "edited_project_spec_support.py")


def _open_noted(event: str, arguments: tuple) -> None:
    if _WATCHED and event == "open" and str(arguments[0]).replace("\\\\?\\", "") in _WATCHED:
        files = [Path(frame.filename).name for frame in traceback.extract_stack()]
        if not any(file in _MAY_READ for file in files[-12:-1]):
            _READ_FROM_DISK.append(" < ".join(reversed(files[-8:-1])))


sys.addaudithook(_open_noted)


with description("an edit of a file another program holds open"):
    with after.all:
        projects_closed()

    with context("while the file is held"):
        with before.all:
            shop = _Shop()
            shop.callers
            with held_open(shop, _CALLER):
                shop.renamed()
                _WATCHED.add(str((shop.project.root / _CALLER).resolve()))
                self.texts, self.told, self.shown, self.callers = shop.project.texts, list(shop.told), shop.lines_shown, shop.callers
                self.synched = shop.called("graph.synch")
                shop.member_renamed()
                self.after_another, self.callers_after = shop.project.texts, shop.callers
                self.told_after = list(shop.told)
                self.read, _ = list(_READ_FROM_DISK), _WATCHED.clear()
            shop.called("graph.synch")
            self.written, self.differences, self.told_last = shop.project.texts, shop.project.differences, list(shop.told)
            self.log = (shop.project.graph.changes.file).read_text(encoding="utf-8")
            self.still = shop.project.graph.files_waiting.failures

        with it("should be made in every other file, and leave that one as it is"):
            expect(self.texts).to(equal({**_TASK, _CALLER: _FILES[_CALLER]}))

        with it("should be shown by the graph in that file too"):
            expect((self.shown, self.callers)).to(equal(("def second(job: Task) -> None:", ["use/module/second work/task/run"])))

        with it("should tell the chat once which file waits, with which change, and why"):
            expect(len(self.told)).to(equal(1))
            expect(self.told[0]).to(contain("second.py waits to be written with change 1 (rename on work/job): the file is held open"))
            expect(self.told_last).to(equal(self.told))

        with it("should be named by graph.synch as waiting"):
            expect([(each["format"], each["position"]) for each in self.synched["waiting"]]).to(equal([("python", 1)]))

        with it("should let the next edit be made on the text that waits"):
            expect(self.after_another).to(equal({**_TASK_GO, _CALLER: _FILES[_CALLER]}))
            expect(self.callers_after).to(equal(["use/module/second work/task/go"]))

        with it("should have nothing read that file from the disk meanwhile"):
            expect(self.read).to(be_empty)

        with it("should write both edits once the file is let go, the graph as the files are"):
            expect((self.written, self.differences, self.still)).to(equal((_TASK_GO, set(), [])))

    with context("written by the next edit once it is let go"):
        with before.all:
            shop = _Shop()
            with held_open(shop, _CALLER):
                shop.renamed()
            shop.called("ooad-class.new_member", file="work/job.py", read_path="work/task", declaration="late(): None")
            self.written = shop.project.texts[_CALLER]

        with it("should hold the edit that waited"):
            expect(self.written).to(equal(_TASK[_CALLER]))

    with context("among the files of a batch"):
        with before.all:
            shop = _Shop()
            with held_open(shop, _CALLER):
                self.answered = shop.called("graph.batch", edits=[
                    {"tool": "ooad-class.rename", "arguments": {"file": "work/job.py", "read_path": "work/job", "name": "Task"}},
                    {"tool": "ooad-class.rename_member", "arguments": {"file": "work/job.py", "read_path": "work/task", "member": "work/task/run", "name": "go"}}])
                self.badge = shop.project.graph.format_state(FidelityFormat("clean_engineering", "model", "python"), True)
            self.told = list(shop.told)
            shop.called("graph.synch")
            self.written = shop.project.texts

        with it("should be named as waiting, not as written, and told once"):
            expect((self.answered["files_waiting"], _CALLER in self.answered["files_written"], len(self.told))).to(equal(([_CALLER], False, 1)))

        with it("should be said on its format's badge"):
            expect((self.badge.format, self.badge.failure)).to(equal(("python", self.told[0])))

        with it("should be written with every edit of the batch"):
            expect(self.written).to(equal(_TASK_GO))

    with context("whose own card is held"):
        with before.all:
            shop = _Shop()
            with held_open(shop, _CARD):
                shop.renamed(file=_CARD)
                self.texts = shop.project.texts
                shop.renamed("Chore", "work/task", _CARD)
            shop.called("graph.synch")
            self.written, self.differences = shop.project.texts, shop.project.differences

        with it("should be made in the code, and on the card once it is let go"):
            expect(self.texts).to(equal({**_TASK, _CARD: _FILES[_CARD]}))
            expect((self.written, self.differences)).to(equal((_called(("Job", "Chore")), set())))

    with context("when the server ends while it waits"):
        with before.all:
            shop, roots = _Shop(), [ThrowawayProject().root for _ in range(2)]
            with files_held_open(*(root / _CALLER for root in (shop.project.root, *roots))):
                shop.renamed()
                self.next = shop.next_server(roots[0])
                self.held = (self.next.project.texts[_CALLER], self.next.callers, list(self.next.told))
                self.next.member_renamed()
                self.last = self.next.next_server(roots[1])
                self.callers = self.last.callers
            self.last = self.last.next_server()
            self.written, self.callers_last = self.last.project.texts, self.last.callers

        with it("should be shown by the next server, which tells nobody again"):
            expect(self.held).to(equal((_FILES[_CALLER], ["use/module/second work/task/run"], [])))

        with it("should wait on with the edits that one makes"):
            expect(self.callers).to(equal(["use/module/second work/task/go"]))

        with it("should be written as a server starts once the file is let go"):
            expect((self.written, self.callers_last)).to(equal((_TASK_GO, ["use/module/second work/task/go"])))

    with context("that another hand changes while it waits"):
        with before.all:
            shop = _Shop()
            with held_open(shop, _CALLER):
                shop.renamed()
            shop.write(_MINE)
            for _ in range(2):
                shop.called("graph.synch")
            self.text, self.shown, self.told = shop.project.texts[_CALLER], shop.lines_shown, shop.told[1:]
            self.told_next = shop.next_server().told

        with it("should keep that hand's words in the file, and show the edit"):
            expect((self.text, self.shown)).to(equal((_MINE, "def second(job: Task) -> None:")))

        with it("should tell the chat once that it was changed outside the session, by whichever server"):
            expect(len(self.told)).to(equal(1))
            expect(self.told[0]).to(contain("it was changed outside this session"))
            expect(self.told_next).to(be_empty)

    with context("whose line endings git changes while it waits"):
        with before.all:
            shop = _Shop()
            with held_open(shop, _CALLER):
                shop.renamed()
            file = shop.project.root / _CALLER
            file.write_bytes(_FILES[_CALLER].replace("\n", "\r\n").encode())
            shop.called("graph.synch")
            self.written = file.read_bytes()

        with it("should be written with the line endings the file has"):
            expect(self.written).to(equal(_TASK[_CALLER].replace("\n", "\r\n").encode()))

    with context("that somebody takes away while it waits"):
        with before.all:
            shop = _Shop()
            with held_open(shop, _CALLER):
                shop.renamed()
            (shop.project.root / _CALLER).unlink()
            shop.called("graph.synch")
            self.there, self.told = (shop.project.root / _CALLER).exists(), shop.told[1:]
            shop.write(_FILES[_CALLER])
            shop.called("graph.synch")
            self.put_back = shop.project.texts[_CALLER]

        with it("should not be made again, and the chat told"):
            expect((self.there, len(self.told))).to(equal((False, 1)))
            expect(self.told[0]).to(contain("it was taken away outside this session"))

        with it("should be written once it is put back"):
            expect(self.put_back).to(equal(_TASK[_CALLER]))

    with context("when a later edit of it fails"):
        with before.all:
            shop = _Shop()
            with held_open(shop, _CALLER):
                shop.renamed()
            with refusing(shop, "use/first.py"), patch.object(shop.project.graph.file_texts._waiting, "may_write", return_value=False):
                try:
                    shop.member_renamed()
                except Exception as failed:  # noqa: BLE001 - the spec asks what it left
                    self.failed = str(failed)
            shop.called("graph.synch")
            self.written, self.differences, self.logged = shop.project.texts, shop.project.differences, shop.project.operations_logged

        with it("should be written with the edit before it alone"):
            expect(self.failed).to(contain("No space left on device"))
            expect((self.written, self.differences)).to(equal((_TASK, set())))


def _left_for_main() -> _Shop:
    """A project whose rename, made on the branch fix-cart, has one file waiting."""
    shop = _Shop()
    _checked_out(shop, "fix-cart")
    with held_open(shop, _CALLER):
        shop.renamed()
    return shop


with description("a file that waits for an edit made on another branch"):
    with after.all:
        projects_closed()

    with context("whose other files came along to the branch checked out"):
        with before.all:
            shop = _left_for_main()
            _checked_out(shop, "main")
            shop.called("graph.synch")
            self.texts = shop.project.texts

        with it("should be written there too"):
            expect(self.texts).to(equal(_TASK))

    with context("whose other files are as that branch has them"):
        with before.all:
            shop = _left_for_main()
            shop.checked_out("main", _FILES)
            shop.called("graph.synch")
            shop.called("graph.synch")
            self.texts, self.callers, self.told = shop.project.texts, shop.callers, shop.told[1:]
            shop.checked_out("fix-cart", {file: text for file, text in _TASK.items() if file != _CALLER})
            shop.called("graph.synch")
            self.texts_back, self.callers_back = shop.project.texts, shop.callers

        with it("should be left as it is, and read as it is"):
            expect((self.texts, self.callers)).to(equal((_FILES, ["use/module/second work/job/run"])))

        with it("should be told once as waiting for its branch"):
            expect(len(self.told)).to(equal(1))
            expect(self.told[0]).to(contain("it was edited on the branch fix-cart, and main is checked out"))

        with it("should be written once its branch is back with its files"):
            expect((self.texts_back, self.callers_back)).to(equal((_TASK, ["use/module/second work/task/run"])))
