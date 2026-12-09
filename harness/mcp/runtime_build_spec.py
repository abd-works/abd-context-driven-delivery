"""The markdown the person edited in the build a lane served, sorted for the build of a new commit: each file is kept
when the new commit left it as the served build's commit shipped it, and a clash when the new commit changed it too, so
a pin never writes the person's edit over the commit's change without saying so. The files are named by the blob each
commit holds for them, as git answers, so no repository is touched here; the heavy pin spec runs it on real builds."""
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.mcp.runtime_build import KeptEdits

# The global robot instructions, kept beside the robots' standing rules in the CDD a lane serves.
GLOBAL_BRIEF = "tools/prompt_queue/hooks/queue/global-robot-brief.md"
SERVED = Path("home/.cdd/runtime-served")


with description("the markdown the person edited in the build a lane served") as self:
    with context("with an edit to a file the new commit left as the served build's commit shipped it"):
        with before.each:
            self.edits = KeptEdits.from_blobs(["notes.md"], {"notes.md": "blob-a"}, {"notes.md": "blob-a"}, SERVED)

        with it("should keep the person's edit"):
            expect(self.edits.kept).to(equal(["notes.md"]))

        with it("should report no clash"):
            expect(self.edits.clash_report).to(equal(""))

    with context("with an edit to a file the new commit also changed"):
        with before.each:
            self.edits = KeptEdits.from_blobs(["notes.md"], {"notes.md": "blob-a"}, {"notes.md": "blob-b"}, SERVED)

        with it("should not keep the person's edit, so the build holds the commit's version"):
            expect(self.edits.kept).to(equal([]))

        with it("should name the file as a clash"):
            expect(self.edits.clashes).to(equal(["notes.md"]))

        with it("should report the clash and where the person's edit still is"):
            expect(self.edits.clash_report).to(contain("the new commit also changed notes.md", str(SERVED)))

    with context("with an edit to a file the new commit removed"):
        with before.each:
            self.edits = KeptEdits.from_blobs(["gone.md"], {"gone.md": "blob-a"}, {}, SERVED)

        with it("should keep nothing"):
            expect(self.edits.kept).to(equal([]))

        with it("should report no clash, since the commit holds no version of it"):
            expect(self.edits.clashes).to(equal([]))

    with context("with the person's edit to the global robot instructions"):
        with context("and a new commit that left them as they shipped"):
            with before.each:
                self.edits = KeptEdits.from_blobs([GLOBAL_BRIEF], {GLOBAL_BRIEF: "blob-a"}, {GLOBAL_BRIEF: "blob-a"}, SERVED)

            with it("should keep the person's global robot instructions"):
                expect(self.edits.kept).to(equal([GLOBAL_BRIEF]))

        with context("and a new commit that changed them too"):
            with before.each:
                self.edits = KeptEdits.from_blobs([GLOBAL_BRIEF], {GLOBAL_BRIEF: "blob-a"}, {GLOBAL_BRIEF: "blob-b"}, SERVED)

            with it("should report the global robot instructions as a clash"):
                expect(self.edits.clash_report).to(contain(f"the new commit also changed {GLOBAL_BRIEF}"))

    with context("with no edits"):
        with it("should keep nothing and report nothing"):
            edits = KeptEdits.from_blobs([], {}, {}, SERVED)
            expect((edits.kept, edits.clashes, edits.clash_report)).to(equal(([], [], "")))
