"""The files one edit of the domain writes, each kept as it was before the edit and put back when the edit fails
partway, in a folder of three files: a card's document, the code its class leaves and the code it goes to."""

import shutil
import threading
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.change_log import ChangeLog, ChangeSource, FidelityFormat, NodeChange
from harness.graph.files_of_edit import EditPartlyTakenBack, FilesOfEdit, edit_whole
from harness.graph.file_texts import FileChangedOutside, FileTexts
from harness.graph.refused_writes_spec_support import NoFilesWait, NothingTakenOut
from harness.graph.write_failures import EditWaitsInChangeLog
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_BEFORE = {"model.md": "# Model\n", "order.py": "class Order:\n    pass\n", "basket.py": "class Basket:\n    pass\n"}
_CODE = FidelityFormat("clean_engineering", "code", "python")


class _Files:
    """The three files, the texts the graph keeps of them, and which the graph read again."""

    def __init__(self) -> None:
        self.root = Path(SPEC_FOLDERS.made())
        self.paths = {name: self.root / name for name in _BEFORE}
        for name, text in _BEFORE.items():
            self.paths[name].write_text(text, encoding="utf-8", newline="\n")
        self.changed_by_hand: set[Path] = set()
        self.texts = FileTexts(as_read=lambda path: path not in self.changed_by_hand)
        self.read_again: list[str] = []
        self.graph = SimpleNamespace(file_texts=self.texts, changes=ChangeLog(None), files_waiting=NoFilesWait(), edits_taken_out=NothingTakenOut(), reads=SimpleNamespace(opened_by_names=False, refresh=lambda files, **_: self.read_again.extend(files)))
        self.together = FilesOfEdit(self.graph, list(self.paths.values()))

    def failing_edit(self, *then: object) -> Exception | None:
        """What an edit fails with that writes the document, takes the class's old file away, does each of then, and is
        refused its last write."""
        together = self.together
        try:
            with together.or_taken_back():
                self.texts.write(self.paths["model.md"], ["# Model moved\n"])
                self.texts.take_away(self.paths["order.py"])
                for each in then:
                    each()
                raise PermissionError(13, "the file is held open", "basket.py")
        except Exception as failure:  # noqa: BLE001 - the spec asks which failure it is
            return failure
        return None

    def by_hand(self, name: str, text: str) -> None:
        self.paths[name].write_text(text, encoding="utf-8", newline="\n")
        self.changed_by_hand.add(self.paths[name].resolve())

    def removed(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)

    @property
    def now(self) -> dict[str, str]:
        return {name: path.read_text(encoding="utf-8") if path.is_file() else "" for name, path in self.paths.items()}


def _appended(changes: ChangeLog, name: str) -> NodeChange:
    return changes.append(NodeChange("ooad.OoadClass", "orders/order", "model.md", "rename", {"name": name}, ChangeSource.UI, practice=_CODE.practice))


def _appended_by_another_thread(changes: ChangeLog, name: str) -> None:
    other = threading.Thread(target=_appended, args=(changes, name))
    other.start()
    other.join()


def _refusing(name: str, write: Callable[..., None]) -> Callable[..., None]:
    """write, but for the file called name, which the system refuses as one held open by another program."""

    def written(path: Path, lines: list[str]) -> None:
        if path.name == name:
            raise PermissionError(13, "the file is held open", name)
        write(path, lines)

    return written


with description("the files one edit writes together"):
    with context("with one the system refuses after the others were written"):
        with before.all:
            self.files = _Files()
            self.failure = self.files.failing_edit()

        with after.all:
            self.files.removed()

        with it("should put each file back, one the edit removed among them"):
            expect(self.files.now).to(equal(_BEFORE))

        with it("should raise what the edit failed with, the files read into the graph again"):
            expect((type(self.failure), self.files.read_again)).to(equal((PermissionError, [str(path) for path in self.files.paths.values()])))

    with context("with one a person changed after the edit wrote it, when the edit then fails"):
        with before.all:
            self.files = _Files()
            self.failure = self.files.failing_edit(lambda: self.files.paths["model.md"].write_text("# Model, as I want it\n", encoding="utf-8", newline="\n"))

        with after.all:
            self.files.removed()

        with it("should keep the person's text and put the other file back"):
            expect(self.files.now).to(equal({**_BEFORE, "model.md": "# Model, as I want it\n"}))

        with it("should name the file it left and what the edit failed with"):
            expect((type(self.failure), self.failure.files)).to(equal((EditPartlyTakenBack, [self.files.paths["model.md"]])))
            expect(str(self.failure)).to(contain("model.md", "the file is held open"))

    with context("with one changed by hand since the graph read it"):
        with it("should refuse the edit before it writes any"):
            files = _Files()
            files.by_hand("order.py", "class Order:\n    total: Money\n")
            expect(lambda: FilesOfEdit(files.graph, list(files.paths.values()))).to(raise_error(FileChangedOutside))
            files.removed()

    with context("with one the system refuses to have put back too"):
        with before.all:
            self.files = _Files()
            written_once = self.files.texts.write
            self.failure = self.files.failing_edit(lambda: setattr(self.files.texts, "write", _refusing("model.md", written_once)))

        with after.all:
            self.files.removed()

        with it("should put each other file back"):
            expect(self.files.now).to(equal({**_BEFORE, "model.md": "# Model moved\n"}))

        with it("should name the one left and what it holds"):
            expect(str(self.failure)).to(contain("model.md still holds what the edit wrote", "the file is held open"))

    with context("of several changes, with another chat's change logged between them, when the edit fails"):
        with before.all:
            self.files = _Files()
            changes = self.files.graph.changes
            _appended(changes, "before the edit")
            self.files.failing_edit(lambda: _appended(changes, "the edit's first"), lambda: _appended_by_another_thread(changes, "another chat's"), lambda: _appended(changes, "the edit's second"))
            changes.wrote(_CODE, 1)
            self.kept, self.waiting = changes.after(0), changes.waiting_for(_CODE)

        with after.all:
            self.files.removed()

        with it("should take its own changes out of the log alone"):
            expect([change.arguments["name"] for change in self.kept]).to(equal(["before the edit", "another chat's"]))

        with it("should leave the other chat's change waiting for a format that has not written it"):
            expect([change.arguments["name"] for change in self.waiting]).to(equal(["another chat's"]))

    with context("of an edit that waits in the log"):
        with before.all:
            self.files = _Files()
            with_edit = self.files.together
            self.logged = _appended(self.files.graph.changes, "logged by the edit")
            try:
                with with_edit.or_taken_back():
                    self.files.texts.write(self.files.paths["model.md"], ["# Model moved\n"])
                    raise EditWaitsInChangeLog("model.md changed by hand")
            except EditWaitsInChangeLog as waits:
                self.raised = waits

        with after.all:
            self.files.removed()

        with it("should put nothing back, nor take the change out of the log"):
            expect((self.files.now["model.md"], self.files.graph.changes.after(0))).to(equal(("# Model moved\n", [self.logged])))


class _LeftHalfway:
    """The edits left halfway as an edit starts, which settle no file and finished one from the change log, or none."""

    def __init__(self, finished_any: bool) -> None:
        self.finished_any = finished_any

    def settled(self) -> list[Path]:
        return []


def _made_after_left_halfway(finished_any: bool) -> list[str]:
    """What happens, in order, as an edit is made in a graph whose edits left halfway finished one from the log, or none."""
    files, happened = _Files(), []
    files.graph.replayed_from_log = lambda: happened.append("the replay wrote it")
    try:
        with patch("harness.graph.files_of_edit.EditsLeftHalfway", lambda graph: _LeftHalfway(finished_any)), edit_whole(files.graph):
            happened.append("the edit is made")
    finally:
        files.removed()
    return happened


with description("an edit made after the edits left halfway are settled"):
    with context("that finished one from the change log"):
        with it("should have the replay write it in every format before the edit is made"):
            expect(_made_after_left_halfway(True)).to(equal(["the replay wrote it", "the edit is made"]))

    with context("that finished none"):
        with it("should make the edit without a replay"):
            expect(_made_after_left_halfway(False)).to(equal(["the edit is made"]))
