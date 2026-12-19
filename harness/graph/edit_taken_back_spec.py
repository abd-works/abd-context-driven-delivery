"""An edit of several files whose cdd server is killed before it answered: the next server finishes it as it reads the
graph, from the change log, writing it in each file it never reached and leaving untouched each file that holds it already
(GitHub #303); one whose every file holds it already is kept as the files hold it, and one a hand changed a file of since,
a discard, and one that kept no change are taken back (card 9e638dacde0f). Each kill is
made here by copying the project as it is on disk at that moment, its edit then that of a process no longer there, and
opening the copy; edit_taken_back_heavy_spec.py kills a real process."""

import json
import os
import re
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from harness.graph.edit_in_log import EditProcess
from harness.graph.files_of_edit import edit_whole
from harness.process.file_swap import STAGED_SUFFIX, FileSwap
from space.session.session_graph import SessionGraph

_CARD = "work/.context/work-model.md"
_FILES = {
    "work/job.py": "class Job:\n    def run(self) -> None:\n        pass\n",
    "use/first.py": "from work.job import Job\n\n\ndef first(job: Job) -> None:\n    job.run()\n",
    "use/second.py": "from work.job import Job\n\n\ndef second(job: Job) -> None:\n    job.run()\n",
    _CARD: "# work\n\n## Job\n\n------\n----\n+ run(): None\n",
}
_CHAT = "7d9f1c52-0b1e-4a55-9d57-2f3c8f1a6b10"
# A process no longer there, whose id the system gave to this one since.
_GONE = EditProcess(EditProcess.current().pid, "2001-01-01T00:00:00+00:00")
# When the process no longer there staged the text of a file, before the one that has its id now started.
_LONG_AGO = datetime(2001, 1, 1, 0, 1, tzinfo=timezone.utc).timestamp()


class _Killed:
    """An edit of project, and the project as it was on disk at each moment its server could be killed: before each file
    it changes, that write kept in the log already, and once every file is changed, before the edit is answered; at_swaps
    at the moment between, when a file's text is staged beside it and not yet swapped in."""

    def __init__(self, project: EditedProject, edit: Callable[[], object]) -> None:
        self.copies: list[EditedProject] = []
        self.at_swaps: list[EditedProject] = []
        texts, log = project.graph.file_texts, project.graph.changes
        about_to_write, answered, swap_in = texts._about_to_write, log._answered, FileSwap.swap_in

        def copied_before(*write: object) -> None:
            about_to_write(*write)
            self.copies.append(project.copied())

        def copied_at_the_end(edit_made: object) -> None:
            self.copies.append(project.copied())
            answered(edit_made)

        def copied_at_a_swap(swap: FileSwap, staged: Path) -> None:
            if ".sessions" not in staged.parts:
                self.at_swaps.append(project.copied())
            swap_in(swap, staged)

        with patch.object(texts, "_about_to_write", copied_before), patch.object(log, "_answered", copied_at_the_end), patch.object(FileSwap, "swap_in", copied_at_a_swap):
            edit()


class _NextServer:
    """The server started on copy, whose edit is process's, as its session's chat is told what it took back."""

    def __init__(self, copy: EditedProject, process: EditProcess = _GONE) -> None:
        self.project, self.told = copy, []
        log = _log_of(copy)
        log.write_text(re.sub(r'"process": \[[^]]*\]', f'"process": {json.dumps([process.pid, process.started])}', log.read_text(encoding="utf-8")), encoding="utf-8")
        for staged in copy.root.rglob(f"*{STAGED_SUFFIX}"):
            os.utime(staged, (_LONG_AGO, _LONG_AGO))
        with patch.object(SessionGraph, "_told", lambda _, said, context, chat="": self.told.append((chat, said))):
            self.logged = copy.operations_logged
        self.tree = _tree(copy.root)

    def read(self, file: str = "work/job.py", read_path: str = "work/task") -> _NextServer:
        """Have the graph read, as a chat's first call after a start does, which finishes the edit from the log; each file
        as it is then, with the time each was last written."""
        with patch.object(SessionGraph, "_told", lambda _, said, context, chat="": self.told.append((chat, said))):
            self.shown = self.project.call("ooad-class.show", file=file, read_path=read_path)
            self.logged = self.project.operations_logged
        self.tree = _tree(self.project.root)
        return self


def _written_at(project: EditedProject, file: str) -> int:
    return (project.root / file).stat().st_mtime_ns


def _log_of(project: EditedProject) -> Path:
    return next((project.root / ".sessions").rglob("change-log.jsonl"))


def _tree(root: Path) -> dict[str, bytes]:
    """Each file under root but its session's own, with its bytes."""
    return {file.relative_to(root).as_posix(): file.read_bytes() for file in sorted(root.rglob("*")) if file.is_file() and ".sessions" not in file.parts}


def _renamed() -> tuple[EditedProject, _Killed]:
    """A project whose class a chat renames, with its code, its callers and its card."""
    project = EditedProject(_FILES)
    project.chat = _CHAT
    return project, _Killed(project, lambda: project.call("ooad-class.rename", file="work/job.py", read_path="work/job", name="Task"))


_RENAMED = {file: text.replace("Job", "Task") for file, text in _FILES.items()}
# A module of two files, and its parent, whose folder a rename moves.
_MODULE = {
    "shop/.context/module-context.md": "# shop\n\n- **Purpose:** Sell things.\n",
    "shop/__init__.py": "",
    "shop/ledger/__init__.py": "",
    "shop/ledger/.context/module-context.md": "# shop/ledger\n\n- **Purpose:** Keep the books.\n",
    "shop/ledger/book.py": "class Book:\n    pass\n",
    "shop/ledger/page.py": "class Page:\n    pass\n",
}


with description("an edit of several files whose server is killed before it answered"):
    with after.all:
        projects_closed()

    with context("at any moment before its last file is written"):
        with before.all:
            _, self.killed = _renamed()
            copies = self.killed.copies[:-1]
            self.before = [_tree(copy.root) for copy in copies]
            self.kept = [_log_of(copy).read_text(encoding="utf-8") for copy in copies]
            self.next = [_NextServer(copy).read() for copy in copies]

        with it("should have the file's text before and after on disk in the change log before the file is written"):
            first = [json.loads(line) for line in self.kept[0].splitlines() if '"before"' in line]
            expect((len(first), self.before[0])).to(equal((1, {file: text.encode() for file, text in _FILES.items()})))

        with it("should finish the edit in every file once the next server read the graph"):
            expect([each.project.texts for each in self.next]).to(equal([_RENAMED] * 4))

        with it("should keep its change in the change log"):
            expect([each.logged for each in self.next]).to(equal([["rename"]] * len(self.next)))

        with it("should tell the chat that asked for it, in one line, that it is finished from the change log"):
            expect([(chat, said.count("\n")) for each in self.next for chat, said in each.told]).to(equal([(_CHAT, 0)] * len(self.next)))
            expect(self.next[-1].told[0][1]).to(contain("finished from the change log", _CARD))

    with context("that adds a member, killed after its first file and before its last"):
        with before.all:
            project = EditedProject(_FILES)
            project.chat = _CHAT
            killed = _Killed(project, lambda: project.call("ooad-class.new_member", file="work/job.py", read_path="work/job", declaration="stop(): None"))
            self.copy = killed.copies[-2]
            self.reached = next(file for file, text in _tree(self.copy.root).items() if text != _FILES[file].encode())
            self.written_at = _written_at(self.copy, self.reached)
            self.next = _NextServer(self.copy).read(read_path="work/job")

        with it("should hold the member once in its code and once in its card"):
            expect([self.next.project.texts[file].count("stop") for file in ("work/job.py", _CARD)]).to(equal([1, 1]))

        with it("should leave the file it reached untouched"):
            expect(_written_at(self.copy, self.reached)).to(equal(self.written_at))

    # GitHub #303: a server ended after every file of an edit was written, before it answered; the next server put the
    # files back, taking out a line a person had committed already, and said they were as before.
    with context("once every file is written, before it answered"):
        with before.all:
            _, killed = _renamed()
            self.written = _tree(killed.copies[-1].root)
            self.next = _NextServer(killed.copies[-1])

        with it("should keep every file as the edit wrote it"):
            expect(self.next.tree).to(equal(self.written))

        with it("should hold no change of it in the change log"):
            expect(self.next.logged).to(equal([]))

        with it("should read the edit into the graph from the files"):
            expect(self.next.project.call("ooad-class.show", file="work/job.py", read_path="work/task")).not_to(be_empty)

        with it("should tell the chat that asked for it, in one line, that each file holds what it wrote"):
            expect([(chat, said.count("\n")) for chat, said in self.next.told]).to(equal([(_CHAT, 0)]))
            expect(self.next.told[0][1]).to(contain("after writing it", "use/first.py", _CARD, "hold what it wrote", "graph.synch"))

    # Card 92a30153e17a: what such a kill left beside a file kept the folder a module move had made for it, so the module
    # moved again was refused: the folder was there already.
    with context("between staging a file's text beside it and swapping it in"):
        with before.all:
            _, killed = _renamed()
            self.staged = [sum(file.endswith(STAGED_SUFFIX) for file in _tree(copy.root)) for copy in killed.at_swaps]
            self.trees = [_NextServer(copy).read().tree for copy in killed.at_swaps]

        with it("should finish the edit in every file once the next server read the graph, and leave no staged text"):
            expect(self.staged).to(equal([1] * 4))
            expect(self.trees).to(equal([{file: text.encode() for file, text in _RENAMED.items()}] * 4))

    with context("that discards a change waiting for a file"):
        with before.all:
            project = EditedProject(_FILES)
            project.chat = _CHAT
            with project.held_open("use/second.py"):
                project.call("ooad-class.rename", file="work/job.py", read_path="work/job", name="Task")
                killed = _Killed(project, lambda: project.call("graph.discard", position=1))
            self.next = [_NextServer(copy) for copy in killed.copies]
            self.after = project.texts

        with it("should leave the change made, in the file that waited too"):
            expect((self.after, len(self.next))).to(equal((_FILES, 5)))
            expect([(each.project.texts, each.logged) for each in self.next]).to(equal([({file: text.replace("Job", "Task") for file, text in _FILES.items()}, ["rename"])] * len(self.next)))

        with it("should tell the chat that asked for it, in one line, that it was not discarded"):
            expect([(chat, "so it was not discarded" in said, said.count("\n")) for each in self.next for chat, said in each.told]).to(equal([(_CHAT, True, 0)] * len(self.next)))

    with context("with a file a person changed before the next server started"):
        with before.all:
            _, killed = _renamed()
            copy = killed.copies[-1]
            (copy.root / "use/first.py").write_text("# mine\n", encoding="utf-8", newline="\n")
            self.next = _NextServer(copy)

        with it("should keep the person's words and every other file as the edit wrote it"):
            expect(self.next.project.texts).to(equal({**_RENAMED, "use/first.py": "# mine\n"}))

        with it("should hold no change of it in the change log"):
            expect(self.next.logged).to(equal([]))

        with it("should tell the chat one line for each file, naming the one a hand changed"):
            said = self.next.told[0][1]
            expect((said.count("\n"), said)).to(equal((len(_FILES), said)))
            expect(said).to(contain("use/first.py: another hand changed it", f"{_CARD}: holds the edit"))

    with context("with a file whose line endings git changed before the next server started"):
        with before.all:
            _, killed = _renamed()
            copy = killed.copies[-2]
            self.changed = next(name for name, text in _tree(copy.root).items() if text != _FILES[name].encode())
            file = copy.root / self.changed
            file.write_bytes(file.read_bytes().replace(b"\n", b"\r\n"))
            self.kept = _NextServer(copy).read().tree[self.changed]

        with it("should keep the edit's text in it with the line endings the file has"):
            expect(self.kept).to(equal(_RENAMED[self.changed].replace("\n", "\r\n").encode()))

    with context("that another server, still running, makes"):
        with before.all:
            _, killed = _renamed()
            copy = killed.copies[2]
            self.left = _tree(copy.root)
            self.next = _NextServer(copy, EditProcess.of(os.getppid()))

        with it("should leave each file and the log to that server, telling nobody"):
            expect((self.next.tree, self.next.logged, self.next.told)).to(equal((self.left, ["rename"], [])))

    with context("that makes a file, takes one away and moves a folder"):
        with before.all:
            project = EditedProject(_FILES)
            (project.root / "use/picture.png").write_bytes(b"\x89PNG\r\n\x1a\n\xff\x00")
            self.before = _tree(project.root)
            texts, root = project.graph.file_texts, project.root

            def moved() -> None:
                with edit_whole(project.graph):
                    texts.write(root / "made/deep/new.py", ["class New:\n", "    pass\n"])
                    texts.take_away(root / "work/job.py")
                    for name in ("first.py", "second.py", "picture.png"):
                        texts.move(root / "use" / name, root / "desk/use" / name)
                    (root / "use").rmdir()

            self.killed = _Killed(project, moved)
            self.after = _tree(project.root)
            self.next = [_NextServer(copy) for copy in self.killed.copies[:-1]]
            self.whole = _NextServer(self.killed.copies[-1])

        with it("should have moved every file, whatever it holds"):
            expect((self.after["desk/use/picture.png"], "use/picture.png" in self.after)).to(equal((self.before["use/picture.png"], False)))

        with it("should have every file where it was and as it was, killed before its last file"):
            expect([each.tree for each in self.next]).to(equal([self.before] * len(self.next)))

        with it("should keep every file where the edit put it, killed once each was written"):
            expect(self.whole.tree).to(equal(self.after))

        with it("should leave no folder it made"):
            expect([folder for each in self.next for folder in ("made", "desk") if (each.project.root / folder).exists()]).to(be_empty)

    # Model case 11: a module renamed with its folder, cut after some of its files moved, was left split between the two
    # folders, and its chat told it was finished: the replay refused to move the module into the folder it had begun.
    with context("that renames a module with its folder, killed after some of its files moved"):
        with before.all:
            project = EditedProject(_MODULE)
            project.chat = _CHAT
            killed = _Killed(project, lambda: project.call("module.rename", file="shop/ledger", read_path="shop/ledger", name="accounts"))
            self.cut = [copy for copy in killed.copies[:-1] if any(file.startswith("shop/accounts/") for file in _tree(copy.root))]
            self.next = [_NextServer(copy).read(file="shop/ledger/book.py", read_path="shop/ledger/book") for copy in self.cut]

        with it("should have every file where it was and as it was once the next server read the graph"):
            expect((len(self.cut), [each.tree for each in self.next])).to(equal((7, [{file: text.encode() for file, text in _MODULE.items()}] * 7)))

        with it("should hold no change of it in the change log"):
            expect([each.logged for each in self.next]).to(equal([[]] * 7))

        with it("should tell the chat that asked for it, in one line, that the edit was not made"):
            expect([(chat, "so the edit was not made" in said, said.count("\n")) for each in self.next for chat, said in each.told]).to(equal([(_CHAT, True, 0)] * 7))
