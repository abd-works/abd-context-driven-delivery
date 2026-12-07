"""The text of each file the graph's nodes are written in, kept once: read the first time it is asked for, read again
alone when another hand changed it, and refused a write that would undo that change."""

import os
import shutil
import tempfile
from pathlib import Path

from expects import equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph.file_texts import FileChangedOutside, FileTexts


def _touch_later(path: Path, text: str) -> None:
    """Write text to path with a modification time later than it had, as another editor's save leaves it."""
    stamp = os.stat(path).st_mtime_ns
    path.write_bytes(text.encode("utf-8"))
    os.utime(path, ns=(stamp + 1_000_000_000, stamp + 1_000_000_000))


with description("the text a graph keeps of a file its nodes are written in"):
    with before.each:
        self.root = Path(tempfile.mkdtemp())
        self.file = self.root / "map.md"
        self.file.write_bytes(b"# Map\r\n\r\n## One\r\n")
        self.texts = FileTexts()

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should be the file's lines, each with its line ending"):
        expect(self.texts.of(self.file)).to(equal(["# Map\r\n", "\r\n", "## One\r\n"]))

    with it("should give a new line the file's line ending"):
        expect(self.texts.new_line(self.file)).to(equal("\r\n"))

    with it("should hold no lines of a file that is not there"):
        expect(self.texts.of(self.root / "missing.md")).to(equal([]))

    with context("that is written"):
        with before.each:
            self.texts.of(self.file)
            self.texts.write(self.file, ["# Map\r\n", "\r\n", "## Two\r\n"])

        with it("should write the lines as the file, endings kept"):
            expect(self.file.read_bytes()).to(equal(b"# Map\r\n\r\n## Two\r\n"))

        with it("should keep what it wrote as the file's text"):
            expect(self.texts.of(self.file)).to(equal(["# Map\r\n", "\r\n", "## Two\r\n"]))

    with context("that another hand changes after it was kept"):
        with before.each:
            self.texts.of(self.file)
            _touch_later(self.file, "# Map\n\n## Changed\n")

        with it("should read the file again when asked for"):
            expect(self.texts.of(self.file)).to(equal(["# Map\n", "\n", "## Changed\n"]))

        with it("should refuse a write of lines edited from the old text, naming the file"):
            expect(lambda: self.texts.write(self.file, ["# Map\n"])).to(raise_error(FileChangedOutside, f"{self.file.resolve()} changed since it was read; read it again before writing it"))

        with it("should leave the other hand's change in the file"):
            try:
                self.texts.write(self.file, ["# Map\n"])
            except FileChangedOutside:
                pass
            expect(self.file.read_text(encoding="utf-8")).to(equal("# Map\n\n## Changed\n"))
