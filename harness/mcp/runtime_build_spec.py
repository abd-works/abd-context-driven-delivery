"""The markdown the person edited in the build a lane served, sorted for the build of a new commit: each file is kept
when the new commit left it as the served build's commit shipped it, and a clash when the new commit changed it too, so
a pin never writes the person's edit over the commit's change without saying so. The files are named by the blob each
commit holds for them, as git answers, so no repository is touched here; the heavy pin spec runs it on real builds."""
import shutil
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.mcp.runtime_build import KeptEdits
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The global robot instructions, kept in the .cdd folder of the CDD a lane serves.
GLOBAL_BRIEF = ".cdd/global-robot-brief.md"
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


# Card 703a6e508e51: what git answers for the edited build is read here, as RuntimeBuild.keep_edits_from hands it on, and
# the kept files are copied, so the parsing and the copying are proven without running git.
with description("the markdown the person edited, read from what git answers") as self:
    with context("with git's diff naming each edited file, a path with spaces among them, each ended by a NUL"):
        with before.each:
            diff = "notes.md\0sub dir/a b.md\0gone.md\0"
            before_tree = "\x00".join(["100644 blob aaa\tnotes.md", "100644 blob bbb\tsub dir/a b.md", "100644 blob ccc\tgone.md", ""])
            now_tree = "\x00".join(["100644 blob aaa\tnotes.md", "100644 blob ddd\tsub dir/a b.md", ""])
            self.edits = KeptEdits.from_git(diff, before_tree, now_tree, SERVED)

        with it("should keep each file the new commit holds as the served build's commit shipped it"):
            expect(self.edits.kept).to(equal(["notes.md"]))

        with it("should name each file the new commit changed too, its path read whole, spaces and all"):
            expect(self.edits.clashes).to(equal(["sub dir/a b.md"]))

    with context("with git's diff naming nothing"):
        with it("should keep nothing and report nothing"):
            edits = KeptEdits.from_git("", "", "", SERVED)
            expect((edits.kept, edits.clashes)).to(equal(([], [])))

    with context("copied into the build of the new commit"):
        with before.each:
            self.root = Path(SPEC_FOLDERS.made())
            self.served = self.root / "served"
            self.build = self.root / "build"
            for folder, text in ((self.served, "as the person edited it\n"), (self.build, "as the commit ships it\n")):
                (folder / "sub dir").mkdir(parents=True)
                (folder / "notes.md").write_text(text, encoding="utf-8")
                (folder / "sub dir" / "a b.md").write_text(text, encoding="utf-8")
            KeptEdits(["notes.md"], ["sub dir/a b.md"], self.served).copy_into(self.build)

        with after.each:
            shutil.rmtree(self.root, ignore_errors=True)

        with it("should carry each kept file's edit into the build"):
            expect((self.build / "notes.md").read_text(encoding="utf-8")).to(equal("as the person edited it\n"))

        with it("should leave each clashing file as the commit ships it"):
            expect((self.build / "sub dir" / "a b.md").read_text(encoding="utf-8")).to(equal("as the commit ships it\n"))
