"""SessionFiles - the files a session's calls name, read from its project and refused when they are not there."""

import json
import os
import stat
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from expects import contain, equal, expect, raise_error

import cdd_guidance.practices  # noqa: F401 - registers the practices a session's file manager reads its roots from
from harness.installation.context_config import ContextConfig
from harness.agent_tools.agent_tools import AgentToolSet, ToolsetReference
from space.repo.mock_repo import MockGit
from space.session import Session, Sessions
from space.session.area_files import AreaFiles
from space.session.session import SessionNotFoundError
from space.session.files.file_manager import FileChangedSinceReadError, FileEntry, PathOutsideRootsError, SessionRecordWriteRefused, VersionControlPathRefused
from space.session.files.file_deletion import ReadOnlyDeleteRefused
from harness.git.git import Git
from space.session.files.working_copy_files import WorkingCopyFiles
from space.session.files.session_files import NamedPathNotFoundError, PathOutsideAreasError, RootDeleteRefused
from space.session.session_filter import SessionFilter
from space.session.spec_support.attempts import attempted, raised
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.guidance_presses import choose

# Seed: the report the debug skill writes in a session's folder, named as it names it.
DEBUG_REPORT = "debug/debug-20261116T225500.md"
# Seed: a later report, for an example that saves beside the first in the same session's folder.
LATER_DEBUG_REPORT = "debug/debug-20261116T225600.md"
DEBUG_TEXT = "# debug" + chr(10)
# Seed: an examples module a story test imports its fixtures from.
EXAMPLES_TEXT = "LISTED = []" + chr(10)
# Seed: a cart module as read, as someone else changed it on disk, and as an agent saves it.
CART_TEXT = "class Cart:" + chr(10) + "    items = []" + chr(10)
CHANGED_CART_TEXT = "class Cart:" + chr(10) + "    CHANGED_ON_DISK = True" + chr(10)
SAVED_CART_TEXT = "class Cart:" + chr(10) + "    pass" + chr(10)


def _working_in(project: Path, root: Path) -> Session:
    """A session of project that works in root, a folder of the project."""
    session = Sessions(project).named("main")
    session.workpath = root
    return session


def _cart_project() -> ThrowawayProject:
    """checkout-flow's project holding src/cart.py as read."""
    project = ThrowawayProject()
    (project.root / ".sessions" / "checkout-flow").mkdir(parents=True)
    (project.root / ".sessions" / "checkout-flow" / "session.json").write_text(json.dumps({"name": "checkout-flow"}), encoding="utf-8")
    (project.root / "src").mkdir()
    (project.root / "src" / "cart.py").write_text(CART_TEXT, encoding="utf-8")
    return project


def _reading(project: ThrowawayProject):
    """The session's read_file of src/cart.py in project."""
    tool = ToolsetReference.of(Session).made().tools["read_file"]
    return lambda: tool.invoke({"session": "checkout-flow", "path": "src/cart.py"}, project=project.root)


class _CartWriting:
    """checkout-flow's project holding src/cart.py, with the session's read_file of it and its write_file of the saved
    cart text."""

    def __init__(self) -> None:
        self.project = _cart_project()
        self.cart = self.project.root / "src" / "cart.py"
        self.read = _reading(self.project)
        self._tool = ToolsetReference.of(Session).made().tools["write_file"]

    def write(self, path: str, version: str):
        return self._tool.invoke({"session": "checkout-flow", "path": path, "text": SAVED_CART_TEXT, "version": version}, project=self.project.root)

    def attempt(self, path: str, version: str):
        """The write, run once now: a callable that raises again what it raised, for raise_error to read."""
        return raised(attempted(lambda: self.write(path, version)))


with description("SessionFiles") as self:
    # The first session a process reads loads what every session uses; one read here, so no example pays for it.
    with before.all:
        _reading(_cart_project())()
        OPEN_PROJECTS.close_all()

        # The examples only name paths, and the two contexts that write make their own folders, so one project serves them all.
        self.tmp = SPEC_FOLDERS.temporary()
        self.project = Path(self.tmp.name).resolve()
        (self.project / "board" / ".context").mkdir(parents=True)
        (self.project / "board" / ".context" / "story-map.md").write_text("# map\n", encoding="utf-8")
        (self.project / "notes.md").write_text("notes\n", encoding="utf-8")
        self.files = _working_in(self.project, self.project / "board").session_files

    with after.all:
        self.tmp.cleanup()

    with context("that is named a path from the project's root"):
        with it("should answer the path in the project"):
            expect(self.files.existing("notes.md")).to(equal(self.project / "notes.md"))

    with context("that is named an absolute path"):
        with it("should answer that path"):
            expect(self.files.existing(str(self.project / "notes.md"))).to(equal(self.project / "notes.md"))

    with context("that is named a path that is not there"):
        with it("should refuse it, naming the path and the project it was read from"):
            expect(lambda: self.files.existing("missing.md")).to(raise_error(NamedPathNotFoundError, f"nothing at missing.md, read from {self.project}; name paths from the project's root, or absolute"))

    with context("that is asked for a path from the session's root"):
        with it("should write a path under the root from that root"):
            expect(self.files.from_root("board/.context/story-map.md")).to(equal(".context/story-map.md"))

        with it("should refuse a path in the project outside the root, naming the root"):
            expect(lambda: self.files.from_root("notes.md")).to(
                raise_error(NamedPathNotFoundError, f"nothing under the session's root {self.project / 'board'} at notes.md, read from {self.project}; name paths from the project's root, or absolute")
            )

        with it("should refuse a path that is not there"):
            expect(lambda: self.files.from_root("board/missing.md")).to(raise_error(NamedPathNotFoundError))

    with context("that writes into the session's record folder, kept outside the folder it works in"):
        # A ticket's session works in its worktree, while its record folder is in the main checkout's .sessions.
        with before.all:
            self.main_checkout = SPEC_FOLDERS.temporary()
            self.session_folder = Path(self.main_checkout.name).resolve() / ".sessions" / "checkout-flow"
            session = _working_in(self.project, self.project / "board")
            session.record_folder = self.session_folder
            self.files = session.session_files

        with after.all:
            self.main_checkout.cleanup()

        with it("should save the file in the session's record folder"):
            self.files.write(str(self.session_folder / DEBUG_REPORT), DEBUG_TEXT)
            expect((self.session_folder / DEBUG_REPORT).read_text(encoding="utf-8")).to(equal(DEBUG_TEXT))

        with it("should still refuse a file outside the session's folders and its roots"):
            outside = self.session_folder.parent / "other-session" / DEBUG_REPORT
            expect(lambda: self.files.write(str(outside), DEBUG_TEXT)).to(raise_error(PathOutsideRootsError))


    with context("of a ticket that works in a worktree beside the main checkout, which holds the session"):
        # Seen live 2026-11-17: the Files app opened a scenario whose example is declared in an examples module of the
        # worktree, outside the session's roots, and its range was refused.
        with before.all:
            self.worktree_folder = SPEC_FOLDERS.temporary()
            self.worktree = Path(self.worktree_folder.name).resolve()
            (self.worktree / "board").mkdir()
            (self.worktree / "space").mkdir()
            (self.worktree / "space" / "examples.py").write_text(EXAMPLES_TEXT, encoding="utf-8")
            # The repository and its worktree held in memory: a ticket's worktree is one git lists, never a folder its
            # record names alone, which can be another repository's checkout.
            held = MockGit(self.project)
            held.make_clone()
            held.add_worktree("board-ticket", self.worktree)
            session = Sessions(self.project).create("board-ticket")
            session.record.update(lambda fields: setattr(fields, "worktree", str(self.worktree)), "worktree")
            session.placed().workpath = self.worktree / "board"
            self.examples_read = session.session_files.read(str(self.worktree / "space" / "examples.py")).text

        with after.all:
            self.worktree_folder.cleanup()

        with it("should read a file anywhere in the worktree, such as an examples module outside its roots"):
            expect(self.examples_read).to(equal(EXAMPLES_TEXT))


with description("session.write_file") as self:
    # A refused write changes nothing, and a saved one writes a file no other example reads, so one project serves them all.
    with before.all:
        self.project = ThrowawayProject()
        self.folder = self.project.root / ".sessions" / "checkout-flow"
        self.folder.mkdir(parents=True)
        (self.folder / "session.json").write_text(json.dumps({"name": "checkout-flow"}), encoding="utf-8")
        self.tool = ToolsetReference.of(Session).made().tools["write_file"]
        # The first write a process makes loads what every write uses; one write here, so no example pays for it.
        self.tool.invoke({"session": "checkout-flow", "path": "notes.md", "text": DEBUG_TEXT}, project=self.project.root)

    with after.all:
        OPEN_PROJECTS.close_all()

    with context("that names the session by its name, as sessions.switch names it"):
        with it("should save the file in that session's folder"):
            self.tool.invoke({"session": "checkout-flow", "path": str(self.folder / DEBUG_REPORT), "text": DEBUG_TEXT}, project=self.project.root)
            expect((self.folder / DEBUG_REPORT).read_text(encoding="utf-8")).to(equal(DEBUG_TEXT))

    with context("that names its session.json"):
        with it("should save the file in that session's folder"):
            self.tool.invoke({"session": ".sessions/checkout-flow/session.json", "path": str(self.folder / LATER_DEBUG_REPORT), "text": DEBUG_TEXT}, project=self.project.root)
            expect((self.folder / LATER_DEBUG_REPORT).read_text(encoding="utf-8")).to(equal(DEBUG_TEXT))

    with context("that names a session the project does not have"):
        with it("should refuse rather than write into another session"):
            write = lambda: self.tool.invoke({"session": "no-such-ticket", "path": DEBUG_REPORT, "text": DEBUG_TEXT}, project=self.project.root)
            expect(write).to(raise_error(SessionNotFoundError))

    # The person's answer (2026-11-22): the session's record has one writer, the held update, so a write aimed at the
    # session's own session.json is refused whatever way its path is spelt.
    with context("that is aimed at the session's own session.json"):
        with before.all:
            self.record = self.folder / "session.json"
            self.before = self.record.read_text(encoding="utf-8")
            self.write = lambda path: self.tool.invoke({"session": "checkout-flow", "path": path, "text": "{}"}, project=self.project.root)

        with it("should refuse its path from the project, saying to change the record with the session's tools"):
            expect(lambda: self.write(".sessions/checkout-flow/session.json")).to(
                raise_error(SessionRecordWriteRefused, contain("session.json", "the session's tools"))
            )

        with it("should refuse its absolute path"):
            expect(lambda: self.write(str(self.record))).to(raise_error(SessionRecordWriteRefused))

        with it("should refuse its path in another case, where the file system reads that as the same file"):
            # On a file system that tells case apart, such as a cloud session's, that path is another file and is saved.
            same_file = (self.folder.parent / "Checkout-Flow" / "SESSION.JSON").is_file()
            write = lambda: self.write(".sessions/Checkout-Flow/SESSION.JSON")
            expect(write).to(raise_error(SessionRecordWriteRefused)) if same_file else write()
            expect(self.record.read_text(encoding="utf-8")).to(equal(self.before))

        with it("should refuse its path opened with ./"):
            expect(lambda: self.write("./.sessions/checkout-flow/session.json")).to(raise_error(SessionRecordWriteRefused))

        with it("should refuse its path through a parent folder and back"):
            expect(lambda: self.write(".sessions/checkout-flow/debug/../session.json")).to(raise_error(SessionRecordWriteRefused))

        with it("should refuse its path written with backslashes"):
            expect(lambda: self.write(chr(92).join((".sessions", "checkout-flow", "session.json")))).to(raise_error(SessionRecordWriteRefused))

        with it("should leave the record as it was"):
            try:
                self.write(".sessions/checkout-flow/session.json")
            except SessionRecordWriteRefused:
                pass
            expect(self.record.read_text(encoding="utf-8")).to(equal(self.before))

        with it("should still read the record"):
            read = ToolsetReference.of(Session).made().tools["read_file"]
            answered = read.invoke({"session": "checkout-flow", "path": ".sessions/checkout-flow/session.json"}, project=self.project.root)
            expect(answered.text).to(equal(self.before))

    with context("that is aimed at another file named session.json, which is not the session's record"):
        with it("should save it"):
            self.tool.invoke({"session": "checkout-flow", "path": ".sessions/checkout-flow/debug/session.json", "text": "{}"}, project=self.project.root)
            expect((self.folder / "debug" / "session.json").read_text(encoding="utf-8")).to(equal("{}"))


class _KeptListing:
    """A working copy's listing as WORKING_COPY_FILES keeps it: the same list on every search until files change."""

    def __init__(self, names: list[str]) -> None:
        self._names = names
        self._listed = list(names)

    def tracked_under(self, folder: Path) -> list[str]:
        return self._listed

    def changed(self) -> None:
        self._listed = list(self._names)


with description("the files under a session's root, as the Files app lists them in a clone") as self:
    with before.each:
        self.tmp = SPEC_FOLDERS.temporary()
        self.project = Path(self.tmp.name).resolve()
        (self.project / "src").mkdir()
        (self.project / "src" / "cart.py").write_text(CART_TEXT, encoding="utf-8")
        (self.project / "src" / "till.py").write_text(CART_TEXT, encoding="utf-8")
        MockGit(self.project).make_clone()
        self.files = _working_in(self.project, self.project).session_files
        self.listing = _KeptListing(["src/cart.py", "src/till.py"])
        self.files._listing = self.listing
        self.listed = lambda: [entry.path for entry in self.files.under_root()]
        self.first = self.listed()
        (self.project / "src" / "till.py").unlink()

    with after.each:
        self.tmp.cleanup()

    with context("that is asked again while the working copy's listing is kept"):
        with it("should answer the files it found the first time, without looking at each on the disk again"):
            expect(self.listed()).to(equal(self.first))

    with context("that is asked again once files changed"):
        with it("should look at the disk again"):
            self.listing.changed()
            expect(self.listed()).to(equal(["src/cart.py"]))

    with context("that is asked for every file in its roots"):
        with it("should answer them from the same look at the disk"):
            expect([entry.path for entry in self.files.in_roots()]).to(equal(self.first))

    # Card 0bcd3fe6578c: the real path of every one of 8,093 files was asked of the disk to see which the branch
    # changed, over a second of each list the File Explorer waited for.
    with context("whose branch changed one of them"):
        with before.each:
            changed = {(self.project / "src" / "cart.py").resolve()}
            self.files.branch_changes.files = lambda: changed
            self.resolved = []
            resolve = Path.resolve
            with patch.object(Path, "resolve", lambda path, *args: self.resolved.append(path.name) or resolve(path, *args)):
                self.entries = self.files.under_root()

        with it("should say the branch changed that file alone"):
            expect([(entry.path, entry.is_changed) for entry in self.entries]).to(equal([("src/cart.py", True), ("src/till.py", False)]))

        with it("should ask the disk for the real path of none of its files"):
            expect([name for name in self.resolved if name in ("cart.py", "till.py")]).to(equal([]))


class _HoldsCode:
    """Fake: what one fidelity writes in a session, which holds every .py file it is asked about, noting each ask."""

    def __init__(self, slug: str) -> None:
        self.fidelity = SimpleNamespace(slug=slug)
        self.roots = [Path("src")]
        self.asked: list[list[str]] = []
        self.written = self

    def held_among(self, files: list[Path]) -> list[Path]:
        self.asked.append([file.name for file in files])
        return [file for file in files if file.suffix == ".py"]


class _Graph:
    """Fake: a session's graph, with the counts that say it or a render's places changed."""

    def __init__(self) -> None:
        self.build, self.render_stamps, self.manifest = SimpleNamespace(revision=1), SimpleNamespace(revision=1), _Graph.Manifest()

    class Manifest:
        """Fake: the files a graph has read."""


class _AreasReadIntoGraph:
    """Fake: a session's filter, whose areas' files are read into graph as they are asked for."""

    def __init__(self, graph: _Graph) -> None:
        self._graph = graph

    @property
    def area_files(self) -> AreaFiles:
        self._graph.build.revision = 2
        return AreaFiles.whole()


# Card 0bcd3fe6578c: every fidelity was asked about every file again for each list, seconds over 8,000 files.
with description("the files each fidelity of a session holds") as self:
    with before.each:
        self.tmp = SPEC_FOLDERS.temporary()
        self.project = Path(self.tmp.name).resolve()
        (self.project / "cart.py").write_text(CART_TEXT, encoding="utf-8")
        (self.project / "till.py").write_text(CART_TEXT, encoding="utf-8")
        self.code, self.model = _HoldsCode("code"), _HoldsCode("model")
        self.graph = _Graph()
        self.practices = {
            key: SimpleNamespace(enabled=True, fidelities=[fidelity])
            for key, fidelity in (("clean_engineering", self.code), ("ddd", self.model))
        }
        session = _working_in(self.project, self.project)
        self.files = session.session_files
        self.files._session = SimpleNamespace(
            practices=SimpleNamespace(every=list(self.practices.values())), work_root=self.project, record=session.record, repo=session.repo,
            session_graph=SimpleNamespace(node_counter=lambda: 1, graph=self.graph),
        )
        self.held(), self.held()
        self.every_file = ["cart.py", "till.py"]

    with after.each:
        self.tmp.cleanup()

    def held(self) -> dict[str, list[str]]:
        files = self.files.files_at(self.project)
        return {slug: sorted(file.name for file in own) for slug, own in self.files._held_by_fidelity(files).items()}

    with it("should be told by its fidelity"):
        expect(self.held()).to(equal({"code": ["cart.py", "till.py"], "model": ["cart.py", "till.py"]}))

    with it("should be worked out once while nothing changes"):
        expect(self.code.asked).to(equal([self.every_file]))

    with it("should be worked out for a file added, and for no other"):
        (self.project / "order.py").write_text(CART_TEXT, encoding="utf-8")
        expect((self.held()["code"], self.code.asked[1:])).to(equal((["cart.py", "order.py", "till.py"], [["order.py"]])))

    with it("should be worked out again for a file changed on the disk, and for no other"):
        (self.project / "cart.py").write_text(CHANGED_CART_TEXT, encoding="utf-8")
        expect((self.held()["code"], self.code.asked[1:])).to(equal((self.every_file, [["cart.py"]])))

    with it("should leave out a file deleted from the disk"):
        (self.project / "cart.py").unlink()
        expect(self.held()["code"]).to(equal(["till.py"]))

    # The first list of a server asked the fidelities before the areas' files were read, so the second worked them out again.
    with it("should be worked out once for a list whose areas' files the graph reads, and not again for the next"):
        self.files._by_fidelity = None
        self.files._session.filter = _AreasReadIntoGraph(self.graph)
        for _list in range(2):
            self.files.listed_by(SimpleNamespace(of_root=lambda entry: entry), [FileEntry("cart.py", True), FileEntry("till.py", True)])
        expect(self.code.asked[1:]).to(equal([self.every_file]))

    with it("should leave out a practice once it is switched off"):
        self.practices["ddd"].enabled = False
        expect(list(self.held())).to(equal(["code"]))

    # Show Only Chosen Practices And Patterns In Every Open UI, "Every practice turned off lists no file of a practice":
    # a file none of the practices on held was listed as a file of no practice, so every file was listed once none was on.
    with it("should ask every practice once every practice is switched off, so a file of one is not taken for a file of none"):
        for practice in self.practices.values():
            practice.enabled = False
        expect(list(self.held())).to(equal(["code", "model"]))

    with it("should be worked out again once a fidelity writes in another folder"):
        self.code.roots = [Path("app")]
        self.held()
        expect(self.code.asked[1:]).to(equal([self.every_file]))

    with it("should be worked out again once the graph holds something else"):
        self.graph.build.revision = 2
        self.held()
        expect(self.code.asked[1:]).to(equal([self.every_file]))

    with it("should be worked out again once the graph has read other files"):
        self.graph.manifest = _Graph.Manifest()
        self.held()
        expect(self.code.asked[1:]).to(equal([self.every_file]))

    with it("should be worked out again once a render wrote a file"):
        self.graph.render_stamps.revision = 2
        self.held()
        expect(self.code.asked[1:]).to(equal([self.every_file]))

    with it("should be worked out again once the graph is made anew"):
        self.files._session.session_graph.graph = _Graph()
        self.held()
        expect(self.code.asked[1:]).to(equal([self.every_file]))


# The person's answer (2026-11-23, pixel-05): the repository's .git folder holds git's own record, its config and the
# hooks git runs on the next commit, so no file call reads or writes inside it.
with description("session.read_file and session.write_file, on a path inside the repository's .git folder") as self:
    with before.each:
        self.project = ThrowawayProject()
        (self.project.root / ".sessions" / "checkout-flow").mkdir(parents=True)
        (self.project.root / ".sessions" / "checkout-flow" / "session.json").write_text(json.dumps({"name": "checkout-flow"}), encoding="utf-8")
        (self.project.root / ".git").mkdir(exist_ok=True)
        (self.project.root / ".git" / "config").write_text("[core]" + chr(10), encoding="utf-8")
        tools = ToolsetReference.of(Session).made().tools
        self.read = lambda path: tools["read_file"].invoke({"session": "checkout-flow", "path": path}, project=self.project.root)
        self.write = lambda path: tools["write_file"].invoke({"session": "checkout-flow", "path": path, "text": "x"}, project=self.project.root)

    with after.each:
        OPEN_PROJECTS.close_all()

    with it("should refuse to read .git/config, naming the path"):
        expect(lambda: self.read(".git/config")).to(raise_error(VersionControlPathRefused, contain(".git/config", "git's own")))

    with it("should refuse to write a hook git would run on the next commit"):
        expect(lambda: self.write(".git/hooks/pre-commit")).to(raise_error(VersionControlPathRefused, contain(".git/hooks/pre-commit")))

    with it("should write nothing there"):
        try:
            self.write(".git/hooks/pre-commit")
        except VersionControlPathRefused:
            pass
        expect((self.project.root / ".git" / "hooks" / "pre-commit").exists()).to(equal(False))

    with it("should refuse the path written with a .git folder deeper down, such as a nested repository's"):
        expect(lambda: self.write("vendor/lib/.git/config")).to(raise_error(VersionControlPathRefused))

    with it("should refuse the path in another case, which Windows reads as the same folder"):
        expect(lambda: self.read(".GIT/config")).to(raise_error(VersionControlPathRefused))

    with it("should still save a file whose name only starts with .git, such as .gitignore"):
        self.write(".gitignore")
        expect((self.project.root / ".gitignore").read_text(encoding="utf-8")).to(equal("x"))


# The person's answer (2026-11-23, pixel-06): read_file answers the version of the file it read, and write_file takes it
# back; a file changed on disk since then is refused, so a change someone else made is never written over unseen.
with description("session.write_file, on a file that read_file read") as self:
    # The first read_file a process makes loads what every read uses; one read here, so no example pays for it. Each
    # context then reads, changes and writes once in its own project, and its examples read what that answered.
    with before.all:
        _reading(_cart_project())()
        OPEN_PROJECTS.close_all()

    with after.all:
        OPEN_PROJECTS.close_all()

    with context("that is as it was read"):
        with before.all:
            cart = _CartWriting()
            self.saved = cart.write("src/cart.py", cart.read().version)
            self.text = cart.cart.read_text(encoding="utf-8")
            self.read_now = cart.read().version

        with it("should save the text"):
            expect(self.text).to(equal(SAVED_CART_TEXT))

        with it("should answer the version of the file as saved, which a read now answers too"):
            expect(self.saved.version).to(equal(self.read_now))

    with context("that changed on disk since it was read"):
        with before.all:
            cart = _CartWriting()
            version = cart.read().version
            cart.cart.write_text(CHANGED_CART_TEXT, encoding="utf-8")
            self.refused = cart.attempt("src/cart.py", version)
            self.text = cart.cart.read_text(encoding="utf-8")

        with it("should refuse the write, saying the file changed since it was read"):
            expect(self.refused).to(raise_error(FileChangedSinceReadError, contain("src/cart.py", "changed on disk since it was read")))

        with it("should keep the change made on disk"):
            expect(self.text).to(equal(CHANGED_CART_TEXT))

    with context("that is on disk, written with no version, as by a caller that never read it"):
        with before.all:
            self.refused = _CartWriting().attempt("src/cart.py", "")

        with it("should refuse the write"):
            expect(self.refused).to(raise_error(FileChangedSinceReadError))

    with context("that was deleted since it was read"):
        with before.all:
            cart = _CartWriting()
            version = cart.read().version
            cart.cart.unlink()
            self.refused = cart.attempt("src/cart.py", version)

        with it("should refuse the write"):
            expect(self.refused).to(raise_error(FileChangedSinceReadError))

    with context("that is not there yet, written with no version"):
        with before.all:
            cart = _CartWriting()
            cart.write("src/checkout.py", "")
            self.text = (cart.project.root / "src" / "checkout.py").read_text(encoding="utf-8")

        with it("should save the new file"):
            expect(self.text).to(equal(SAVED_CART_TEXT))

    with context("that a read answered as not there, written with that read's version"):
        with before.all:
            cart = _CartWriting()
            read = ToolsetReference.of(Session).made().tools["read_file"]
            missing = read.invoke({"session": "checkout-flow", "path": "src/checkout.py"}, project=cart.project.root)
            cart.write("src/checkout.py", missing.version)
            self.saved = (cart.project.root / "src" / "checkout.py").is_file()

        with it("should save the new file"):
            expect(self.saved).to(equal(True))


# The person's answer (2026-11-26): the Files app's file menu deletes a file or a folder, after a confirmation the page
# asks; what may be deleted is the session's rule: only what lies under its roots, never a root itself, never its own
# session.json or a folder holding it, and nothing inside a .git folder.
class _DeletingProject:
    """checkout-flow's project for one delete: its session.json, src/cart.py and the folder src/drafts of two notes, and
    the session's delete_file tool. A delete reads the session's roots and then refreshes its graph, so each context
    makes one project and asks its delete once, in its before.all, and its examples read what the delete answered,
    raised or left."""

    def __init__(self) -> None:
        self.project = ThrowawayProject()
        self.root = self.project.root
        self.folder = self.root / ".sessions" / "checkout-flow"
        self.folder.mkdir(parents=True)
        (self.folder / "session.json").write_text(json.dumps({"name": "checkout-flow"}), encoding="utf-8")
        self.cart = self.root / "src" / "cart.py"
        self.cart.parent.mkdir(parents=True)
        self.cart.write_text(CART_TEXT, encoding="utf-8")
        self.drafts = self.root / "src" / "drafts"
        self.drafts.mkdir()
        (self.drafts / "one.md").write_text("one", encoding="utf-8")
        (self.drafts / "two.md").write_text("two", encoding="utf-8")
        self._tool = ToolsetReference.of(Session).made().tools["delete_file"]

    def delete(self, path: str):
        return self._tool.invoke({"session": "checkout-flow", "path": path}, project=self.root)

    def attempt(self, path: str) -> Exception | str:
        """What the delete of path answers, or the error it raises."""
        return attempted(lambda: self.delete(path))

    def session(self) -> Session:
        return Sessions(self.root).named("checkout-flow")


with description("session.delete_file") as self:
    # Each context's before.all makes its own project, so the description closes every throwaway project at the end.
    with after.all:
        OPEN_PROJECTS.close_all()

    with context("that names a file under the session's roots"):
        with before.all:
            self.deleting = _DeletingProject()
            self.answered = self.deleting.attempt("src/cart.py")

        with it("should delete the file"):
            expect(self.deleting.cart.exists()).to(equal(False))

        with it("should answer the path deleted, from the project"):
            expect(self.answered).to(equal("src/cart.py"))

    with context("that names a folder"):
        with before.all:
            self.deleting = _DeletingProject()
            self.deleting.attempt("src/drafts")

        with it("should delete the folder and every file in it"):
            expect(self.deleting.drafts.exists()).to(equal(False))

    # The refusals below delete nothing, so one project serves them all.
    with context("that is refused"):
        with before.all:
            self.deleting = _DeletingProject()
            (self.deleting.root / ".git").mkdir(exist_ok=True)
            (self.deleting.root / ".git" / "config").write_text("[core]" + chr(10), encoding="utf-8")
            self.missing = self.deleting.attempt("src/missing.py")
            self.of_root = self.deleting.attempt(str(self.deleting.root))
            self.of_record = self.deleting.attempt(".sessions/checkout-flow/session.json")
            self.of_record_folder = self.deleting.attempt(".sessions/checkout-flow")
            self.of_git = self.deleting.attempt(".git/config")
            outside = SPEC_FOLDERS.temporary()
            self.kept = Path(outside.name) / "kept.md"
            self.kept.write_text("kept", encoding="utf-8")
            self.outside = self.deleting.attempt(str(self.kept))
            self.kept_outside = self.kept.is_file()
            outside.cleanup()

        with context("that names a file that is not there"):
            with it("should refuse it, naming the path"):
                expect(raised(self.missing)).to(raise_error(NamedPathNotFoundError, contain("src/missing.py")))

        with context("that names the folder the session works in"):
            with it("should refuse to delete a root"):
                expect(raised(self.of_root)).to(raise_error(RootDeleteRefused))

        with context("that names the session's own session.json"):
            with it("should refuse it"):
                expect(raised(self.of_record)).to(raise_error(SessionRecordWriteRefused))

            with it("should keep the record"):
                expect((self.deleting.folder / "session.json").is_file()).to(equal(True))

        with context("that names the folder holding the session's session.json"):
            with it("should refuse it"):
                expect(raised(self.of_record_folder)).to(raise_error(SessionRecordWriteRefused))

            with it("should keep the record"):
                expect((self.deleting.folder / "session.json").is_file()).to(equal(True))

        with context("that names a file inside a .git folder"):
            with it("should refuse it"):
                expect(raised(self.of_git)).to(raise_error(VersionControlPathRefused))

        with context("that names a file outside the session's roots"):
            with it("should refuse it"):
                expect(raised(self.outside)).to(raise_error((PathOutsideRootsError, NamedPathNotFoundError)))

            with it("should keep the file"):
                expect(self.kept_outside).to(equal(True))

    # The person (2026-12-14): once a session has areas, what may be deleted follows them.
    with context("in a session whose areas hold src/cart.py alone"):
        with before.all:
            self.deleting = _DeletingProject()
            (self.deleting.folder / "notes.md").write_text("notes", encoding="utf-8")
            with patch.object(SessionFilter, "area_files", AreaFiles(["src/cart.py"], [])):
                self.refused = self.deleting.attempt("src/drafts/one.md")
                self.refused_folder = self.deleting.attempt("src/drafts")
                self.of_own = self.deleting.attempt(".sessions/checkout-flow/notes.md")
                self.of_area = self.deleting.attempt("src/cart.py")

        with it("should refuse a file none of them holds, saying to put it in an area first"):
            expect(raised(self.refused)).to(raise_error(PathOutsideAreasError, contain("src/drafts/one.md", "put it in an area first")))

        with it("should refuse a folder holding such a file, and keep it whole"):
            expect(raised(self.refused_folder)).to(raise_error(PathOutsideAreasError))
            expect((self.deleting.drafts / "one.md").is_file()).to(equal(True))

        with it("should delete a file of the session's own folder"):
            expect(self.of_own).to(equal(".sessions/checkout-flow/notes.md"))

        with it("should delete the file they hold"):
            expect(self.of_area).to(equal("src/cart.py"))

    # Defect gizmo-3: a delete of a folder holding a root took the root, which a delete of the root itself refuses.
    with context("that names a folder holding the folder the repository's config names for a practice"):
        with before.all:
            self.deleting = _DeletingProject()
            ContextConfig(self.deleting.root).update(practice_folders={"clean_engineering": "src/drafts/deep"})
            (self.deleting.drafts / "deep").mkdir()
            self.refused = self.deleting.attempt("src/drafts")

        with it("should refuse it, naming the root it holds"):
            expect(raised(self.refused)).to(raise_error(RootDeleteRefused, contain("src/drafts holds src/drafts/deep")))

        with it("should keep the folder and every file in it"):
            expect((self.deleting.drafts / "one.md").is_file()).to(equal(True))

    # Defect gizmo-8: a folder holding a nested repository's .git was deleted into a corrupt half.
    with context("that names a folder holding a nested repository's .git folder"):
        with before.all:
            self.deleting = _DeletingProject()
            self.vendor = self.deleting.root / "src" / "vendor"
            (self.vendor / ".git").mkdir(parents=True)
            (self.vendor / ".git" / "HEAD").write_text("ref: refs/heads/main" + chr(10), encoding="utf-8")
            (self.vendor / "v.md").write_text("v", encoding="utf-8")
            self.refused = self.deleting.attempt("src/vendor")

        with it("should refuse it, naming the .git folder it holds"):
            expect(raised(self.refused)).to(raise_error(VersionControlPathRefused, contain("src/vendor holds .git")))

        with it("should delete nothing in it"):
            expect([(self.vendor / "v.md").is_file(), (self.vendor / ".git" / "HEAD").is_file()]).to(equal([True, True]))

    # Defect gizmo-8: a folder delete stopped half-way on a read-only file and said nothing was deleted.
    with context("that names a folder holding a read-only file"):
        with before.all:
            self.deleting = _DeletingProject()
            self.kept = self.deleting.drafts / "two.md"
            os.chmod(self.kept, stat.S_IREAD)
            self.refused = self.deleting.attempt("src/drafts")

        with after.all:
            os.chmod(self.kept, stat.S_IWRITE | stat.S_IREAD)

        with it("should refuse it, naming the read-only file"):
            expect(raised(self.refused)).to(raise_error(ReadOnlyDeleteRefused, contain("src/drafts", "two.md", "read-only")))

        with it("should delete nothing in it"):
            expect((self.deleting.drafts / "one.md").is_file()).to(equal(True))


def _board_session() -> Session:
    """A session working in board/ of a fresh project that also holds story_tests/ and a README beside it."""
    root = ThrowawayProject().root
    for path, text in {"board/notes.txt": "notes", "board/.context/story-map.md": "# map", "story_tests/checkout/checkout_story.test.md": "# checkout", "story_tests/other/other_story.test.md": "# other", "README.md": "# shop"}.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_text(text, encoding="utf-8")
    return _working_in(root, root / "board")


def _listed(session: Session) -> list[str]:
    return [entry.path for entry in session.all_files()]


# Card c4f072ef9c9d: the Files app's Session files list is the session's to decide: the files of the fidelities asked for
# first, then the rest under the workpath, each once and only those listed, where the page merged two answers itself.
with description("session.listed_files") as self:
    with after.all:
        OPEN_PROJECTS.close_all()

    with context("of a session working in one folder, with Stories selected"):
        with before.all:
            self.listed = _board_session().listed_files(["stories-story-map"])

        with it("should list the story map once, though its fidelity and the workpath both hold it, then the thin slice not written yet, and not the notes no selected practice declares"):
            expect([entry.path for entry in self.listed.files]).to(equal(["board/.context/story-map.md", "board/.context/thin-slice.md"]))

        with it("should name the format chosen, markdown, that left out a file of another format"):
            expect(self.listed.hidden_by_formats).to(equal(["markdown"]))


# The person's answer (2026-11-26): the Files app's All files button lists every file in the session's folders, the
# folder it works in and each folder its practices write under, whatever the stages, practices and formats selected.
# Each context lists its session's files once, in its before.all, and its examples read that listing.
with description("session.all_files") as self:
    with after.all:
        OPEN_PROJECTS.close_all()

    with context("of a session working in one folder"):
        with before.all:
            self.listed = _listed(_board_session())

        with it("should list every file in that folder, a file no fidelity declares among them"):
            expect(self.listed).to(equal(["board/.context/story-map.md", "board/notes.txt"]))

    # Defect gizmo-5: All files listed the lock file a change to session.json leaves beside it.
    with context("with a session.json under its folder that a change held"):
        with before.all:
            session = _board_session()
            record = session.workpath / ".sessions" / "old" / "session.json"
            record.parent.mkdir(parents=True)
            record.write_text("{}", encoding="utf-8")
            (record.parent / "session.json.lock").write_text("", encoding="utf-8")
            self.listed = _listed(session)

        with it("should leave out the lock file the change left beside it"):
            expect(self.listed).not_to(contain("board/.sessions/old/session.json.lock"))

    # The person (2026-12-05): All files is every file under the session's roots with no other filter; the practice,
    # fidelity and format filters apply from Session files onwards (ticket.files_under_workpath), never to All files.
    with context("with a practice selected"):
        with before.all:
            entries = _board_session().all_files()
            self.shown = {entry.path: entry.is_listed for entry in entries}
            self.fidelities = {entry.path: entry.fidelities for entry in entries}

        with it("should show the story map, a file of Stories, a practice selected"):
            expect(self.shown["board/.context/story-map.md"]).to(equal(True))

        with it("should show a file no fidelity declares"):
            expect(self.shown["board/notes.txt"]).to(equal(True))

        with it("should name no fidelity of a file, since All files filters on none"):
            expect(self.fidelities["board/.context/story-map.md"]).to(equal([]))

        with context("that leaves Stories turned off"):
            with before.all:
                session = _board_session()
                choose(session, None, ["clean_engineering"])
                self.shown_without_stories = {entry.path: entry.is_listed for entry in session.all_files()}

            with it("should still show the story map"):
                expect(self.shown_without_stories["board/.context/story-map.md"]).to(equal(True))

        # Card 16954ff0f043: All files asked DDD, switched off in the session, which files were its, and DDD resolved a
        # path for every node it held to answer, holding the interpreter on a large graph.
        with context("that leaves DDD turned off"):
            with before.all:
                from unittest.mock import patch

                from cdd_guidance.practices.ddd.ddd import Ddd

                session = _board_session()
                choose(session, None, ["stories"])
                self.asked = []
                with patch.object(Ddd, "claims_among", lambda practice, files: self.asked.append(files) or []):
                    session.all_files()

            with it("should not ask DDD which files are its"):
                expect(self.asked).to(equal([]))

    # Card ae8177b9ed81: All files hung for ten minutes while the session's graph made its first read after a restart,
    # since deciding each file's fidelities reads the graph.
    with context("with the session's knowledge graph still making its first read"):
        with before.all:
            from unittest.mock import PropertyMock, patch

            from space.session.session_graph import SessionGraph

            session = _board_session()
            with patch.object(SessionGraph, "graph", new_callable=PropertyMock, side_effect=AssertionError("All files waited on the graph")):
                self.listed_beside_read = [entry.path for entry in session.all_files()]

        with it("should list every file without waiting on the graph"):
            expect(self.listed_beside_read).to(equal(["board/.context/story-map.md", "board/notes.txt"]))


# The person's answer (2026-12-08): the viewer marks what is not committed, so a file being worked on, such as a sketch,
# shows each changed line against the branch's last commit; a commit clears the marks for the next pass's changes.
with description("a file of the session's branch, as the viewer shows its changes") as self:
    with before.all:
        self.tmp = SPEC_FOLDERS.temporary()
        project = Path(self.tmp.name).resolve()
        (project / "src").mkdir()
        (project / "src" / "cart.py").write_text(CART_TEXT, encoding="utf-8")
        (project / "src" / "till.py").write_text(CART_TEXT, encoding="utf-8")
        MockGit(project).make_clone()
        (project / "src" / "cart.py").write_text(CHANGED_CART_TEXT, encoding="utf-8")
        session = _working_in(project, project)
        self.changed = [(change.kind, change.range.start_line, change.range.end_line, change.removed) for change in session.file("src/cart.py").changes]
        self.unchanged = session.file("src/till.py").changes

    with after.all:
        self.tmp.cleanup()

    with context("that changed since the branch last committed it"):
        with it("should mark each changed line against the committed text, with the lines it replaced"):
            expect(self.changed).to(equal([("changed", 2, 2, ["    items = []"])]))

    with context("that is as the branch last committed it"):
        with it("should mark no line"):
            expect(self.unchanged).to(equal([]))


# View Changes In Panel: what the guidance panel's Changes counts and shows alone.
with description("the files of a session changed since its last commit") as self:
    with before.each:
        self.project = ThrowawayProject()
        root = self.project.root
        for path in ("src/cart.py", "src/till.py", "src/gone.py", "notes/plain.txt", ".sessions/main/session.json", ".sessions/main/session.log"):
            (root / path).parent.mkdir(parents=True, exist_ok=True)
            (root / path).write_text(CART_TEXT if path.endswith(".py") else "{}", encoding="utf-8")
        MockGit(root).make_clone()
        self.session = _working_in(root, root)
        self.session.repo.working_tree.commit([str(root)], "Everything so far", untracked=True)
        (root / "src" / "cart.py").write_text(CHANGED_CART_TEXT, encoding="utf-8")
        self.changed = self.session.session_files.uncommitted

    with it("should be those changed or added, whatever its branch changed before"):
        (self.project.root / "src" / "new.py").write_text(CART_TEXT, encoding="utf-8")
        expect(self.changed.from_top).to(equal(["src/cart.py", "src/new.py"]))

    with it("should leave out one deleted, which opens nothing"):
        (self.project.root / "src" / "gone.py").unlink()
        expect(self.changed.from_top).to(equal(["src/cart.py"]))

    with it("should leave out what CDD writes of the session itself, its log and its session.json"):
        for name in ("session.json", "session.log"):
            (self.project.root / ".sessions" / "main" / name).write_text("{ }", encoding="utf-8")
        expect(self.changed.from_top).to(equal(["src/cart.py"]))

    with it("should name them from the folder the session works in for its graph, leaving out those outside it"):
        self.session.workpath = self.project.root / "src"
        (self.project.root / "notes" / "plain.txt").write_text("changed", encoding="utf-8")
        expect([path for path in self.changed.from_work_root if path.endswith(".py")] + [path for path in self.changed.from_work_root if "plain" in path]).to(equal(["cart.py"]))

    with it("should ask git once for a page's list, its count and its wait"):
        first = self.changed.files()
        (self.project.root / "src" / "new.py").write_text(CART_TEXT, encoding="utf-8")
        expect(self.changed.files()).to(equal(first))


# The person, 2026-12-20: "put them where they should go in the domain folders ... and KG shows all files yes". The
# TypeScript the installer generates from a Python package sits in the package's web/generated folder, which git
# ignores, so the Files app and the knowledge graph list it only because the listing walks those folders.
with description("the files of a working copy whose install generated TypeScript into a package's web package") as self:
    with before.each:
        self.tmp = SPEC_FOLDERS.temporary()
        self.project = Path(self.tmp.name).resolve()
        MockGit(self.project).make_clone()
        (self.project / "src").mkdir()
        (self.project / "src" / "cart.py").write_text(CART_TEXT, encoding="utf-8")
        generated = self.project / "src" / "web" / "generated"
        generated.mkdir(parents=True)
        (generated / "cart.ts").write_text("export class CartClientGenerated {}\n", encoding="utf-8")
        (self.project / ".claude").mkdir()
        (self.project / ".claude" / "settings.json").write_text("{}", encoding="utf-8")
        listings = {("ls-files", "--deleted"): [], ("ls-files", "--cached", "--others", "--exclude-standard"): ["src/cart.py"]}
        with patch.object(Git, "listed", lambda git, *args: listings[args]):
            self.work = WorkingCopyFiles().work_under(self.project)

    with after.each:
        self.tmp.cleanup()

    with it("should list the generated TypeScript beside the code git lists, though git ignores it"):
        expect(self.work).to(contain("src/web/generated/cart.ts"))

    with it("should still leave out what git ignores elsewhere, such as the install"):
        expect(self.work).not_to(contain(".claude/settings.json"))
