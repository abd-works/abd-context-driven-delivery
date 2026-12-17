"""An edit that waits in the change log undone whole through graph.discard: in the files it was written in and in those that
wait for it, all of them or none (card 9e638dacde0f)."""

import errno
from collections.abc import Iterator
from contextlib import contextmanager
from unittest.mock import patch

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed
from harness.drawio import DrawioFile
from harness.graph.change_log import ChangeLog, FidelityFormat
from harness.graph.persistent_node import PersistentNode
from harness.graph.waiting_shop_spec_support import CALLER, CARD, FILES, MINE, TASK, TASK_GO, Shop, checked_out_in, held_open, refusing
from harness.graph.writes_after_answer import WritesAfterAnswer

_MODEL_DRAWIO = FidelityFormat("clean_engineering", "model", "drawio")
_DRAWING = "work/.context/work-model.drawio"
_NOTHING_DRAWN = '<mxfile><diagram id="work" name="work"><mxGraphModel><root><mxCell id="0"/><mxCell id="1" parent="0"/></root></mxGraphModel></diagram></mxfile>'
_CALLER_READS = ["use/module/second work/job/run"]


def _renamed_and_held() -> Shop:
    """A shop whose class Job is renamed Task while another program holds one file that names it open."""
    shop = Shop()
    shop.callers
    with held_open(shop, CALLER):
        shop.renamed()
    return shop


@contextmanager
def _python_failing() -> Iterator[None]:
    """Have each write of a change in Python fail."""
    write_in = PersistentNode.write_in

    def failing(node: PersistentNode, format: str, change: object) -> None:
        if format == "python":
            raise OSError(errno.ENOSPC, "No space left on device")
        write_in(node, format, change)

    with patch.object(PersistentNode, "write_in", failing):
        yield


def _renamed_on_its_card_alone() -> Shop:
    """A shop whose class is renamed on its card, the write in its code failed."""
    shop = Shop()
    shop.callers
    with _python_failing():
        shop.renamed(file=CARD)
    return shop


def _drawn_renamed_and_held() -> Shop:
    """A shop with a class diagram whose card a person placed, then its class renamed Task while another program holds
    open one file that names it: the drawing (placed) as it was before the rename."""
    shop = Shop(EditedProject({**FILES, _DRAWING: _NOTHING_DRAWN}, ("markdown", "python", "drawio")))
    shop.callers
    shop.called("ooad-class.new_member", file=CARD, read_path="work/job", declaration="late(): None")
    drawing = shop.project.root / _DRAWING
    # A person moves the class's card, and the drawing is rendered, which keeps it there and stamps the drawing.
    shop.placed = _drawing(shop).replace('x="60" y="60"', 'x="420" y="300"')
    drawing.write_text(shop.placed, encoding="utf-8", newline="\n")
    shop.project.graph.render_stamps.stamp(drawing, shop.placed)
    with held_open(shop, CALLER):
        shop.renamed(file=CARD)
    return shop


def _drawing(shop: Shop) -> str:
    return (shop.project.root / _DRAWING).read_text(encoding="utf-8")


# The caller as somebody wrote it by hand after the graph read it: the rename's words, with a comment of their own on the
# line the rename writes, so the two cannot be joined.
_HELD = TASK[CALLER].replace("-> None:", "-> None:  # by hand")
# The card as somebody wrote it by hand: the rename's heading, with a description put in just under it.
_CARD_HELD = TASK[CARD].replace("## Task\n", "## Task\n\nA job to do.\n")


def _held_by_hand(*edits: str) -> Shop:
    """A shop whose caller somebody changed by hand without the rename's words before its class was renamed, and each of
    edits made, so the caller waits for them; then wrote the rename's words there by hand, which the graph has not read."""
    shop = Shop()
    shop.callers
    shop.write(MINE)
    shop.renamed()
    for each in edits:
        getattr(shop, each)()
    shop.write(_HELD)
    return shop


def _discard_answered(shop: Shop, **arguments: object) -> dict:
    """What graph.discard of change 1 answers."""
    return shop.called("graph.discard", position=1, **arguments)


def _log_of(shop: Shop) -> ChangeLog:
    """The change log of the shop's project as its file says it."""
    return ChangeLog(shop.project.graph.changes.file)


def _discarded(shop: Shop, position: int = 1, **arguments: object) -> str:
    """What graph.discard is refused with; empty once it is made."""
    with shop._telling():
        return shop.project.refusal("graph.discard", position=position, **arguments)


with description("a change that waits, discarded") as self:
    with after.all:
        projects_closed()

    with context("while a file waits for it"):
        with before.all:
            shop = _renamed_and_held()
            told = len(shop.told)
            self.refused, self.told = _discarded(shop), shop.told[told:]
            self.texts, self.differences, self.callers = shop.project.texts, shop.project.differences, shop.callers
            self.logged, self.waiting = shop.project.operations_logged, shop.project.graph.files_waiting.failures
            self.next = shop.next_server()
            self.next_callers, self.next_logged = self.next.callers, self.next.project.operations_logged
            shop.renamed("Chore")
            self.edited = shop.project.texts[CALLER]

        with it("should be taken out of each file that held it, and the other left as it was"):
            expect((self.refused, self.texts)).to(equal(("", FILES)))

        with it("should be gone from the graph and the log, with nothing more told"):
            expect((self.differences, self.callers, self.logged, self.waiting, self.told)).to(equal((set(), _CALLER_READS, [], [], [])))

        with it("should be gone for the next server too"):
            expect((self.next.project.texts, self.next_callers, self.next_logged, self.next.told)).to(equal((FILES, _CALLER_READS, [], [])))

        with it("should leave the next edit to be made on the files as they were"):
            expect(self.edited).to(equal(FILES[CALLER].replace("Job", "Chore")))

    with context("while another program holds a file that was written"):
        with before.all:
            shop = _renamed_and_held()
            with held_open(shop, "use/first.py"):
                self.refused = _discarded(shop)
                self.texts, self.differences = shop.project.texts, shop.lines_shown
            shop.called("graph.synch")
            self.written, self.left = shop.project.texts, shop.project.differences

        with it("should be undone everywhere else, and shown as undone"):
            expect((self.refused, self.texts, self.differences)).to(equal(("", {**FILES, "use/first.py": TASK["use/first.py"]}, "def second(job: Job) -> None:")))

        with it("should be taken out of that file once it is let go"):
            expect((self.written, self.left)).to(equal((FILES, set())))

    with context("while a format that failed has not written it"):
        with before.all:
            shop = _renamed_on_its_card_alone()
            self.next = shop.next_server
            self.held = shop.project.texts
            self.refused, self.texts, self.differences = _discarded(shop), shop.project.texts, shop.project.differences

        with it("should be taken out of the format that held it"):
            expect(self.held).to(equal({**FILES, CARD: TASK[CARD]}))
            expect((self.refused, self.texts, self.differences)).to(equal(("", FILES, set())))

    with context("once a synch wrote it in some files of a format that had failed"):
        with before.all:
            self.undone = []
            for is_restarted in (False, True):
                shop = _renamed_on_its_card_alone()
                with held_open(shop, CALLER):
                    shop.called("graph.synch")
                    held = shop.project.texts
                if is_restarted:
                    shop.project.graph.changes.trim_to(0)
                    # The next server, with the file still held, finds in the log what this one wrote.
                    with patch("harness.graph.files_waiting.FilesWaiting._written_or_why", return_value="the file is held open"):
                        shop = shop.next_server()
                refused = _discarded(shop)
                self.undone.append((held, refused, shop.project.texts, shop.project.differences))

        with it("should be taken out of those too, by the next server as well"):
            expect(self.undone).to(equal([({**TASK, CALLER: FILES[CALLER]}, "", FILES, set())] * 2))

    with context("one of a batch"):
        with before.all:
            shop = Shop()
            with held_open(shop, CALLER):
                shop.called("graph.batch", edits=[
                    {"tool": "ooad-class.rename", "arguments": {"file": "work/job.py", "read_path": "work/job", "name": "Task"}},
                    {"tool": "ooad-class.rename_member", "arguments": {"file": "work/job.py", "read_path": "work/task", "member": "work/task/run", "name": "go"}}])
            self.refused, self.texts, self.differences, self.logged = _discarded(shop, 2), shop.project.texts, shop.project.differences, shop.project.operations_logged

        with it("should leave together with the batch's other changes"):
            expect((self.refused, self.texts, self.differences, self.logged)).to(equal(("", FILES, set(), [])))

    with context("with a later edit on the same files"):
        with before.all:
            shop = _renamed_and_held()
            with held_open(shop, CALLER):
                shop.member_renamed()
            self.refused, self.kept, self.logged = _discarded(shop), shop.project.texts, shop.project.operations_logged
            self.in_turn = (_discarded(shop, 2), shop.project.texts, shop.callers, _discarded(shop), shop.project.texts, shop.project.differences)

        with it("should be refused, naming the file and that edit, and change nothing"):
            expect(self.refused).to(contain("Change 2 (rename_member on work/task) wrote"))
            expect(self.refused).to(contain("nothing was written"))
            expect((self.kept, self.logged)).to(equal(({**TASK_GO, CALLER: FILES[CALLER]}, ["rename", "rename_member"])))

        with it("should be undone once the later one is"):
            expect(self.in_turn).to(equal(("", {**TASK, CALLER: FILES[CALLER]}, ["use/module/second work/task/run"], "", FILES, set())))

    with context("with a file it was written in changed outside the session since"):
        with before.all:
            shop = _renamed_and_held()
            first = shop.project.root / "use/first.py"
            first.write_text(TASK["use/first.py"].replace("first", "mine"), encoding="utf-8", newline="\n")
            self.refused, self.texts, self.logged = _discarded(shop), shop.project.texts, shop.project.operations_logged

        with it("should be refused, naming that file, and change nothing"):
            expect(self.refused).to(contain("use/first.py was changed outside this session"))
            expect((self.texts, self.logged)).to(equal(({**TASK, CALLER: FILES[CALLER], "use/first.py": TASK["use/first.py"].replace("first", "mine")}, ["rename"])))

    with context("with a file it was written in changed outside the session since, in other lines"):
        with before.all:
            shop = _renamed_and_held()
            file, self.added = shop.project.root / "use/first.py", "\n\ndef third() -> int:\n    return 3\n"
            file.write_bytes((TASK["use/first.py"] + self.added).replace("\n", "\r\n").encode())
            self.refused = _discarded(shop)
            self.written, self.texts, self.differences = file.read_bytes(), shop.project.texts, shop.project.differences

        with it("should be undone there too, with what was written beside it kept"):
            expect((self.refused, self.written)).to(equal(("", (FILES["use/first.py"] + self.added).replace("\n", "\r\n").encode())))
            expect((self.texts[CALLER], self.texts["work/job.py"], self.differences)).to(equal((FILES[CALLER], FILES["work/job.py"], set())))

    with context("with the file that waits changed outside the session"):
        with before.all:
            shop = _renamed_and_held()
            shop.write(MINE)
            shop.called("graph.synch")
            self.refused, self.texts, self.shown, self.differences = _discarded(shop), shop.project.texts, shop.lines_shown, shop.project.differences

        with it("should keep that file's words, which the graph then shows, and be undone in the others"):
            expect((self.refused, self.texts, self.shown, self.differences)).to(equal(("", {**FILES, CALLER: MINE}, "def mine(job: Job) -> None:", set())))

    with context("with the file that waits taken away outside the session"):
        with before.all:
            shop = _renamed_and_held()
            (shop.project.root / CALLER).unlink()
            self.refused, self.there, self.card = _discarded(shop), (shop.project.root / CALLER).exists(), (shop.project.root / CARD).read_text(encoding="utf-8")

        with it("should leave it away, and be undone in the others"):
            expect((self.refused, self.there, self.card)).to(equal(("", False, FILES[CARD])))

    with context("when one of its files cannot be written"):
        with before.all:
            shop = _renamed_and_held()
            with refusing(shop, "use/first.py"):
                self.refused = _discarded(shop)
                self.texts, self.logged, self.shown = shop.project.texts, shop.project.operations_logged, shop.lines_shown
            shop.called("graph.synch")
            self.written, self.differences = shop.project.texts, shop.project.differences

        with it("should be refused, with each file it was taken out of holding it again"):
            expect(self.refused).to(contain("use/first.py could not be put back"))
            expect((self.texts, self.logged, self.shown)).to(equal((TASK, ["rename"], "def second(job: Task) -> None:")))
            expect((self.written, self.differences)).to(equal((TASK, set())))

    with context("on another branch than it was made on"):
        with before.all:
            shop = Shop()
            checked_out_in(shop, "fix-cart")
            with held_open(shop, CALLER):
                shop.renamed()
            shop.checked_out("main", FILES)
            self.refused, self.texts = _discarded(shop), shop.project.texts

        with it("should be refused, naming the branch to check out"):
            expect(self.refused).to(contain("it was made on the branch fix-cart"))
            expect(self.texts).to(equal(FILES))

    with context("in one format alone"):
        with before.all:
            shop = _renamed_on_its_card_alone()
            self.other = _discarded(shop, format="markdown")
            self.refused, self.texts = _discarded(shop, format="python"), shop.project.texts
            self.synched = shop.called("graph.synch")
            self.after = shop.project.texts

        with it("should be refused for a format that does not wait for it, naming those that do"):
            expect(self.other).to(contain("markdown does not wait for it. These wait: 1 (rename on work/job) for python"))

        with it("should have that format stop waiting, with no file written then or later"):
            expect((self.refused, self.texts, self.after, self.synched["waiting"])).to(equal(("", {**FILES, CARD: TASK[CARD]}, {**FILES, CARD: TASK[CARD]}, [])))

        # Card 1b8045e1e563: changes 1124-1128 waited on space/kanban/ticket.py, changed by hand where the edits wrote and
        # holding them already; graph.synch could not join the two and graph.discard with format python was refused,
        # "python does not wait for it", so every later edit of the file waited behind them.
        with context("whose file of that format waits, changed outside the session where the edit wrote, holding its words"):
            with before.all:
                shop = _held_by_hand()
                self.answered = _discard_answered(shop, format="python")
                self.discarded, self.shown = shop.project.texts, shop.lines_shown
                self.synched, self.texts = shop.called("graph.synch"), shop.project.texts
                self.next = shop.next_server()
                shop.member_renamed()
                self.after_another = shop.project.texts[CALLER]

            with it("should have that file stop waiting, its words as they are, with no file written"):
                expect(self.discarded).to(equal({**FILES, CARD: TASK[CARD], CALLER: _HELD}))

            with it("should answer that file, and the files that waited only with it, which the next synch writes"):
                expect((self.answered["stopped_waiting"], sorted(self.answered["written_by_synch"]))).to(equal(([CALLER], ["use/first.py", "work/job.py"])))

            with it("should have the next synch write the edit in the files that waited only with that one"):
                expect((self.texts, self.synched["waiting"])).to(equal(({**TASK, CALLER: _HELD}, [])))

            with it("should have the graph show that file as it is"):
                expect(self.shown).to(equal("def second(job: Task) -> None:  # by hand"))

            with it("should leave nothing waiting once the log is read again"):
                expect((self.next.project.graph.files_waiting.failures, self.next.told)).to(equal(([], [])))

            with it("should write a later edit onto that file's words"):
                expect(self.after_another).to(equal(_HELD.replace("run(", "go(")))

        # Card 7f62f1f11f3e: the discard let a file stop waiting whatever it held, so one without the edit's words, or
        # taken away, never got the edit while every screen showed it.
        with context("whose file of that format waits, changed outside the session without the edit's words"):
            with before.all:
                shop = Shop()
                shop.callers
                shop.write(MINE)
                shop.renamed()
                self.refused, self.texts = _discarded(shop, format="python"), shop.project.texts
                self.waiting = [each.file for each in shop.project.graph.files_waiting.failures]

            with it("should be refused, naming the file and the way out"):
                expect(self.refused).to(contain(f"{CALLER} does not hold the edit's words, or was taken away, so it would never get the edit: put the edit's words there and discard it again, or discard the edit in every format"))

            with it("should leave every file as it was, that one still waiting"):
                expect((self.texts, any(each.endswith("second.py") for each in self.waiting))).to(equal(({**FILES, CARD: TASK[CARD], CALLER: MINE}, True)))

        # Card 48021480a0cb: the edit's words anywhere in the file were taken for the edit.
        with context("whose file of that format waits, changed outside the session with the edit's words only scattered over it"):
            with before.all:
                shop = Shop()
                shop.callers
                shop.write(MINE)
                shop.renamed()
                shop.write(MINE + "# second Task\n")
                self.refused = _discarded(shop, format="python")

            with it("should be refused, naming the file and the way out"):
                expect(self.refused).to(contain(f"{CALLER} does not hold the edit's words"))

        with context("whose file of that format waits, taken away outside the session"):
            with before.all:
                shop = _held_by_hand()
                (shop.project.root / CALLER).unlink()
                self.refused, self.there = _discarded(shop, format="python"), (shop.project.root / CALLER).exists()

            with it("should be refused, naming the file"):
                expect((self.refused, self.there)).to(equal((self.refused, False)))
                expect(self.refused).to(contain(f"{CALLER} does not hold the edit's words, or was taken away"))

        with context("whose file of that format waits for two edits, holding the first one's words"):
            with before.all:
                shop = _held_by_hand("member_renamed")
                self.answered = _discard_answered(shop, format="python")
                self.texts = shop.project.texts

            with it("should have that file stop waiting for the first edit alone"):
                expect(self.answered["stopped_waiting"]).to(equal([CALLER]))
                expect([each["position"] for each in self.answered["waiting"]]).to(contain(2))

            with it("should leave that file's words as they are"):
                expect(self.texts[CALLER]).to(equal(_HELD))

        with context("whose markdown file waits, changed outside the session where the edit wrote, holding its words"):
            with before.all:
                shop = Shop()
                shop.callers
                (shop.project.root / CARD).write_text(_CARD_HELD.replace("Task", "Work"), encoding="utf-8", newline="\n")
                shop.renamed(file=CARD)
                (shop.project.root / CARD).write_text(_CARD_HELD, encoding="utf-8", newline="\n")
                self.answered = _discard_answered(shop, format="markdown")
                self.card = shop.project.texts[CARD]

            with it("should have the card stop waiting, as it is"):
                expect((self.answered["stopped_waiting"], self.card)).to(equal(([CARD], _CARD_HELD)))

    with context("that nothing waits for"):
        with before.all:
            shop = Shop()
            shop.renamed()
            with held_open(shop, CALLER):
                shop.member_renamed()
            self.made, self.unknown = _discarded(shop, 1), _discarded(shop, 9)

        with it("should be refused, naming the changes that wait"):
            expect(self.made).to(contain(f"every file and format holds it, so undo it with the node tools. These wait: 2 (rename_member on work/task) for {CALLER}"))

        with it("should be refused for a change the log does not hold"):
            expect(self.unknown).to(contain("the change log holds no such change"))

    with context("from inside a batch"):
        with before.all:
            shop = _renamed_and_held()
            with held_open(shop, CALLER):
                self.answered = shop.called("graph.batch", edits=[{"tool": "graph.discard", "arguments": {"position": 1}}])["edits"][0]["failure"]
                self.texts, self.logged = shop.project.texts, shop.project.operations_logged

        with it("should be refused, with every file as it was"):
            expect(self.answered).to(contain("call it by itself, not in a graph.batch"))
            expect((self.texts, self.logged)).to(equal(({**TASK, CALLER: FILES[CALLER]}, ["rename"])))

    with context("that a drawing shows, its card placed by a person"):
        with before.all:
            shop = _drawn_renamed_and_held()
            self.shown, self.placed = _drawing(shop), shop.placed
            self.refused = _discarded(shop, 2)
            self.drawn, self.log = _drawing(shop), _log_of(shop)

        with it("should be taken out of the drawing, the card where the person placed it"):
            expect((self.refused, "Task" in self.shown)).to(equal(("", True)))
            expect(DrawioFile.from_text(self.drawn).whole.boxes()).to(equal(DrawioFile.from_text(self.placed).whole.boxes()))
            expect(("Task" in self.drawn, "Job" in self.drawn)).to(equal((False, True)))

        with it("should leave no drawing in the change log that still shows it"):
            expect(self.log.undone_drawings(_MODEL_DRAWIO)).to(equal([]))

        with context("that another program holds open"):
            with before.all:
                shop = _drawn_renamed_and_held()
                with held_open(shop, _DRAWING):
                    told = len(shop.told)
                    self.refused = _discarded(shop, 2)
                    self.told, self.kept = shop.told[told:], _log_of(shop).behind(_MODEL_DRAWIO)
                    self.still_held = shop.called("graph.synch")
                self.shown = _drawing(shop)
                self.synched = shop.called("graph.synch")
                self.drawn, self.placed = _drawing(shop), shop.placed
                self.left = _log_of(shop).undone_drawings(_MODEL_DRAWIO)

            with it("should be told once, the drawing it is still on named"):
                expect((self.refused, len(self.told))).to(equal(("", 1)))
                expect(self.told[0]).to(contain("work-model.drawio: the change was discarded, and the drawing still shows it"))

            with it("should wait in the change log, with why"):
                waiting = self.still_held["waiting"]
                expect((self.kept, "Task" in self.shown, [each["format"] for each in waiting])).to(equal((1, True, ["clean_engineering/model/drawio"])))
                expect(waiting[0]["failure"]).to(contain("work/.context/work-model.drawio still shows change 2 (rename on work/job"))

            with it("should be taken out of the drawing by graph.synch once it can be written"):
                expect(DrawioFile.from_text(self.drawn).whole.boxes()).to(equal(DrawioFile.from_text(self.placed).whole.boxes()))
                expect(("Task" in self.drawn, "Job" in self.drawn, self.synched["waiting"], self.left)).to(equal((False, True, [], [])))

        with context("the server ended before it was drawn again"):
            with before.all:
                shop = _drawn_renamed_and_held()
                with patch.object(WritesAfterAnswer, "add"):
                    _discarded(shop, 2)
                self.shown = _drawing(shop)
                shop.project.graph.changes.trim_to(shop.project.graph.changes.last_position)
                following = shop.next_server()
                # The class is renamed before the drawing is looked at: the card is the one the person placed still.
                following.renamed("Chore", file=CARD)
                self.drawn, self.placed = _drawing(following), shop.placed
                self.left = _log_of(following).undone_drawings(_MODEL_DRAWIO)

            with it("should be taken out of the drawing as the next server loads the graph, an edit made since drawn too"):
                expect("Task" in self.shown).to(equal(True))
                expect(list(DrawioFile.from_text(self.drawn).whole.boxes().values())).to(equal(list(DrawioFile.from_text(self.placed).whole.boxes().values())))
                expect(("Task" in self.drawn, "Chore" in self.drawn, self.left)).to(equal((False, True, [])))

        with context("the drawing taken away since"):
            with before.all:
                shop = _drawn_renamed_and_held()
                with patch.object(WritesAfterAnswer, "add"):
                    _discarded(shop, 2)
                (shop.project.root / _DRAWING).unlink()
                self.synched, self.there = shop.called("graph.synch"), (shop.project.root / _DRAWING).exists()
                self.left = _log_of(shop).undone_drawings(_MODEL_DRAWIO)

            with it("should wait for it no more, and draw none"):
                expect((self.synched["waiting"], self.there, self.left)).to(equal(([], False, [])))
