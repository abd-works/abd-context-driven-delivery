"""A file somebody changed outside the session since the graph read it, then a node tool's edit of it: the two are joined line
by line where that can be, else the file waits with that hand's words in it; neither is ever lost (card 8821c7a75dd6)."""

import errno
from unittest.mock import patch

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from harness.graph.files_waiting import FilesWaiting
from harness.graph.persistent_node import PersistentNode
from harness.graph.waiting_shop_spec_support import CALLER, CARD, FILES, MINE, TASK, TASK_GO, Shop, held_open, refusing
from space.session.spec_support.throwaway_project import ThrowawayProject

_JOB = "work/job.py"
_ADDED = "\n\ndef third() -> int:\n    return 3\n"


def _changed_outside(text: str, file: str = CALLER, shop: Shop | None = None) -> Shop:
    """A shop whose graph read every file before somebody wrote text in file."""
    shop = shop or Shop()
    shop.callers
    (shop.project.root / file).write_bytes(text.encode("utf-8"))
    return shop


def _python_failing(write_in: object) -> object:
    """write_in, failing for each write of a change in Python."""
    def failing(node: PersistentNode, format: str, change: object) -> None:
        if format == "python":
            raise OSError(errno.ENOSPC, "No space left on device")
        write_in(node, format, change)

    return failing


def _new_member(shop: Shop, declaration: str) -> dict:
    return shop.called("ooad-class.new_member", file=_JOB, read_path="work/job", declaration=declaration)


with description("an edit of a file changed outside the session") as self:
    with after.all:
        projects_closed()

    with context("in other lines than the edit's"):
        with before.all:
            shop = _changed_outside(FILES[CALLER] + _ADDED)
            shop.renamed()
            self.texts, self.told, self.callers = shop.project.texts, list(shop.told), shop.callers
            self.differences, self.waiting = shop.project.differences, shop.project.graph.files_waiting.failures
            shop.member_renamed()
            self.after_another = shop.project.texts[CALLER]

        with it("should leave both in the file and on the graph, with nothing told"):
            expect(self.texts).to(equal({**TASK, CALLER: TASK[CALLER] + _ADDED}))
            expect((self.callers, self.differences, self.told, self.waiting)).to(equal((["use/module/second work/task/run"], set(), [], [])))

        with it("should let the next edit be made on both"):
            expect(self.after_another).to(equal(TASK_GO[CALLER] + _ADDED))

    with context("with other line endings and a byte-order mark"):
        with before.all:
            shop = _changed_outside("﻿" + (FILES[CALLER] + _ADDED).replace("\n", "\r\n"))
            shop.renamed()
            self.written = (shop.project.root / CALLER).read_bytes()

        with it("should write the joined text with those"):
            expect(self.written).to(equal(("﻿" + (TASK[CALLER] + _ADDED).replace("\n", "\r\n")).encode()))

    with context("in lines that say the name the edit takes away"):
        with before.all:
            shop = _changed_outside(FILES[CALLER] + _ADDED.replace("3\n", "Job()\n"))
            shop.renamed()
            self.written, self.told = shop.project.texts[CALLER], shop.told

        with it("should leave those words as they are, and tell the chat the line"):
            expect(self.written).to(equal(TASK[CALLER] + _ADDED.replace("3\n", "Job()\n")))
            expect(len(self.told)).to(equal(1))
            expect(self.told[0]).to(contain("second.py holds change 1 (rename on work/job) beside what was written there outside this session: line 9 still says Job"))

    with context("in a line the edit writes"):
        with before.all:
            shop = _changed_outside(MINE)
            shop.renamed()
            self.texts, self.told, self.shown = shop.project.texts, list(shop.told), shop.lines_shown
            self.contexts = list(shop.contexts)
            self.next = shop.next_server()
            self.next_shown = self.next.lines_shown if self.next.callers else ""
            shop.member_renamed()
            self.told_after = shop.told[1:]
            shop.write(TASK_GO[CALLER].replace("second", "mine"))
            shop.called("graph.synch")
            self.settled, self.settled_shown = shop.project.texts[CALLER], shop.lines_shown

        with it("should leave that hand's words in the file, and make the edit on the card but in no code beside it"):
            expect(self.texts).to(equal({**FILES, CARD: TASK[CARD], CALLER: MINE}))

        with it("should tell the chat once, and show the edit, as the next server does"):
            expect(len(self.told)).to(equal(1))
            expect(self.told[0]).to(contain("it was changed outside this session, where the edit wrote too"))
            expect((self.shown, self.next_shown)).to(equal(("def second(job: Task) -> None:",) * 2))
            expect((self.next.told, self.told_after)).to(equal(([], [])))

        with it("should tell the chat the file was changed by hand, with what was changed there since the graph read it"):
            expect(("second.py was changed by hand since the graph read it" in self.told[0], "-def second(job: Job) -> None:\n+def mine(job: Job) -> None:\n" in self.contexts[0])).to(equal((True, True)))

        with it("should wait no more once both are written there by hand"):
            expect((self.settled, self.settled_shown)).to(equal((TASK_GO[CALLER].replace("second", "mine"), "def mine(job: Task) -> None:")))

    # Card 7f62f1f11f3e, GitHub #275: a story test whose steps a robot wrote by hand, with their bodies, where the edit
    # wrote its stubs, was told as having lost its edits while it held them, and waited for ever.
    with context("in a line the edit writes, with the edit's words written there by hand"):
        with before.all:
            self.by_hand = TASK[CALLER].replace("-> None:", "-> None:  # by hand")
            shop = _changed_outside(self.by_hand)
            shop.renamed()
            self.texts, self.told, self.shown = shop.project.texts, list(shop.told), shop.lines_shown
            self.waiting = shop.project.graph.files_waiting.failures

        with it("should wait for nothing, the file as that hand left it, and the edit in every other file"):
            expect((self.texts, self.waiting)).to(equal(({**TASK, CALLER: self.by_hand}, [])))

        with it("should tell the chat nothing"):
            expect(self.told).to(equal([]))

        with it("should show the file as it is"):
            expect(self.shown).to(equal("def second(job: Task) -> None:  # by hand"))

    with context("that added an operation after the class's last, as the edit does"):
        with before.all:
            shop = _changed_outside(FILES[_JOB] + "\n    def early(self) -> None:\n        pass\n", _JOB)
            _new_member(shop, "late(): None")
            self.written, self.told = shop.project.texts[_JOB], shop.told

        with it("should leave both operations, the other hand's first"):
            expect([line.strip() for line in self.written.splitlines() if "def " in line]).to(equal(["def run(self) -> None:", "def early(self) -> None:", "def late(self) -> None:"]))
            expect(self.told).to(be_empty)

    with context("that gave the class an operation of the edit's name"):
        with before.all:
            self.by_hand = FILES[_JOB].replace("    def run", "    def late(self) -> int:\n        return 1\n\n    def run")
            shop = _changed_outside(self.by_hand, _JOB)
            _new_member(shop, "late(): None")
            self.written, self.told = shop.project.texts[_JOB], shop.told

        with it("should wait, and say what both added"):
            expect(self.written).to(equal(self.by_hand))
            expect(self.told[0]).to(contain("it was changed outside this session, and both added late"))

    with context("in a batch of edits"):
        with before.all:
            shop = _changed_outside(FILES[CALLER] + _ADDED)
            self.answered = shop.called("graph.batch", edits=[
                {"tool": "ooad-class.rename", "arguments": {"file": _JOB, "read_path": "work/job", "name": "Task"}},
                {"tool": "ooad-class.rename_member", "arguments": {"file": _JOB, "read_path": "work/task", "member": "work/task/run", "name": "go"}}])
            self.texts, self.told = shop.project.texts, shop.told

        with it("should hold the whole batch beside it"):
            expect((self.texts, self.told)).to(equal(({**TASK_GO, CALLER: TASK_GO[CALLER] + _ADDED}, [])))

    with context("that then fails in another file"):
        with before.all:
            shop = _changed_outside(FILES[CALLER] + _ADDED)
            with refusing(shop, CARD):
                try:
                    shop.renamed(file=CARD)
                except Exception as failed:  # noqa: BLE001 - the spec asks what it left
                    self.failed = str(failed)
            self.texts, self.waiting, self.callers = shop.project.texts, shop.project.graph.files_waiting.failures, shop.callers
            self.differences = shop.project.differences

        with it("should leave that file as the other hand wrote it, and no edit waiting"):
            expect((self.texts, self.waiting)).to(equal(({**FILES, CALLER: FILES[CALLER] + _ADDED}, [])))
            expect((self.callers, self.differences)).to(equal((["use/module/second work/job/run"], set())))

    with context("that then fails before it writes that file"):
        with before.all:
            shop = _changed_outside(FILES["use/first.py"] + _ADDED, "use/first.py")
            with patch.object(FilesWaiting, "written_together", side_effect=[OSError(errno.ENOSPC, "No space left on device"), None]):
                try:
                    shop.renamed()
                except Exception as failed:  # noqa: BLE001 - the spec asks what it left
                    self.failed = str(failed)
            self.texts, self.differences = shop.project.texts, shop.project.differences

        with it("should leave every file as it was, and the graph as the files are"):
            expect((self.failed != "", self.texts, self.differences)).to(equal((True, {**FILES, "use/first.py": FILES["use/first.py"] + _ADDED}, set())))


with description("a format whose write of a file failed, the file then changed outside the session"):
    with after.all:
        projects_closed()

    with before.all:
        shop = Shop()
        shop.callers
        with patch.object(PersistentNode, "write_in", _python_failing(PersistentNode.write_in)):
            shop.renamed(file=CARD)
        self.failed_at, self.root = shop.project.graph.changes.failures_at("python"), shop.project.root
        _changed_outside(FILES[_JOB] + "\n    def early(self) -> None:\n        pass\n", _JOB, shop)
        shop.called("graph.synch")
        self.texts, self.differences = shop.project.texts, shop.project.differences

    with it("should keep the failure with the file's whole path, by which a synch finds that it changed"):
        expect(self.failed_at).to(equal({1: self.root / _JOB}))

    with it("should hold both once graph.synch writes the change"):
        expect((self.texts[_JOB], self.differences)).to(equal((TASK[_JOB] + "\n    def early(self) -> None:\n        pass\n", set())))


with description("an edit of a file changed outside the session in other lines, which another program holds open too"):
    with before.all:
        shop = Shop()
        shop.callers
        shop.write(f"{FILES[CALLER]}\n\ndef mine() -> None: ...\n")
        with held_open(shop, CALLER):
            shop.renamed()
        self.told = shop.told

    with after.all:
        projects_closed()

    with it("should tell the chat once that the file waits, and why"):
        expect(len(self.told)).to(equal(1))
        expect(self.told[0]).to(contain("second.py waits to be written with change 1 (rename on work/job): "))
        expect(self.told[0]).not_to(contain(".."))


with description("a file that waits, changed outside the session in other lines than the edit's"):
    with after.all:
        projects_closed()

    with before.all:
        shop, root = Shop(), ThrowawayProject().root
        shop.callers
        with held_open(shop, CALLER):
            shop.renamed()
            _changed_outside(FILES[CALLER] + _ADDED, shop=shop)
            self.next = shop.next_server(root)
        shop.called("graph.synch")
        self.texts, self.callers = shop.project.texts, shop.callers
        self.next_text, self.next_callers = self.next.project.texts[CALLER], self.next.callers

    with it("should hold both once it can be written, at a synch and as a server starts"):
        expect((self.texts[CALLER], self.callers)).to(equal((TASK[CALLER] + _ADDED, ["use/module/second work/task/run"])))
        expect((self.next_text, self.next_callers)).to(equal((TASK[CALLER] + _ADDED, ["use/module/second work/task/run"])))
