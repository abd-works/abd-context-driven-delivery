"""A file a person changed on the words a node tool then edits: the person's words stay in it, the edit waits, and the
chat is told once."""

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import FILES, MAP, ONE_BOOK, OTHER_STORY, SCENARIOS, STORY, Shop
from harness.graph.write_failures import FailedWrite, HandEdit, WriteFailuresTold
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class _Told(WriteFailuresTold):
    def __init__(self) -> None:
        self.said: list[str] = []

    def failed(self, failure: FailedWrite) -> None:
        self.said.append(failure.said)

    def hand_edit(self, edit: HandEdit) -> None:
        self.said.append(edit.said)


class ChangedByHand:
    """The Bookshop after warm, an edit that writes file; was, words of file, changed to now by hand; an edit of the same
    words; and two calls of graph.synch."""

    def __init__(self, file: str, warm: tuple, was: str, now: str, edit: tuple) -> None:
        self.shop = Shop(FILES)
        self._made(file, warm)
        self.shop.graph.failures_told = told = _Told()
        path = self.shop.root / file
        path.write_text(self.shop.text(file).replace(was, now), encoding="utf-8")
        self.saved = self.shop.text(file)
        self.answer = self._made(file, edit)
        self.waiting = [len(self.shop.call("graph.synch")["waiting"]) for _ in range(2)]
        self.left, self.told = self.shop.text(file), told.said

    def _made(self, file: str, edit: tuple) -> dict:
        tool, path, arguments = edit
        return self.shop.answer(tool, file=file, read_path=path, **arguments)


def _kept(changed: ChangedByHand, file: str) -> None:
    expect(changed.left).to(equal(changed.saved))
    expect(changed.answer["files_waiting"]).to(contain(contain(f"{file} is not written yet: it was changed outside this session, where the edit wrote too")))
    expect(changed.waiting).to(equal([1, 1]))
    expect(len(changed.told)).to(equal(1))


with description("a file a person changed on the words a node tool then edits") as self:
    with before.all:
        self.made = SPEC_FOLDERS.since()

    with after.all:
        self.made.remove()

    with context("a story map, after an edit of it"):
        with before.all:
            self.changed = ChangedByHand(MAP, ("story.edit_description", STORY, {"description": "The first story."}), "Change Quantity", "Change Their Quantity", ("story.rename", OTHER_STORY, {"name": "Change Copies"}))

        with it("should keep the person's words, through each synch, and tell the chat once"):
            _kept(self.changed, MAP)

    with context("a scenarios file, after an edit of it"):
        with before.all:
            self.changed = ChangedByHand(SCENARIOS, ("step.rename", f"{ONE_BOOK}/step-2", {"name": "the Customer adds a Book"}), "the Cart total is 5", "the Cart total is five", ("step.rename", f"{ONE_BOOK}/step-3", {"name": "the Cart holds it"}))

        with it("should keep the person's words, through each synch, and tell the chat once"):
            _kept(self.changed, SCENARIOS)
