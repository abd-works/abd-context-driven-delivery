"""The whole path of a file others may be saving at that moment."""

from collections.abc import Callable
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import before, context, description, it

from harness.process.whole_path import whole_path, whole_paths_kept
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_TAKEN_AWAY = Path("\\\\?\\C:\\$Extend\\$Deleted\\00240000002753DF026B3EF2")


def _met_by_saves(file: Path, answers: list[Path]) -> Callable[[Path], Path]:
    """``Path.resolve`` as Windows answers it for file while saves replace it: each of answers once, then the right one."""
    as_resolved, left = Path.resolve, list(answers)
    return lambda path, strict=False: left.pop(0) if left and path == file else as_resolved(path, strict)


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
            with patch.object(Path, "resolve", _met_by_saves(self.file, [_TAKEN_AWAY])):
                expect(whole_path(self.file)).to(equal(self.file))

        with it("should name the file in its plain form"):
            with patch.object(Path, "resolve", _met_by_saves(self.file, [Path(f"\\\\?\\{self.file}")])):
                expect(whole_path(self.file)).to(equal(self.file))

    with context("saved again at every try"):
        with it("should name the file below its folder"):
            with patch.object(Path, "resolve", _met_by_saves(self.file, [_TAKEN_AWAY] * 50)):
                expect(whole_path(self.file)).to(equal(self.file))

    # Card 0bcd3fe6578c: one list of a session's files asked for the whole path of 302 files 18,677 times.
    with context("asked for twice while one answer keeps them"):
        with before.each:
            self.asked = []
            as_resolved = Path.resolve
            with patch.object(Path, "resolve", lambda path, strict=False: self.asked.append(path) or as_resolved(path, strict)):
                with whole_paths_kept():
                    self.kept = [whole_path(self.file), whole_path(self.file)]
                self.asked_inside = len(self.asked)
                whole_path(self.file)

        with it("should be the same, asked of the disk once"):
            expect((self.kept, self.asked_inside)).to(equal(([self.file, self.file], 1)))

        with it("should be asked of the disk again after that answer"):
            expect(len(self.asked)).to(equal(2))

    with context("asked for by an answer that knows it already"):
        with it("should be the one it knows, with the disk not asked"):
            with patch.object(Path, "resolve", side_effect=AssertionError("the disk was asked")), whole_paths_kept({str(self.file): self.file}):
                expect(whole_path(self.file)).to(equal(self.file))
