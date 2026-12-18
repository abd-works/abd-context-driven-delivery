"""An old copy of a file saved from an editor over the edits node tools made since it was opened: the chat is told each edit
it took out, once, for every file saved, and the files stay as they were saved (card 8821c7a75dd6)."""

from expects import be_empty, contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import projects_closed
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject
from harness.graph.waiting_shop_spec_support import CALLER, CARD, FILES, TASK, TASK_GO, Shop, held_open

_RENAMED, _MEMBER = "change 1 (rename on work/job, name='Task')", "change 2 (rename_member on work/task, member='work/task/run', name='go')"


def _saved(shop: Shop, texts: dict[str, str], *files: str) -> None:
    """Save each of files as texts has it, as an editor does, and have the graph read them."""
    for file in files:
        (shop.project.root / file).write_bytes(texts[file].encode("utf-8"))
    shop.read_changed(*files)


def _edited() -> Shop:
    shop = Shop()
    shop.callers
    shop.renamed()
    shop.member_renamed()
    return shop


with description("files node tools edited, saved again from an editor") as self:
    with after.all:
        projects_closed()

    with context("with the text each had before both edits"):
        with before.all:
            self.shop = _edited()
            _saved(self.shop, FILES, CALLER, CARD)
            self.told = list(self.shop.told)

        with it("should tell the chat once, naming each edit and the files it is gone from"):
            expect(len(self.told)).to(equal(1))
            expect(self.told[0]).to(contain(_RENAMED, f"in {CARD}, {CALLER}" if CARD < CALLER else f"in {CALLER}, {CARD}", _MEMBER))

        with it("should leave the files as they were saved, and tell nothing more as they are read again"):
            _saved(self.shop, FILES, CALLER)
            expect(self.shop.project.texts).to(equal({**TASK_GO, CALLER: FILES[CALLER], CARD: FILES[CARD]}))
            expect(self.shop.told).to(equal(self.told))

    with context("of which the graph read one alone"):
        with before.all:
            self.shop = _edited()
            (self.shop.project.root / CARD).write_bytes(FILES[CARD].encode("utf-8"))
            _saved(self.shop, FILES, CALLER)

        with it("should name the edits gone from the other too, in the same message"):
            expect(len(self.shop.told)).to(equal(1))
            expect(self.shop.told[0]).to(contain(CALLER, CARD))

    with context("with the text between the two edits, in the other line endings"):
        with before.all:
            self.shop = _edited()
            _saved(self.shop, {CALLER: TASK[CALLER].replace("\n", "\r\n")}, CALLER)

        with it("should name the second alone"):
            expect(len(self.shop.told)).to(equal(1))
            expect(self.shop.told[0]).to(contain(_MEMBER))
            expect(self.shop.told[0]).not_to(contain(_RENAMED))

    with context("with the edits in them and words of their own"):
        with before.all:
            self.shop = _edited()
            _saved(self.shop, {CALLER: TASK_GO[CALLER].replace("second", "mine") + "\n\nX = 1\n"}, CALLER)

        with it("should tell nothing"):
            expect(self.shop.told).to(be_empty)

    with context("after the class was renamed back by its tool"):
        with before.all:
            self.shop = Shop()
            self.shop.callers
            self.shop.renamed()
            self.shop.renamed("Job", "work/task")
            _saved(self.shop, {CALLER: FILES[CALLER] + "\n\nX = 1\n"}, CALLER)

        with it("should tell nothing"):
            expect(self.shop.told).to(be_empty)

    with context("after the edit was discarded, which waited for another file"):
        with before.all:
            self.shop = Shop()
            self.shop.callers
            with held_open(self.shop, CARD):
                self.shop.renamed()
                self.shop.called("graph.discard", position=1)
            self.shop.told.clear()
            _saved(self.shop, {CALLER: FILES[CALLER] + "\n\nX = 1\n"}, CALLER)

        with it("should tell nothing"):
            expect(self.shop.project.texts).to(equal({**FILES, CALLER: FILES[CALLER] + "\n\nX = 1\n"}))
            expect(self.shop.told).to(be_empty)

    with context("which waited for another program as the edit was made, and were written since"):
        with before.all:
            self.shop = Shop()
            self.shop.callers
            with held_open(self.shop, CALLER):
                self.shop.renamed()
            self.shop.member_renamed()
            self.shop.told.clear()
            _saved(self.shop, FILES, CALLER)

        with it("should name both edits"):
            expect(len(self.shop.told)).to(equal(1))
            expect(self.shop.told[0]).to(contain(_RENAMED, _MEMBER))

    with context("before the next edit, which is then made on the old copy"):
        with before.all:
            self.shop = _edited()
            (self.shop.project.root / CALLER).write_bytes((FILES[CALLER] + "\n\nX = 1\n").encode("utf-8"))
            self.shop.called("ooad-class.new_member", file="work/job.py", read_path="work/task", declaration="stop(): None")
            self.shop.read_changed(CALLER)

        with it("should name the edits gone, and not the one just made"):
            expect(len(self.shop.told)).to(equal(1))
            expect(self.shop.told[0]).to(contain(_RENAMED, _MEMBER))
            expect(self.shop.told[0]).not_to(contain("change 3"))

    with context("that no screen showed since, and the next edit is of another file"):
        with before.all:
            self.shop = _edited()
            (self.shop.project.root / CALLER).write_bytes(FILES[CALLER].encode("utf-8"))
            self.shop.called("graph.synch")

        with it("should name the edits gone as a tool next changes or writes the graph's files"):
            expect(len(self.shop.told)).to(equal(1))
            expect(self.shop.told[0]).to(contain(_RENAMED, _MEMBER))

    with context("while no server ran"):
        with before.all:
            shop = _edited()
            (shop.project.root / CALLER).write_bytes(FILES[CALLER].encode("utf-8"))
            self.next = shop.next_server()
            self.after_it = self.next.next_server()

        with it("should tell the chat as the next server opens the graph, and nothing as the one after does"):
            expect((len(self.next.told), self.after_it.told)).to(equal((1, [])))
            expect(self.next.told[0]).to(contain(_RENAMED, _MEMBER))

# Issue 289: after one graph.batch added MemberPlace beside ClassMove in class_move.py, gave it members, and gave
# MemberLines two members in member_lines.py, then ooad-class.move_to took MemberPlace to member_place.py and the file
# left was saved without the lines the move left, the chat was told every change of the batch was gone from class_move.py.
_TWO_FILES = {**FILES, "work/clock.py": "class Clock:\n    def tick(self) -> None:\n        pass\n", CARD: FILES[CARD] + "\n## Clock\n\n------\n----\n+ tick(): None\n"}
_JOB = "work/job.py"


def _batch(shop: Shop, *edits: tuple[str, dict]) -> None:
    shop.called("graph.batch", edits=[{"tool": tool, "arguments": arguments} for tool, arguments in edits])


with description("a file one batch of node tools edited, with another file, saved again from an editor") as self:
    with after.all:
        projects_closed()

    with context("with the text it had before the batch"):
        with before.all:
            self.shop = Shop(EditedProject(_TWO_FILES))
            self.shop.callers
            _batch(self.shop, ("ooad-class.new_member", {"file": _JOB, "read_path": "work/job", "declaration": "stop(): None"}),
                   ("ooad-class.new_member", {"file": "work/clock.py", "read_path": "work/clock", "declaration": "wind(): None"}))
            _saved(self.shop, _TWO_FILES, _JOB)

        with it("should name only the change of the batch made on a node of that file"):
            expect(len(self.shop.told)).to(equal(1))
            expect(self.shop.told[0]).to(contain("stop(): None"))
            expect(self.shop.told[0]).not_to(contain("wind(): None"))

    with context("after a class the batch added there was moved to a file of its own by its tool"):
        with before.all:
            self.shop = Shop(EditedProject(_TWO_FILES))
            self.shop.callers
            _batch(self.shop, ("ooad-class.new_class_after", {"file": _JOB, "read_path": "work/job", "name": "Step", "description": "One step of a job."}),
                   ("ooad-class.new_member", {"file": _JOB, "read_path": "work/step", "declaration": "halt(): None"}))
            self.shop.called("ooad-class.move_to", file=_JOB, read_path="work/step", to="work/step.py")
            _saved(self.shop, {_JOB: FILES[_JOB] + "\n\nX = 1\n"}, _JOB)

        with it("should tell nothing, since the tool took the class out"):
            expect(self.shop.told).to(be_empty)
