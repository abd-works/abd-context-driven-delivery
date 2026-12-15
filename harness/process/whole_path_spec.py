"""The whole path of a file others may be saving at that moment."""

from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import before, context, description, it

from harness.process import whole_path as whole_path_module
from harness.process.whole_path import whole_path
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_TAKEN_AWAY = Path("\\\\?\\C:\\$Extend\\$Deleted\\00240000002753DF026B3EF2")


@contextmanager
def _met_by_saves(file: Path, answers: list[Path], named: str | None = None) -> Iterator[None]:
    """Windows naming file while saves replace it: ``final_path`` answers named, and ``Path.resolve`` as Windows answers it for file while saves replace it: each of answers once, then the right one."""
    as_resolved, left = Path.resolve, list(answers)
    answered = lambda path, strict=False: left.pop(0) if left and path == file else as_resolved(path, strict)  # noqa: E731
    with patch.object(whole_path_module, "final_path", lambda path: named), patch.object(Path, "resolve", answered):
        yield


with description("the whole path of a file") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made()).resolve()
        self.file = self.folder / "cart.py"
        self.file.write_text("class Cart: ...\n", encoding="utf-8")

    with it("should be the one it has from the drive"):
        expect(whole_path(self.folder / "orders" / ".." / "cart.py")).to(equal(self.file))

    with it("should be given for a file that is not there"):
        expect(whole_path(self.folder / "till.py")).to(equal(self.folder / "till.py"))

    with context("asked for the moment a save takes the file away that was there"):
        with it("should name the file, not where Windows put the one taken away"):
            with _met_by_saves(self.file, [_TAKEN_AWAY]):
                expect(whole_path(self.file)).to(equal(self.file))

        with it("should name the file, when the one call that names it answers the one taken away"):
            with _met_by_saves(self.file, [], named=str(_TAKEN_AWAY)):
                expect(whole_path(self.file)).to(equal(self.file))

        with it("should name the file in its plain form"):
            with _met_by_saves(self.file, [Path(f"\\\\?\\{self.file}")]):
                expect(whole_path(self.file)).to(equal(self.file))

    with context("saved again at every try"):
        with it("should name the file below its folder"):
            with _met_by_saves(self.file, [_TAKEN_AWAY] * 50):
                expect(whole_path(self.file)).to(equal(self.file))
