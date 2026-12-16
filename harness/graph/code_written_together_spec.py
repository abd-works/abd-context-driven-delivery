"""The code files one edit changes, one of which somebody changed where the edit changes it too: all are written or none, so
the code runs meanwhile, and the chat is told once (card 8821c7a75dd6, the judge's probe r18)."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from harness.graph.files_of_edit import FilesOfEdit
from harness.graph.waiting_shop_spec_support import CALLER, CARD, FILES, TASK, TASK_GO, Shop, held_open, refusing

JOB, FIRST = "work/job.py", "use/first.py"
CODE = {file: FILES[file] for file in (JOB, FIRST, CALLER)}
# The line the rename of the class changes, as somebody else writes it.
JOB_BY_HAND = FILES[JOB].replace("class Job:", "class Job(object):")
CALLER_BY_HAND = FILES[CALLER].replace("import Job", "import Job  # mine")


def _renamed_beside(file: str, text: str) -> Shop:
    shop = Shop()
    shop.callers
    _saved(shop, file, text)
    shop.renamed()
    return shop


def _saved(shop: Shop, file: str, text: str) -> None:
    (shop.project.root / file).write_bytes(text.encode("utf-8"))


def _code(shop: Shop) -> dict[str, str]:
    return {file: text for file, text in shop.project.texts.items() if file in CODE}


with description("a class renamed while somebody changed the line it changes in its own file") as self:
    with before.all:
        self.shop = _renamed_beside(JOB, JOB_BY_HAND)
        self.texts, self.told, self.callers = self.shop.project.texts, list(self.shop.told), self.shop.callers

    with after.all:
        projects_closed()

    with it("should leave every code file as it was, so the code runs, and write its card"):
        expect(self.texts).to(equal({**CODE, JOB: JOB_BY_HAND, CARD: TASK[CARD]}))

    with it("should show the edit in each on the graph"):
        expect(self.callers).to(equal(["use/module/second work/task/run"]))

    with it("should tell the chat once, naming that file and those that wait with it"):
        expect(len(self.told)).to(equal(1))
        expect(self.told[0]).to(contain(f"{JOB.rpartition('/')[2]} was changed by hand since the graph read it, so it waits", "changed outside this session", f"{FIRST}, {CALLER}"))

    with context("then edited again") as self:
        with before.all:
            self.shop.told.clear()
            self.shop.member_renamed()
            self.after_edit, self.told_again = _code(self.shop), list(self.shop.told)

        with it("should have every file wait still, with nothing told again"):
            expect((self.after_edit, self.told_again)).to(equal(({**CODE, JOB: JOB_BY_HAND}, [])))

    with context("then the next server started") as self:
        with before.all:
            shop = self.shop.next_server()
            self.texts, self.callers = _code(shop), shop.callers

        with it("should have every file wait still, and show both edits"):
            expect((self.texts, self.callers)).to(equal(({**CODE, JOB: JOB_BY_HAND}, ["use/module/second work/task/go"])))

    with context("then that file settled, and graph.synch called") as self:
        with before.all:
            _saved(self.shop, JOB, FILES[JOB])
            self.shop.called("graph.synch")
            self.texts, self.differences = self.shop.project.texts, self.shop.project.differences

        with it("should write every file, with nothing waiting"):
            expect(self.texts).to(equal(TASK_GO))
            expect((self.shop.project.graph.files_waiting.failures, self.differences)).to(equal(([], set())))


with description("a class renamed while somebody changed the line it changes in a file that uses it") as self:
    with before.all:
        self.shop = _renamed_beside(CALLER, CALLER_BY_HAND)
        self.texts, self.told = self.shop.project.texts, list(self.shop.told)

    with after.all:
        projects_closed()

    with it("should leave every code file as it was, so the code runs, and write its card"):
        expect(self.texts).to(equal({**CODE, CALLER: CALLER_BY_HAND, CARD: TASK[CARD]}))

    with it("should tell the chat once, naming that file and those that wait with it"):
        expect(len(self.told)).to(equal(1))
        expect(self.told[0]).to(contain("second.py was changed by hand since the graph read it, so it waits", f"{FIRST}, {JOB}"))

    with context("then discarded") as self:
        with before.all:
            self.shop.called("graph.discard", position=1)

        with it("should hold every file as it was, with the other hand's line"):
            expect(self.shop.project.texts).to(equal({**FILES, CALLER: CALLER_BY_HAND}))
            expect(self.shop.project.graph.files_waiting.failures).to(be_empty)


with description("a class renamed while somebody changed other lines of a file that uses it") as self:
    with before.all:
        self.shop = Shop()
        self.shop.callers
        _saved(self.shop, CALLER, FILES[CALLER] + "\n\nX = 1\n")
        self.shop.renamed()

    with after.all:
        projects_closed()

    with it("should write every file, joined with those lines, with nothing told"):
        expect(self.shop.project.texts).to(equal({**TASK, CALLER: TASK[CALLER] + "\n\nX = 1\n"}))
        expect(self.shop.told).to(be_empty)


with description("a class renamed while one file that uses it is held open and another cannot be written") as self:
    with before.all:
        self.shop = Shop()
        self.shop.callers
        self.refused = ""
        with held_open(self.shop, CALLER), refusing(self.shop, JOB):
            try:
                self.shop.renamed()
            except Exception as refused:  # noqa: BLE001 - the spec asks what it left
                self.refused = str(refused)
        self.waiting = self.shop.project.graph.files_waiting.failures
        self.shop.called("graph.synch")

    with after.all:
        projects_closed()

    with it("should change nothing, the file held open not written later either"):
        expect(self.refused).to(contain("nothing changed"))
        expect((self.waiting, self.shop.project.texts, self.shop.told)).to(equal(([], FILES, [])))


with description("an edit that takes a code file away and writes another, where somebody changed the line it writes") as self:
    with before.all:
        self.shop = Shop()
        self.shop.callers
        texts, root = self.shop.project.graph.file_texts, self.shop.project.root
        _saved(self.shop, CALLER, CALLER_BY_HAND)
        files_of_edit, self.refused = FilesOfEdit(self.shop.project.graph), ""
        try:
            with files_of_edit.or_taken_back():
                texts.write(root / CALLER, FILES[CALLER].replace("import Job", "import Job as Task").splitlines(keepends=True))
                texts.take_away(root / FIRST)
        except Exception as refused:  # noqa: BLE001 - the spec asks which refusal it is
            self.refused = f"{type(refused).__name__}: {refused}"
        self.waiting, self.texts = self.shop.project.graph.files_waiting.failures, self.shop.project.texts

    with after.all:
        projects_closed()

    with it("should be refused, naming that file, since a file taken away cannot wait with it"):
        expect(self.refused).to(contain("CodeFilesInConflict", f"{CALLER}: it was changed outside this session", "then make the edit again"))

    with it("should leave every file as it was, with none waiting"):
        expect((self.texts, self.waiting)).to(equal(({**FILES, CALLER: CALLER_BY_HAND}, [])))
