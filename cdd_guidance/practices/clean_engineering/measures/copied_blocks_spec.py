"""The blocks of code a file repeats from another file, measured again after a refresh: each file's lines of code are
kept by its modification time and size, so a measure after one file changed reads that file alone (card 2f5349326f11)."""

import os
import shutil
import tempfile
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.measures import copied_blocks
from cdd_guidance.practices.clean_engineering.measures.copied_blocks import CopiedBlocks

_BLOCK = "".join(f"total_{index} = price_{index} * quantity_{index} + tax_{index} - discount_{index}\n" for index in range(6))


class _CountedReads:
    """Count each read of a file's text while it is open."""

    def __enter__(self):
        self.read: list[str] = []
        self._read_text = Path.read_text
        counted = self.read

        def read_text(path, *args, **kwargs):
            counted.append(path.name)
            return self._read_text(path, *args, **kwargs)

        Path.read_text = read_text
        return self

    def __exit__(self, *raised):
        Path.read_text = self._read_text


def _blocks(folder: Path) -> tuple[list, list[str]]:
    files = {name: folder / name for name in ("cart.py", "till.py")}
    with _CountedReads() as counted:
        blocks = CopiedBlocks(files).of("cart.py")
    return blocks, counted.read


with description("the copied blocks of a set of code files"):
    with before.each:
        copied_blocks.KEPT_LINES.forget()
        self.folder = Path(tempfile.mkdtemp())
        (self.folder / "cart.py").write_text(_BLOCK, encoding="utf-8")
        (self.folder / "till.py").write_text(_BLOCK, encoding="utf-8")
        self.first, _read = _blocks(self.folder)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should find the block one file repeats from the other"):
        expect([block.said for block in self.first]).to(equal(["cart.py lines 1-6, also in till.py lines 1-6"]))

    with context("measured again with every file as it was"):
        with it("should read no file again"):
            expect(_blocks(self.folder)[1]).to(equal([]))

    with context("measured again after one file changed"):
        with before.each:
            till = self.folder / "till.py"
            till.write_text("print('open')\n", encoding="utf-8")
            later = till.stat().st_mtime + 1
            os.utime(till, (later, later))
            self.blocks, self.read = _blocks(self.folder)

        with it("should read that file alone"):
            expect(self.read).to(equal(["till.py"]))

        with it("should find no block the file no longer repeats"):
            expect(self.blocks).to(equal([]))
