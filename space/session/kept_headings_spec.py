"""The headings of idea files kept with their files' stamps, read again once a file changed or while it is racy."""

import os
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from space.session.idea_file import KeptHeadings
from space.session.settled_stamps import RACY_NANOSECONDS
from space.session.spec_support.spec_folders import SPEC_FOLDERS


class ReadCounter:
    """Reads a file's first line as its heading, counting each read."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.reads = 0

    def __call__(self) -> str:
        self.reads += 1
        return self.path.read_text(encoding="utf-8").splitlines()[0]


def _written(folder: Path, name: str, heading: str, mtime: int) -> Path:
    path = folder / name
    path.write_text(heading + "\n", encoding="utf-8")
    os.utime(path, ns=(mtime, mtime))
    return path


SETTLED = 1_000_000_000_000
NOW = SETTLED + 10 * RACY_NANOSECONDS

with description("the kept headings of idea files") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made(prefix="kept-headings-"))
        self.kept = KeptHeadings(clock=lambda: NOW)

    with after.each:
        for file in self.folder.iterdir():
            file.unlink()
        self.folder.rmdir()
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with context("asked twice for a file settled long before"):
        with before.each:
            path = _written(self.folder, "a.md", "# One", SETTLED)
            self.read = ReadCounter(path)
            self.kept.of(path, self.read)
            self.answer = self.kept.of(path, self.read)

        with it("should answer the heading"):
            expect(self.answer).to(equal("# One"))

        with it("should read the file once"):
            expect(self.read.reads).to(equal(1))

    with context("whose file is rewritten after its heading was kept"):
        with it("should read the new heading when the size changed"):
            path = _written(self.folder, "a.md", "# One", SETTLED)
            self.kept.of(path, ReadCounter(path))
            _written(self.folder, "a.md", "# One and more", SETTLED)
            expect(self.kept.of(path, ReadCounter(path))).to(equal("# One and more"))

        with it("should read the new heading when only the modification time changed"):
            path = _written(self.folder, "a.md", "# One", SETTLED)
            self.kept.of(path, ReadCounter(path))
            _written(self.folder, "a.md", "# Two", SETTLED + RACY_NANOSECONDS)
            expect(self.kept.of(path, ReadCounter(path))).to(equal("# Two"))

    with context("whose file changed within the racy window of the read"):
        with before.each:
            path = _written(self.folder, "a.md", "# One", SETTLED)
            self.kept = KeptHeadings(clock=lambda: SETTLED + RACY_NANOSECONDS // 2)
            self.read = ReadCounter(path)
            self.kept.of(path, self.read)
            self.kept.of(path, self.read)

        with it("should read the file again on each ask"):
            expect(self.read.reads).to(equal(2))

    with context("asked for more files than it keeps"):
        with before.each:
            self.paths = [_written(self.folder, f"{name}.md", f"# {name}", SETTLED) for name in "abc"]
            self.kept._KEPT_FILES = 2
            for path in self.paths:
                self.kept.of(path, ReadCounter(path))
            self.read = ReadCounter(self.paths[0])
            self.kept.of(self.paths[0], self.read)

        with it("should let go of what it kept, so read the first file again"):
            expect(self.read.reads).to(equal(1))

    with context("asked for a file that is not there"):
        with it("should answer an empty heading"):
            expect(self.kept.of(self.folder / "missing.md", lambda: "# x")).to(equal(""))

    with context("asked for a file the disk refuses to stat"):
        with it("should answer an empty heading, as the board did before"):
            class Refused:
                def stat(self):
                    raise PermissionError("denied")

            expect(self.kept.of(Refused(), lambda: "# x")).to(equal(""))
