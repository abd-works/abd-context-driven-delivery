"""The blocks of code a file repeats from another file, found for one measure and kept no longer: each run of five lines
is indexed by one hash, every file is read for the measure and dropped, and once the measure is taken nothing of any
file is held, where an index kept between measures held about 95 MB of the cdd server for as long as it ran
(card e2a4ea8ed09c)."""

import gc
import os
import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.practices.clean_engineering.measures.copied_blocks import CodeLine, CopiedBlocks
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_BLOCK = "".join(f"total_{index} = price_{index} * quantity_{index} + tax_{index} - discount_{index}\n" for index in range(6))


def _blocks(folder: Path, names: tuple[str, ...] = ("cart.py", "till.py")) -> list[str]:
    return [block.said for block in CopiedBlocks({name: folder / name for name in names}).of("cart.py")]


def _lines_held() -> int:
    """How many lines of code any object of the process still holds."""
    gc.collect()
    return sum(1 for each in gc.get_objects() if isinstance(each, CodeLine))


with description("the copied blocks of a set of code files"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        (self.folder / "cart.py").write_text(_BLOCK, encoding="utf-8")
        (self.folder / "till.py").write_text(_BLOCK, encoding="utf-8")
        self.first = _blocks(self.folder)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should find the block one file repeats from the other"):
        expect(self.first).to(equal(["cart.py lines 1-6, also in till.py lines 1-6"]))

    with it("should hold no line of either file once the measure is taken"):
        expect(_lines_held()).to(equal(0))

    with context("measured again after one file changed"):
        with before.each:
            till = self.folder / "till.py"
            till.write_text("print('open')\n", encoding="utf-8")
            later = till.stat().st_mtime + 1
            os.utime(till, (later, later))

        with it("should find no block the file no longer repeats"):
            expect(_blocks(self.folder)).to(equal([]))

    # Seed: the block in a third file too, which comes first in the files' order, so it is the copy each block names.
    with context("with a third file holding the block, first in the files' order"):
        with before.each:
            (self.folder / "basket.py").write_text(_BLOCK, encoding="utf-8")

        with it("should name the copy in the first file"):
            expect(_blocks(self.folder, ("basket.py", "cart.py", "till.py"))).to(equal(["cart.py lines 1-6, also in basket.py lines 1-6"]))
