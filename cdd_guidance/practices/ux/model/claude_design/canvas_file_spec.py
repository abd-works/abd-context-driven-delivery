"""A file of a story canvas version, written by the render (``CanvasFile``): staged beside its place and swapped in
through its extended-length path, so a git diff mapping the page, or a path too long for a plain one, never stops the
write with ``OSError [Errno 22] Invalid argument``, and a write the system still refuses says which file in plain words
(card 684bf0955500, server.log 15191)."""

import shutil
import sys
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

_REPO = Path(__file__).resolve().parents[5]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from cdd_guidance.practices.ux.model.claude_design.canvas_file import CanvasFile, CanvasFileNotWritten  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402


with description("a file of a story canvas version") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="canvas-file-"))
        self.page = self.folder / "project" / "screens" / "work-in-a-session-1.dc.html"

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("written as text"):
        with before.each:
            CanvasFile(self.page).write_text("<x-dc></x-dc>\n")

        with it("should hold the text in a folder made for it"):
            expect(self.page.read_text(encoding="utf-8")).to(equal("<x-dc></x-dc>\n"))

        with it("should leave nothing beside it"):
            expect([path.name for path in self.page.parent.iterdir()]).to(equal(["work-in-a-session-1.dc.html"]))

    with context("copied from another file"):
        with before.each:
            self.source = self.folder / "shot.png"
            self.source.write_bytes(b"\x89PNG\r\n")
            CanvasFile(self.folder / "project" / "shots" / "shot.png").copy_from(self.source)

        with it("should hold the other file's bytes"):
            expect((self.folder / "project" / "shots" / "shot.png").read_bytes()).to(equal(b"\x89PNG\r\n"))

    with context("whose path is too long for a plain Windows path"):
        with before.each:
            self.page = self.folder.joinpath(*["a-folder-of-the-story-canvas"] * 9, "work-in-a-session-1.dc.html")
            CanvasFile(self.page).write_text("<x-dc></x-dc>\n")

        with it("should still be written"):
            expect(CanvasFile(self.page).reached().read_text(encoding="utf-8")).to(equal("<x-dc></x-dc>\n"))

    with context("that the system refuses to write"):
        with before.each:
            (self.folder / "project").write_text("a file where the version's folder should be", encoding="utf-8")

        with it("should say in plain words which file it could not write and why"):
            expect(lambda: CanvasFile(self.page).write_text("<x-dc></x-dc>\n")).to(raise_error(
                CanvasFileNotWritten, contain(f"The story canvas could not write {self.page}:")))
