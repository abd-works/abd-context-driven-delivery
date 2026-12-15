"""The files one edit of the domain writes, each kept as it was before the edit and put back when the edit fails
partway, in a folder of three files: a card's document, the code its class leaves and the code it goes to."""

import shutil
from pathlib import Path
from types import SimpleNamespace

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from cdd_guidance.practices.ddd.model.files_written_together import EditPartlyPutBack, FilesWrittenTogether
from harness.graph.file_texts import FileChangedOutside, FileTexts
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_BEFORE = {"model.md": "# Model\n", "order.py": "class Order:\n    pass\n", "basket.py": "class Basket:\n    pass\n"}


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
        self.graph = SimpleNamespace(file_texts=self.texts, reads=SimpleNamespace(refresh=lambda files, **_: self.read_again.extend(files)))
        self.together = FilesWrittenTogether(self.graph, list(self.paths.values()))

    def failing_edit(self, *then: object) -> Exception | None:
        """What an edit fails with that writes the document, takes the class's old file away, does each of then, and is
        refused its last write."""
        together = self.together
        try:
            with together.or_put_back():
                self.texts.write(self.paths["model.md"], ["# Model moved\n"])
                self.paths["order.py"].unlink()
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
            expect((type(self.failure), self.failure.files)).to(equal((EditPartlyPutBack, [self.files.paths["model.md"]])))
            expect(str(self.failure)).to(contain("model.md", "the file is held open"))

    with context("with one changed by hand since the graph read it"):
        with it("should refuse the edit before it writes any"):
            files = _Files()
            files.by_hand("order.py", "class Order:\n    total: Money\n")
            expect(lambda: FilesWrittenTogether(files.graph, list(files.paths.values()))).to(raise_error(FileChangedOutside))
            files.removed()
