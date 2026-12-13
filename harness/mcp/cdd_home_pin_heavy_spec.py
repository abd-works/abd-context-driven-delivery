"""A pin builds the commit into a folder of its own and swaps the lane to it only when every toolset there imports, in a
separate Python, from real code: this checkout's harness, copied into a throwaway repository. The lane's home is a
throwaway folder, and the server is a double that records a restart, so no real lane or server is touched."""
import json
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

_REPO = Path(__file__).resolve().parents[2]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.installation.cdd_code_examples import BROKEN_TOOLSET_MODULE, MISSING_MODULE, cdd_checkout, commit_all, write_broken_toolset
from harness.installation.toolset_import_check import ToolsetsDoNotImport
from harness.mcp.cdd_home import CddHome
from harness.mcp.mcp_daemon import ServedCheckout
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The global robot instructions, kept in the .cdd folder of the CDD a lane serves.
GLOBAL_BRIEF = Path(".cdd") / "global-robot-brief.md"


def served_checkout(home: CddHome, checkout: Path) -> SimpleNamespace:
    """The checkout served through a server double that counts its restarts."""
    daemon = SimpleNamespace(home=home, restarts=[])
    daemon.restart = lambda: daemon.restarts.append(home.source) or "restarted"
    daemon.status = lambda running: running
    return SimpleNamespace(served=ServedCheckout(daemon, checkout), daemon=daemon)


with description("a lane pinned to a commit") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="pin-"))
        self.checkout = cdd_checkout(self.root / "checkout")
        self.home = CddHome(self.root / ".cdd")
        self.lane = served_checkout(self.home, self.checkout)
        self.answer = self.lane.served.pin()
        self.good_commit = json.loads(self.home.runtime_record.read_text(encoding="utf-8"))["commit"]
        self.record = self.home.runtime_record.read_text(encoding="utf-8")

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should serve the commit from a build of its own"):
        expect(self.home.source).to(equal(self.home.folder / f"runtime-{self.good_commit[:12]}"))

    with it("should hold the commit's code in that build"):
        expect((self.home.source / "harness" / "mcp" / "mcp_server.py").is_file()).to(equal(True))

    with it("should restart the server onto it"):
        expect(self.lane.daemon.restarts).to(equal([self.home.source]))

    with it("should name the commit it pinned"):
        expect(self.answer).to(contain(f"pinned {self.good_commit[:12]}"))

    with it("should publish the chat bar naming the commit it was published from"):
        published = json.loads((self.home.marketplace.plugin("cdd-board").folder / "install.json").read_text(encoding="utf-8"))
        expect(published["commit"]).to(equal(self.good_commit))

    with context("with a later commit holding a toolset that does not import"):
        with before.all:
            write_broken_toolset(self.checkout)
            self.broken_commit = commit_all(self.checkout, "a toolset whose module was never committed")
            try:
                self.lane.served.pin()
                self.refusal = None
            except ToolsetsDoNotImport as refusal:
                self.refusal = refusal

        with it("should refuse the pin, naming the toolset's module and its error"):
            expect(str(self.refusal)).to(contain(BROKEN_TOOLSET_MODULE, "ModuleNotFoundError", MISSING_MODULE))

        with it("should leave the lane's runtime record as it was"):
            expect(self.home.runtime_record.read_text(encoding="utf-8")).to(equal(self.record))

        with it("should leave the lane serving the build it served"):
            expect((self.home.source, self.home.source.is_dir())).to(equal((self.home.folder / f"runtime-{self.good_commit[:12]}", True)))

        with it("should leave no build of the refused commit"):
            expect(sorted(path.name for path in self.home.folder.glob(f"runtime-{self.broken_commit[:12]}*"))).to(equal([]))

        with it("should not restart the server"):
            expect(len(self.lane.daemon.restarts)).to(equal(1))

    with context("with the missing module written in the working copy but not committed"):
        with before.all:
            (self.checkout / "harness" / "never_committed.py").write_text("class Missing:\n    pass\n", encoding="utf-8")

        with it("should still refuse the pin, since the pin builds the commit"):
            expect(lambda: self.lane.served.pin()).to(raise_error(ToolsetsDoNotImport))

        with it("should serve the working copy from disk, where the toolset now imports"):
            # The fix makes the working copy import, so the disk serve goes through; the commit still holds the break.
            expect(self.lane.served.serve_on_disk()).to(equal("restarted"))

    with context("with the missing module committed and an uncommitted change beside it"):
        with before.all:
            (self.checkout / "harness" / "broken" / "__init__.py").unlink()
            commit_all(self.checkout, "the missing module")
            (self.checkout / "harness" / "broken" / "__init__.py").write_text("", encoding="utf-8")
            self.answer = self.lane.served.pin()

        with it("should pin the commit, saying which uncommitted change it left out"):
            expect(self.answer).to(contain("left out the uncommitted changes to harness/broken/__init__.py"))

        with it("should build the commit without the uncommitted change"):
            expect((self.home.source / "harness" / "broken" / "__init__.py").exists()).to(equal(False))


with description("a lane serving a checkout from disk") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="disk-"))
        self.checkout = cdd_checkout(self.root / "checkout")
        self.home = CddHome(self.root / ".cdd")
        self.lane = served_checkout(self.home, self.checkout)
        self.lane.served.serve_on_disk()
        self.record = self.home.runtime_record.read_text(encoding="utf-8")
        write_broken_toolset(self.checkout)

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with it("should refuse to serve it again while a toolset there does not import"):
        expect(lambda: self.lane.served.serve_on_disk()).to(raise_error(ToolsetsDoNotImport))

    with it("should leave the lane's runtime record as it was"):
        expect(self.home.runtime_record.read_text(encoding="utf-8")).to(equal(self.record))


# Cards 2df588b44564, 44e3d7e6edc9 and aa5384c28abc: the global robot instructions live in the CDD the lane serves, so an
# install keeps the person's edit to them, and to any markdown file of the served build, unless told to replace them, and
# never writes an edit over a change the new commit made to the same file.
with description("a lane pinned to a commit, with markdown the person edited in the build it serves") as self:
    with before.all:
        self.root = Path(SPEC_FOLDERS.made(prefix="edits-"))
        self.checkout = cdd_checkout(self.root / "checkout")
        self.shipped_brief = (_REPO / GLOBAL_BRIEF).read_text(encoding="utf-8")
        (self.checkout / GLOBAL_BRIEF).parent.mkdir(parents=True, exist_ok=True)
        (self.checkout / GLOBAL_BRIEF).write_text(self.shipped_brief, encoding="utf-8")
        (self.checkout / "instructions.md").write_text("as CDD ships them\n", encoding="utf-8")
        (self.checkout / "helper.py").write_text("SHIPPED = True\n", encoding="utf-8")
        (self.checkout / "untouched.md").write_text("as CDD ships it\n", encoding="utf-8")
        commit_all(self.checkout, "the global robot instructions and other instructions")
        self.home = CddHome(self.root / ".cdd")
        self.lane = served_checkout(self.home, self.checkout)
        self.lane.served.pin()

    with after.all:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with the person's edit to the global robot instructions and a later commit that left them alone"):
        with before.all:
            (self.home.source / GLOBAL_BRIEF).write_text("the person's own global instructions\n", encoding="utf-8")
            (self.checkout / "later.md").write_text("a later change\n", encoding="utf-8")
            commit_all(self.checkout, "a later change")
            self.answer = self.lane.served.update()

        with it("should keep the person's global robot instructions in the build of the later commit"):
            expect((self.home.source / GLOBAL_BRIEF).read_text(encoding="utf-8")).to(equal("the person's own global instructions\n"))

        with it("should report no clash"):
            expect(self.answer).not_to(contain("also changed"))

        with context("brought up to date again, told to replace edited instructions"):
            with before.all:
                (self.checkout / "latest.md").write_text("the latest change\n", encoding="utf-8")
                commit_all(self.checkout, "the latest change")
                self.lane.served.update(keeps_edits=False)

            with it("should hold the global robot instructions as the commit ships them"):
                expect((self.home.source / GLOBAL_BRIEF).read_text(encoding="utf-8")).to(equal(self.shipped_brief))

    with context("with the person's edit to instructions a later commit changed too"):
        with before.all:
            self.served_before = self.home.source
            (self.served_before / "instructions.md").write_text("as the person edited them\n", encoding="utf-8")
            (self.checkout / "instructions.md").write_text("as the next commit ships them\n", encoding="utf-8")
            commit_all(self.checkout, "instructions changed by CDD")
            self.answer = self.lane.served.pin()

        with it("should hold the instructions as the new commit ships them"):
            expect((self.home.source / "instructions.md").read_text(encoding="utf-8")).to(equal("as the next commit ships them\n"))

        with it("should report the clash in the pin's answer, which the install prints"):
            expect(self.answer).to(contain("the new commit also changed instructions.md"))

        with it("should leave the person's edit in the build served before"):
            expect((self.served_before / "instructions.md").read_text(encoding="utf-8")).to(equal("as the person edited them\n"))

    # Card 703a6e508e51: only markdown is carried, a file the person left alone is the new commit's, and a clash met by
    # an update, the way an install brings a lane up to date, reaches the answer the install prints.
    with context("with the person's edits to code and to instructions a later commit changed too, brought up to date"):
        with before.all:
            self.served_before = self.home.source
            (self.served_before / "helper.py").write_text("EDITED = True\n", encoding="utf-8")
            (self.served_before / "instructions.md").write_text("edited again by the person\n", encoding="utf-8")
            (self.checkout / "instructions.md").write_text("as the commit after that ships them\n", encoding="utf-8")
            (self.checkout / "untouched.md").write_text("as the later commit ships it\n", encoding="utf-8")
            commit_all(self.checkout, "instructions and untouched notes changed by CDD")
            self.answer = self.lane.served.update()

        with it("should hold the code as the commit ships it, never the person's edit to it"):
            expect((self.home.source / "helper.py").read_text(encoding="utf-8")).to(equal("SHIPPED = True\n"))

        with it("should hold a file the person left alone as the new commit ships it"):
            expect((self.home.source / "untouched.md").read_text(encoding="utf-8")).to(equal("as the later commit ships it\n"))

        with it("should name the commit it pinned, then the clash, in the update's answer, which the install prints"):
            expect(self.answer).to(contain("pinned ", "the new commit also changed instructions.md", str(self.served_before)))
