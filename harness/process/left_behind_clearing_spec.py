"""The steps a cdd server's start runs to remove what ended processes and older code left behind (*LeftBehindClearing*),
each answering the folders it removed with the bytes they held, so the start logs the space it freed (card
eb3ecfb2cd64: drive C: filled to 594 MB free and a graph save failed with Errno 28)."""

import shutil
from pathlib import Path

from expects import be_none, contain, equal, expect
from mamba import after, before, context, description, it

from harness.process.left_behind_clearing import ClearedSpace, ClearingRefused, LeftBehindClearing, RemovedFolder, folder_size
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _folder_holding(root: Path, name: str, sizes: list[int]) -> Path:
    folder = root / name
    (folder / "inner").mkdir(parents=True)
    for number, size in enumerate(sizes):
        (folder / ("inner" if number % 2 else ".") / f"file-{number}.bin").write_bytes(b"x" * size)
    return folder


def _removed_tree(folder: Path) -> bool:
    shutil.rmtree(folder)
    return True


with description("a folder left behind") as self:
    with before.each:
        self.root = Path(SPEC_FOLDERS.made(prefix="left-behind-spec-"))
        self.folder = _folder_holding(self.root, "cdd-graph-answers-1-abc", [100, 250, 50])

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be measured by the bytes of every file under it, its inner folders' too"):
        expect(folder_size(self.folder)).to(equal(400))

    with context("that is removed"):
        with it("should answer the folder with the bytes it held before its removal"):
            expect(RemovedFolder.removed(self.folder, _removed_tree)).to(equal(RemovedFolder(self.folder, 400)))

    with context("that stays, as a folder a running program holds does"):
        with it("should answer none"):
            expect(RemovedFolder.removed(self.folder, lambda folder: False)).to(be_none)


with description("the clearing of what ended processes left behind") as self:
    with before.each:
        self.clearing = LeftBehindClearing()
        self.graph_folders = [RemovedFolder(Path("cdd-graph-answers-7-a"), 3 * 1024 * 1024)]
        self.builds = [RemovedFolder(Path("runtime-83cb84d99e68"), 1024 * 1024 * 1024)]

    with context("with a step registered"):
        with before.each:
            self.clearing.clear_with(lambda: self.graph_folders)

        with it("should answer what the step removed, then what the start's own step removed"):
            expect(self.clearing.clear(lambda: self.builds).removed).to(equal((*self.graph_folders, *self.builds)))

        with it("should answer the bytes freed in all"):
            expect(self.clearing.clear(lambda: self.builds).freed).to(equal(1024 * 1024 * 1024 + 3 * 1024 * 1024))

        with it("should say in one line how much it freed and from how many folders"):
            expect(str(self.clearing.clear(lambda: self.builds))).to(contain("freed 1.0 GB by removing 2 folders"))

    with context("with the same step registered twice"):
        with it("should run it once"):
            step = lambda: self.graph_folders
            self.clearing.clear_with(step)
            self.clearing.clear_with(step)
            expect(len(self.clearing.clear().removed)).to(equal(1))

    with context("with a step that fails"):
        with before.each:
            def unreadable() -> list[RemovedFolder]:
                raise PermissionError("C:/Temp is not readable")

            self.clearing.clear_with(unreadable)
            self.cleared = self.clearing.clear(lambda: self.builds)

        with it("should still run the steps after it"):
            expect(self.cleared.removed).to(equal(tuple(self.builds)))

        with it("should name the failure in its line"):
            expect(str(self.cleared)).to(contain("could not clear: PermissionError: C:/Temp is not readable"))

    with context("with a step that cannot tell which of its folders are still used"):
        with it("should name why in its line"):
            def refused() -> list[RemovedFolder]:
                raise ClearingRefused("runtime.json does not read")

            self.clearing.clear_with(refused)
            expect(str(self.clearing.clear())).to(contain("could not clear: ClearingRefused: runtime.json does not read"))

    with context("with nothing left behind"):
        with it("should say it freed nothing"):
            expect(str(ClearedSpace((), ()))).to(contain("freed 0 bytes by removing 0 folders"))
