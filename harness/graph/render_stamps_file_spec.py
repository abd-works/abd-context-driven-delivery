"""The stamps of the drawings the graph wrote, kept on disk beside its Change Log: what the next cdd server, or another
running at the same time, knows of them (card 335eeb2ad3ed)."""

import shutil
from pathlib import Path

from expects import be_false, be_true, contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.graph import render_stamps_file
from harness.graph.render_stamps import RenderedBy, RenderStamps, RenderStampsUnreadable
from harness.graph.render_stamps_file import RENDER_STAMPS_FILE_NAME
from harness.guidance.practice_formats import DrawnPart
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# A clock a full second after any file's time, so no stamp a spec takes is unsure.
_LATE = lambda: 2**62  # noqa: E731
_PARTS = [DrawnPart("shop", "Shop")]
_BY = RenderedBy("ux", "mockup")


def _server(root: Path) -> RenderStamps:
    """The stamps of a cdd server on the project at root, as it starts."""
    return RenderStamps(clock=_LATE, kept_in=lambda: root / ".sessions" / "main")


with description("the stamps of a project's drawings, kept on disk"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made()) / "shop"
        self.root.mkdir()
        self.drawing = self.root / "map.drawio"
        self.file = self.root / ".sessions" / "main" / RENDER_STAMPS_FILE_NAME
        self.first = _server(self.root)
        self.first.write(self.drawing, "drawn once", _BY)
        self.first.keep_parts(self.drawing, _PARTS)

    with after.each:
        shutil.rmtree(self.root.parent, ignore_errors=True)

    with context("with another cdd server started in the place of the first"):
        with before.each:
            self.next = _server(self.root)

        with it("should say whose render the drawing is"):
            expect(self.next.rendered_by("ux")).to(equal({self.drawing.resolve(): "mockup"}))

        with it("should know the parts the drawing draws, so the next edit draws only what it changes"):
            expect(self.next.draws(self.drawing, "drawn once", _PARTS)).to(be_true)

        with it("should find no hand edit in the drawing as it was left"):
            expect(self.next.changed_by_hand(self.drawing)).to(be_false)

        with it("should find the hand edit of a drawing changed since"):
            self.drawing.write_text("drawn by hand", encoding="utf-8")
            expect(self.next.changed_by_hand(self.drawing)).to(be_true)

        with it("should take the first server's last drawing for no hand edit, made once the second had read the stamps"):
            self.next.changed_by_hand(self.drawing)
            self.first.write(self.drawing, "drawn by the first as it ends")
            expect(self.next.changed_by_hand(self.drawing)).to(be_false)

        with it("should take the second server's drawing for no hand edit in the first"):
            self.next.write(self.drawing, "drawn by the second")
            expect(self.first.changed_by_hand(self.drawing)).to(be_false)

    with context("of a drawing deleted, then taken as it is by a synch"):
        with it("should keep no stamp of it for the next server"):
            self.drawing.unlink()
            self.first.taken_as_they_are()
            expect(_server(self.root).kept()).to(equal({}))

    with context("whose checkout is moved to another folder, its session's folder with it"):
        with it("should stand for the drawing where it is now"):
            moved = self.root.parent / "moved"
            shutil.copytree(self.root, moved)
            (moved / "map.drawio").write_text("drawn by hand", encoding="utf-8")
            expect(_server(moved).changed_by_hand(moved / "map.drawio")).to(be_true)

    with context("with a line another server has not finished writing"):
        with it("should read it once it is whole"):
            line = self.file.read_bytes().splitlines(keepends=True)[-1].replace(b"map.drawio", b"plan.drawio")
            server = _server(self.root)
            with open(self.file, "ab") as kept:
                kept.write(line[:20])
            before_whole = list(server.kept())
            with open(self.file, "ab") as kept:
                kept.write(line[20:])
            expect((before_whole, list(server.kept()))).to(equal(([self.drawing.resolve()], [self.drawing.resolve(), (self.root / "plan.drawio").resolve()])))

    with context("with a line its server was stopped before it finished"):
        with before.each:
            with open(self.file, "ab") as kept:
                kept.write(self.file.read_bytes().splitlines()[-1][:20])

        with it("should keep each stamp taken since, and those before it"):
            plan = self.root / "plan.drawio"
            _server(self.root).write(plan, "drawn after")
            expect(list(_server(self.root).kept())).to(equal([self.drawing.resolve(), plan.resolve()]))

    with context("with a line that is no stamp"):
        with it("should refuse, naming the file and the line"):
            with open(self.file, "ab") as kept:
                kept.write(b'{"drawing": "map.drawio"}\n')
            expect(lambda: _server(self.root).kept()).to(raise_error(RenderStampsUnreadable, contain(RENDER_STAMPS_FILE_NAME, '{"drawing": "map.drawio"}')))

    with context("grown past the size it is written again over"):
        with before.each:
            self.kept_size = render_stamps_file._WRITTEN_AGAIN_OVER
            render_stamps_file._WRITTEN_AGAIN_OVER = 100
            self.next = _server(self.root)
            self.kept = self.next.kept()

        with after.each:
            render_stamps_file._WRITTEN_AGAIN_OVER = self.kept_size

        with it("should hold the last stamp of each drawing alone"):
            expect((len(self.file.read_bytes().splitlines()), _server(self.root).kept())).to(equal((1, self.kept)))

        with it("should still be read by the server that wrote it before"):
            self.next.write(self.drawing, "drawn by the second")
            expect(self.first.changed_by_hand(self.drawing)).to(be_false)
