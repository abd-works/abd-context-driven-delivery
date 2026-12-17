"""A file an edit could not write because another program holds it open: the edit is made, every read shows it, later edits
go on from it, and the file is written once it can be (card 9e638dacde0f)."""

import sys
import threading
import traceback
from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

from expects import be_empty, contain, equal, expect, have_key
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from harness.graph.change_log import FidelityFormat
from harness.graph.edit_in_log import EditInLog, EditProcess, FileWrite
from harness.graph.files_waiting import edits_held
from harness.graph.refused_writes_spec_support import files_held_open
from harness.graph.waiting_shop_spec_support import CALLER, CARD, FILES, MINE, TASK, TASK_GO, Shop, called, checked_out_in, held_open, refusing
from space.session.spec_support.throwaway_project import ThrowawayProject

# How long one thread is given to do what another one must keep it from.
_MEANWHILE_SECONDS = 0.02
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
            shop = Shop()
            shop.callers
            with held_open(shop, CALLER):
                shop.renamed()
                _WATCHED.add(str((shop.project.root / CALLER).resolve()))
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
            expect(self.texts).to(equal({**TASK, CALLER: FILES[CALLER]}))

        with it("should be shown by the graph in that file too"):
            expect((self.shown, self.callers)).to(equal(("def second(job: Task) -> None:", ["use/module/second work/task/run"])))

        with it("should tell the chat once which file waits, with which change, and why"):
            expect(len(self.told)).to(equal(1))
            expect(self.told[0]).to(contain("second.py waits to be written with change 1 (rename on work/job): the file is held open"))
            expect(self.told_last).to(equal(self.told))

        with it("should be named by graph.synch as waiting"):
            expect([(each["format"], each["position"]) for each in self.synched["waiting"]]).to(equal([("python", 1)]))

        with it("should let the next edit be made on the text that waits"):
            expect(self.after_another).to(equal({**TASK_GO, CALLER: FILES[CALLER]}))
            expect(self.callers_after).to(equal(["use/module/second work/task/go"]))

        with it("should have nothing read that file from the disk meanwhile"):
            expect(self.read).to(be_empty)

        with it("should write both edits once the file is let go, the graph as the files are"):
            expect((self.written, self.differences, self.still)).to(equal((TASK_GO, set(), [])))

    with context("edited again while it is held, by another chat too"):
        with before.all:
            shop = Shop()
            shop.callers
            with held_open(shop, CALLER, CARD):
                first = shop.renamed()
                shop.project.chat = "another-chat"
                second = shop.member_renamed()
            third = shop.called("ooad-class.rename_member", file="work/job.py", read_path="work/task", member="work/task/go", name="start")
            self.said, self.third, self.told = [each.get("files_waiting") for each in (first, second)], third, shop.told

        with it("should have each edit's answer say which files are not written yet, why, and what ends it"):
            for said in self.said:
                expect([line.partition(" is not written yet: ")[0] for line in said]).to(equal([CALLER, CARD]))
                expect(said[0]).to(contain("Close the program that has it open; nothing needs calling again."))

        with it("should tell the chat of each file once"):
            expect(len(self.told)).to(equal(2))

        with it("should say nothing of it once every file is written"):
            expect(self.third).not_to(have_key("files_waiting"))

    with context("written by the next edit once it is let go"):
        with before.all:
            shop = Shop()
            with held_open(shop, CALLER):
                shop.renamed()
            shop.called("ooad-class.new_member", file="work/job.py", read_path="work/task", declaration="late(): None")
            self.written = shop.project.texts[CALLER]

        with it("should hold the edit that waited"):
            expect(self.written).to(equal(TASK[CALLER]))

    with context("among the files of a batch"):
        with before.all:
            shop = Shop()
            with held_open(shop, CALLER):
                self.answered = shop.called("graph.batch", edits=[
                    {"tool": "ooad-class.rename", "arguments": {"file": "work/job.py", "read_path": "work/job", "name": "Task"}},
                    {"tool": "ooad-class.rename_member", "arguments": {"file": "work/job.py", "read_path": "work/task", "member": "work/task/run", "name": "go"}}])
                self.badge = shop.project.graph.format_state(FidelityFormat("clean_engineering", "model", "python"), True)
            self.told = list(shop.told)
            shop.called("graph.synch")
            self.written = shop.project.texts

        with it("should be named as waiting, not as written, and told once"):
            expect((self.answered["files_waiting"], CALLER in self.answered["files_written"], len(self.told))).to(equal(([CALLER], False, 1)))

        with it("should be said on its format's badge"):
            expect((self.badge.format, self.badge.failure)).to(equal(("python", self.told[0])))

        with it("should be written with every edit of the batch"):
            expect(self.written).to(equal(TASK_GO))

    with context("whose own card is held"):
        with before.all:
            shop = Shop()
            with held_open(shop, CARD):
                shop.renamed(file=CARD)
                self.texts = shop.project.texts
                shop.renamed("Chore", "work/task", CARD)
            shop.called("graph.synch")
            self.written, self.differences = shop.project.texts, shop.project.differences

        with it("should be made in the code, and on the card once it is let go"):
            expect(self.texts).to(equal({**TASK, CARD: FILES[CARD]}))
            expect((self.written, self.differences)).to(equal((called(("Job", "Chore")), set())))

    with context("when the server ends while it waits"):
        with before.all:
            shop, roots = Shop(), [ThrowawayProject().root for _ in range(2)]
            with files_held_open(*(root / CALLER for root in (shop.project.root, *roots))):
                shop.renamed()
                self.next = shop.next_server(roots[0])
                self.held = (self.next.project.texts[CALLER], self.next.callers, list(self.next.told))
                self.next.member_renamed()
                self.last = self.next.next_server(roots[1])
                self.callers = self.last.callers
            self.last = self.last.next_server()
            self.written, self.callers_last = self.last.project.texts, self.last.callers

        with it("should be shown by the next server, which tells nobody again"):
            expect(self.held).to(equal((FILES[CALLER], ["use/module/second work/task/run"], [])))

        with it("should wait on with the edits that one makes"):
            expect(self.callers).to(equal(["use/module/second work/task/go"]))

        with it("should be written as a server starts once the file is let go"):
            expect((self.written, self.callers_last)).to(equal((TASK_GO, ["use/module/second work/task/go"])))

    with context("that another hand changes while it waits"):
        with before.all:
            shop = Shop()
            with held_open(shop, CALLER):
                shop.renamed()
            shop.write(MINE)
            for _ in range(2):
                shop.called("graph.synch")
            self.text, self.shown, self.told = shop.project.texts[CALLER], shop.lines_shown, shop.told[1:]
            self.told_next = shop.next_server().told

        with it("should keep that hand's words in the file, and show the edit"):
            expect((self.text, self.shown)).to(equal((MINE, "def second(job: Task) -> None:")))

        with it("should tell the chat once that it was changed outside the session, by whichever server"):
            expect(len(self.told)).to(equal(1))
            expect(self.told[0]).to(contain("it was changed outside this session"))
            expect(self.told_next).to(be_empty)

    with context("whose line endings git changes while it waits"):
        with before.all:
            shop = Shop()
            with held_open(shop, CALLER):
                shop.renamed()
            file = shop.project.root / CALLER
            file.write_bytes(FILES[CALLER].replace("\n", "\r\n").encode())
            shop.called("graph.synch")
            self.written = file.read_bytes()

        with it("should be written with the line endings the file has"):
            expect(self.written).to(equal(TASK[CALLER].replace("\n", "\r\n").encode()))

    with context("that somebody takes away while it waits"):
        with before.all:
            shop = Shop()
            with held_open(shop, CALLER):
                shop.renamed()
            (shop.project.root / CALLER).unlink()
            shop.called("graph.synch")
            self.there, self.told = (shop.project.root / CALLER).exists(), shop.told[1:]
            shop.write(FILES[CALLER])
            shop.called("graph.synch")
            self.put_back = shop.project.texts[CALLER]

        with it("should not be made again, and the chat told"):
            expect((self.there, len(self.told))).to(equal((False, 1)))
            expect(self.told[0]).to(contain("it was taken away outside this session"))

        with it("should be written once it is put back"):
            expect(self.put_back).to(equal(TASK[CALLER]))

    with context("when a later edit of it fails"):
        with before.all:
            shop = Shop()
            with held_open(shop, CALLER):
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
            expect((self.written, self.differences)).to(equal((TASK, set())))


class _MetHalfway(dict):
    """Why an edit's files wait, whose next one is given only once another thread has asked meanwhile."""

    def __init__(self, waits: dict[str, str], asked: Callable[[], object]) -> None:
        super().__init__(waits)
        self._asked = asked
        self.answers: list[object] = []
        self.thread: threading.Thread | None = None

    def __setitem__(self, file: str, why: str) -> None:
        self.thread = threading.Thread(target=lambda: self.answers.append(self._asked()))
        self.thread.start()
        self.thread.join(_MEANWHILE_SECONDS)
        super().__setitem__(file, why)


with description("a file that waits, read by one thread while another changes what the change log says of it") as self:
    with before.all:
        self.shop = Shop()
        with held_open(self.shop, CALLER):
            self.shop.renamed()
        graph = self.shop.project.graph
        self.log, self.path = graph.changes, self.shop.project.root / CALLER
        self.read = lambda: graph.files_waiting.text_of(self.path)
        self.edits = self.log.waiting_at(CALLER)

    with after.all:
        projects_closed()

    with it("should be read as the text it waits for while why it waits is said again"):
        edit = self.edits[-1]
        edit.waits.clear()
        edit.held.add(CALLER)
        edit.waits = _MetHalfway({}, self.read)
        self.log.waits(edit, CALLER, "it is open in another program")
        edit.waits.thread.join()
        expect(edit.waits.answers).to(equal([TASK[CALLER]]))

    with it("should be read whole before the edit it waits for leaves the log"):
        letting_go = threading.Thread(target=lambda: self.log.written(CALLER, self.edits))
        still_waits = []

        def met(edit: EditInLog, file: str) -> str | None:
            letting_go.start()
            letting_go.join(_MEANWHILE_SECONDS)
            still_waits.append(file in edit.waits)
            return as_said(edit, file)

        as_said = EditInLog.text_left
        with patch.object(EditInLog, "text_left", met):
            text = self.read()
        letting_go.join()
        expect((still_waits, text)).to(equal(([True], TASK[CALLER])))


def _left_for_main() -> Shop:
    """A project whose rename, made on the branch fix-cart, has one file waiting."""
    shop = Shop()
    checked_out_in(shop, "fix-cart")
    with held_open(shop, CALLER):
        shop.renamed()
    return shop


with description("a file that waits for an edit made on another branch"):
    with after.all:
        projects_closed()

    with context("whose other files came along to the branch checked out"):
        with before.all:
            shop = _left_for_main()
            checked_out_in(shop, "main")
            shop.called("graph.synch")
            self.texts = shop.project.texts

        with it("should be written there too"):
            expect(self.texts).to(equal(TASK))

    with context("whose other files are as that branch has them"):
        with before.all:
            shop = _left_for_main()
            # git writes no file both branches hold alike, such as the one that waits, which the edit never wrote.
            shop.checked_out("main", {file: text for file, text in FILES.items() if file != CALLER})
            shop.called("graph.synch")
            shop.called("graph.synch")
            self.texts, self.callers, self.told = shop.project.texts, shop.callers, shop.told[1:]
            shop.member_renamed_on_main()
            self.edited = shop.project.texts
            shop.checked_out("main", FILES)
            shop.checked_out("fix-cart", {file: text for file, text in TASK.items() if file != CALLER})
            shop.called("graph.synch")
            self.texts_back, self.callers_back = shop.project.texts, shop.callers

        with it("should be left as it is, and read as it is"):
            expect((self.texts, self.callers)).to(equal((FILES, ["use/module/second work/job/run"])))

        with it("should be edited there as it is"):
            expect(self.edited).to(equal(called(("run(", "go("))))

        with it("should be told once as waiting for its branch"):
            expect(len(self.told)).to(equal(1))
            expect(self.told[0]).to(contain("it was edited on the branch fix-cart, and main is checked out"))

        with it("should be written once its branch is back with its files"):
            expect((self.texts_back, self.callers_back)).to(equal((TASK, ["use/module/second work/task/run"])))


# Card 48021480a0cb: write_node_edit_to_code's story test waited for ever for two edits, the second rewording a step the
# first put in, since each edit was held against the file alone and the first's wording was no longer in it.
with description("the edits a file waits for, held against its text as somebody else wrote it"):
    with before.all:
        step = 'with then("the edit is refused"):\n'
        first = EditInLog(EditProcess.current(), writes=[FileWrite("story.py", "scenario\n", "scenario\n" + step)])
        second = EditInLog(EditProcess.current(), writes=[FileWrite("story.py", "scenario\n" + step, 'scenario\nwith then("the edit is refused, naming the file"):\n')])
        self.edits = [first, second]

    with it("should be held by a text with what the last of them left, a step the first put in reworded by the second"):
        expect(edits_held(self.edits, "story.py", 'scenario\nwith then("the edit is refused, naming the file"):\n    pass\n')).to(equal(True))

    with it("should not be held by a text with only what the first left"):
        expect(edits_held(self.edits, "story.py", 'scenario\nwith then("the edit is refused"):\n')).to(equal(False))
