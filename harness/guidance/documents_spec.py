"""The document a call names, read from the files at the paths it names."""
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, description, it

from harness.guidance.documents import load_document
from space.session.spec_support.spec_folders import SPEC_FOLDERS


with description("a document named by a folder") as self:
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.folder = Path(SPEC_FOLDERS.made())
        (self.folder / "story.md").write_bytes(b"# Story\n")
        (self.folder / "map.png").write_bytes(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR")

    with after.each:
        made = getattr(self, "made", None)
        if made is not None:
            made.remove()

    with it("should hold the text of each document in the folder"):
        expect(load_document(paths=[str(self.folder)])).to(contain("# Story"))

    with it("should leave out an image the folder holds beside them"):
        expect(load_document(paths=[str(self.folder)])).to(equal("# Story\n"))
