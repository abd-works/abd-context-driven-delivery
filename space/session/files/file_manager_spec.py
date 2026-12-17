"""Specs for the session's file manager: listing and reading files under a session's roots."""

import json
import shutil
import subprocess
import sys
from pathlib import Path
from unittest.mock import patch

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be, contain, equal, expect, raise_error, start_with
from mamba import after, before, context, description, it

from harness.agent_tools.agent_tools import AgentToolSet, ToolsetReference
from harness.agent_tools.tool_call import ToolCall
from harness.installation.context_config import ContextConfig
from space.session import Session, Sessions
from space.session.files.file_manager import FileManager, FileNotThere, PathOutsideRootsError, SystemFileBrowser, VersionControlPathRefused
from space.session.files.working_copy_files import WorkingCopyFiles
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.actions  # noqa: F401 - registers the actions with the action catalogue
from space.session.spec_support.outside_folder import OutsideFolder
from space.session.spec_support.spec_folders import SPEC_FOLDERS

ORDER = b"export class Order {}\n"

# Seed: what git lists of a large working copy, thousands of files in folders no pattern names, beside a few it does.
LARGE_WORKING_COPY = [
    "src/module0/order0.ts", "src/module0/order1.ts", "docs/guide.md", ".claude/rules/coding.md", "web/node_modules/lib/readme.md",
    *(f"vendor/package{folder}/file{index}.txt" for folder in range(200) for index in range(25)),
]
# Seed: the patterns the fidelities of a session declare, each searched from the working copy's top.
FIDELITY_PATTERNS = ["**/*.ts", "**/*.md", "**/.context/story-map.md", "**/*_story.test.py", "src/**/*.ts", "**/*.drawio", "**/module-context.md", "**/*_spec.py"]


class ListedByGit(WorkingCopyFiles):
    """The working copy's files as git would list them, given by the spec, counting each time git is asked: the one
    boundary a search of a working copy crosses."""

    def __init__(self, listed: list[str]) -> None:
        super().__init__()
        self._listed = listed
        self.asked = 0

    def _ask_git(self, top: Path) -> list[str]:
        self.asked += 1
        return list(self._listed)


with description("a session's file manager"):

    with before.each:
        self.workpath = Path(SPEC_FOLDERS.made()).resolve()
        (self.workpath / "src").mkdir()
        (self.workpath / "src" / "order.ts").write_bytes(ORDER)
        (self.workpath / "README.md").write_bytes(b"# Orders\n")
        self.files = FileManager(self.workpath, (self.workpath,))

    with after.each:
        shutil.rmtree(self.workpath, ignore_errors=True)

    with context("that a session owns"):

        with before.each:
            folder = self.workpath / ".sessions" / "orders"
            folder.mkdir(parents=True)
            ContextConfig(self.workpath).update(practice_folders={"stories": "src"})
            (folder / "session.json").write_text(json.dumps({"name": "orders"}), encoding="utf-8")
            self.session = Session(Sessions(self.workpath), folder)
            self.session.workpath = self.workpath

        with it("should read under the folder the project's config names for a practice"):
            expect(self.session.session_files.file_manager.roots).to(contain(self.workpath / "src"))

        with it("should be the same file manager each time the session is asked"):
            expect(self.session.session_files.file_manager).to(be(self.session.session_files.file_manager))

        # A practice root can hold a session folder, where each change to session.json leaves its lock file beside it.
        with context("that lists a session folder under one of its roots"):

            with before.each:
                folder = self.workpath / ".sessions" / "orders"
                for name in ("session.json.lock", "session.json.7f3a.tmp", "notes.lock"):
                    (folder / name).write_text("", encoding="utf-8")
                self.files = FileManager(self.workpath, (self.workpath,), self.session.record)

            with it("should leave out what a change to session.json leaves beside it, and list a person's own lock file"):
                expect([entry.name for entry in self.files.list(".sessions/orders").entries]).to(equal(["notes.lock", "session.json"]))

    with context("that a tool call on a project loads"):

        with before.each:
            sessions = Sessions(self.workpath)
            sessions.opened.open(sessions.create("orders", self.workpath / "src"), "")
            self.other = Path(SPEC_FOLDERS.made()).resolve()
            (self.other / "notes.md").write_bytes(b"# Notes\n")

        with after.each:
            shutil.rmtree(self.other, ignore_errors=True)

        with it("should read under the session open in that project"):
            expect(FileManager.load(call=ToolCall({}, self.workpath)).workpath).to(equal(self.workpath / "src"))

        with it("should list the files of the project its call names"):
            listing = ToolsetReference.of(FileManager).made().tools["list"].invoke({}, project=self.other)
            expect([entry.name for entry in listing.entries]).to(contain("notes.md"))

        with it("should list each project's own files when calls name different projects"):
            tool = ToolsetReference.of(FileManager).made().tools["list"]
            tool.invoke({}, project=self.other)
            expect([entry.name for entry in tool.invoke({}, project=self.workpath).entries]).to(equal(["order.ts"]))

    with context("that lists a folder"):

        with it("should list folders before files"):
            expect([entry.name for entry in self.files.list().entries]).to(equal(["src", "README.md"]))

        with it("should give each entry its path from the workpath"):
            expect(self.files.list("src").entries[0].path).to(equal("src/order.ts"))

        with it("should give each file its size"):
            expect(self.files.list("src").entries[0].size).to(equal(len(ORDER)))

        # A person choosing a practice root picks among these folders, and a module's .context can be one.
        with context("with hidden folders in it"):
            with before.each:
                for name in (".context", ".git", "node_modules"):
                    (self.workpath / "src" / name).mkdir()

            with it("should offer its .context folder and no other hidden folder or installed packages"):
                expect([entry.name for entry in self.files.list("src").folders]).to(equal([".context"]))

    # A practice's declared outputs are glob patterns; the board asks each fidelity whether its pattern finds a file.
    with context("that finds the files a pattern names"):

        with before.each:
            (self.workpath / "src" / "deep" / "deeper").mkdir(parents=True)
            (self.workpath / "src" / "deep" / "deeper" / "line.ts").write_bytes(ORDER)

        with it("should find only the files in the folder a pattern without ** names"):
            expect(self.files.find("src/*.ts")).to(equal([self.workpath / "src" / "order.ts"]))

        with it("should find files one folder down for a pattern that names one folder level"):
            expect(self.files.find("src/*/*/*.ts")).to(equal([self.workpath / "src" / "deep" / "deeper" / "line.ts"]))

        with it("should find files at every depth for a pattern with **"):
            expect(self.files.find("**/*.ts")).to(equal(sorted([self.workpath / "src" / "order.ts", self.workpath / "src" / "deep" / "deeper" / "line.ts"])))

    # A session whose workpath is the whole repository searches every fidelity's patterns from its top (#131).
    with context("that searches a large git working copy for every fidelity's patterns"):

        with before.each:
            (self.workpath / ".git").mkdir()
            (self.workpath / ".git" / "HEAD").write_text("ref: refs/heads/main\n", encoding="utf-8")
            self.git = ListedByGit(LARGE_WORKING_COPY)
            self.files = FileManager(self.workpath, (self.workpath,), listing=self.git)
            for pattern in FIDELITY_PATTERNS:
                self.files.find(pattern)

        with it("should ask git for the working copy's files once for all the patterns"):
            expect(self.git.asked).to(equal(1))

        with it("should find the files a pattern names among those git lists"):
            expect(self.files.find("src/**/*.ts")).to(equal([self.workpath / "src" / "module0" / "order0.ts", self.workpath / "src" / "module0" / "order1.ts"]))

        with it("should leave out the files git lists in hidden folders and installed packages"):
            expect(self.files.find("**/*.md")).to(equal([self.workpath / "docs" / "guide.md"]))

        with it("should ask git again once it wrote a new file"):
            self.files.write("src/new.ts", "export class New {}\n")
            self.files.find("**/*.ts")
            expect(self.git.asked).to(equal(2))

        with it("should keep the listing when it saves a file already there"):
            self.files.write("src/order.ts", "export class Order { id = 1 }\n", self.files.read("src/order.ts").version)
            self.files.find("**/*.ts")
            expect(self.git.asked).to(equal(1))

        with it("should ask git again once it is told files changed"):
            self.files.search_again()
            self.files.find("**/*.ts")
            expect(self.git.asked).to(equal(2))

    with context("that reads a file"):

        with it("should return the file's text"):
            expect(self.files.read("src/order.ts").text).to(equal(ORDER.decode()))

    with context("with roots narrower than the workpath"):

        with before.each:
            self.files = FileManager(self.workpath, (self.workpath / "src",))

        with it("should read a file under a root"):
            expect(self.files.read("src/order.ts").path).to(equal("src/order.ts"))

        with it("should refuse a file in the workpath outside every root"):
            expect(lambda: self.files.read("README.md")).to(raise_error(PathOutsideRootsError))

    with context("that is asked for a path outside its roots"):

        with it("should refuse to read it"):
            expect(lambda: self.files.read("../secrets.txt")).to(raise_error(PathOutsideRootsError))

        with it("should refuse to list it"):
            expect(lambda: self.files.list("..")).to(raise_error(PathOutsideRootsError))

    with context("that is asked for a file that is not there"):

        with it("should give no text, such as for a file deleted since a page listed it"):
            expect(self.files.read("src/missing.ts").text).to(equal(""))

        with it("should say the file is not there, so no reader takes it for an empty file"):
            expect(self.files.read("src/missing.ts").exists).to(equal(False))

    with context("that is asked for a folder that is not there"):

        with it("should list no entries, such as for a folder deleted since a page listed it"):
            expect(self.files.list("src/gone").entries).to(equal([]))

    # Which files the Files app opens rendered, beside their source, is Python's answer: the page draws the form a file
    # is read with and decides none itself (release-1-2-fixes report, section 7, item 13).
    with context("that reads a file a viewer can render"):

        with before.each:
            for path in ("notes/plan.markdown", "notes/page.html", "notes/old.htm", "design/cart.svg", "data/cart.json", "notes/plain.txt", ".context/story-map.drawio", ".context/story-map.MD"):
                (self.workpath / path).parent.mkdir(parents=True, exist_ok=True)
                (self.workpath / path).write_text("", encoding="utf-8")
            self.form_of = lambda *paths: [self.files.read(path).rendered_form for path in paths]

        with it("should say a markdown file renders as markdown, whatever the case of its suffix"):
            expect(self.form_of("README.md", ".context/story-map.MD", "notes/plan.markdown")).to(equal(["markdown"] * 3))

        with it("should say an HTML page, an SVG drawing and JSON each render in their own form"):
            expect(self.form_of("notes/page.html", "notes/old.htm", "design/cart.svg", "data/cart.json")).to(equal(["html", "html", "svg", "json"]))

        with it("should say code, plain text and a draw.io file render in no form, showing only as source"):
            expect(self.form_of("src/order.ts", "notes/plain.txt", ".context/story-map.drawio")).to(equal(["", "", ""]))

    # A press on a link in a diagram the draw.io viewer shows names a file beside the diagram, as the story map's drawing
    # writes it; the session answers which file, so the page opens only files the session works on.
    with context("that is asked for the file a link in a diagram names"):

        with before.each:
            (self.workpath / ".context").mkdir()
            (self.workpath / ".context" / "story-map.drawio").write_text("<mxfile/>", encoding="utf-8")
            (self.workpath / ".context" / "story-map.md").write_text("# Story Map\n", encoding="utf-8")

        with context("that names a file beside the diagram, climbing out of its folder"):

            with it("should name the file from the workpath"):
                expect(self.files.linked_file(".context/story-map.drawio", "../src/order.ts").path).to(equal("src/order.ts"))

            with it("should say the file is there"):
                expect(self.files.linked_file(".context/story-map.drawio", "../src/order.ts").exists).to(equal(True))

        with context("that names a heading of a file beside the diagram"):

            with it("should give the heading its anchor names, written plainly"):
                expect(self.files.linked_file(".context/story-map.drawio", "story-map.md#e-register%20pet").anchor).to(equal("e-register pet"))

        with context("that names a file that is not there"):

            with it("should say the file is not there"):
                expect(self.files.linked_file(".context/story-map.drawio", "gone.md").exists).to(equal(False))

        with context("that names a file outside every root"):

            with it("should be refused, naming the link"):
                expect(lambda: self.files.linked_file(".context/story-map.drawio", "../../secrets.txt")).to(raise_error(PathOutsideRootsError, "../../secrets.txt is outside the session's roots"))

        with context("that names a file inside a .git folder"):

            with it("should be refused, naming the link"):
                (self.workpath / ".git").mkdir()
                (self.workpath / ".git" / "config").write_text("[core]\n", encoding="utf-8")
                expect(lambda: self.files.linked_file(".context/story-map.drawio", "../.git/config")).to(raise_error(VersionControlPathRefused, start_with("../.git/config is inside a .git folder")))

        with context("that names a file through a folder link leading outside every root"):

            with before.each:
                self.outside = OutsideFolder()
                self.outside.link_from(self.workpath / "shared")

            with after.each:
                self.outside.close()

            with it("should be refused, naming the link"):
                expect(lambda: self.files.linked_file(".context/story-map.drawio", "../shared/win.ini")).to(raise_error(PathOutsideRootsError, "../shared/win.ini is outside the session's roots"))

    with context("that is asked to show a path in the system's file browser"):

        with context("that is inside a .git folder"):

            with it("should be refused, and start no browser"):
                (self.workpath / ".git").mkdir()
                (self.workpath / ".git" / "config").write_text("[core]\n", encoding="utf-8")
                with patch.object(subprocess, "Popen") as started:
                    expect(lambda: self.files.reveal(".git/config")).to(raise_error(VersionControlPathRefused))
                expect(started.call_args_list).to(equal([]))

        with context("that a folder link leads outside every root"):

            with before.each:
                self.outside = OutsideFolder()
                self.outside.link_from(self.workpath / "shared")

            with after.each:
                self.outside.close()

            with it("should be refused, and start no browser"):
                with patch.object(subprocess, "Popen") as started:
                    expect(lambda: self.files.reveal("shared/win.ini")).to(raise_error(PathOutsideRootsError))
                expect(started.call_args_list).to(equal([]))

        with context("that names nothing"):

            with it("should raise that the path is not there, and start no browser"):
                with patch.object(subprocess, "Popen") as started:
                    expect(lambda: self.files.reveal("src/gone.ts")).to(raise_error(FileNotThere))
                expect(started.call_args_list).to(equal([]))

        with context("that names a file"):

            with it("should answer the file as its folder lists it"):
                with patch.object(subprocess, "Popen"):
                    expect((self.files.reveal("src/order.ts").path, self.files.reveal("src/order.ts").is_folder)).to(equal(("src/order.ts", False)))


with description("the system's file browser"):

    with before.each:
        self.started_with = lambda platform, path, is_folder: _started(SystemFileBrowser(platform), Path(path), is_folder)

    with context("on Windows"):

        with it("should open Explorer with the file selected"):
            expect(self.started_with("win32", "C:/project/story-map.md", False)).to(equal(["explorer.exe", f"/select,{Path('C:/project/story-map.md')}"]))

        with it("should open Explorer on a folder"):
            expect(self.started_with("win32", "C:/project/.context", True)).to(equal(["explorer.exe", str(Path("C:/project/.context"))]))

    with context("on a Mac"):

        with it("should reveal the file in Finder"):
            expect(self.started_with("darwin", "/project/story-map.md", False)).to(equal(["open", "-R", str(Path("/project/story-map.md"))]))

        with it("should open a folder in Finder"):
            expect(self.started_with("darwin", "/project/.context", True)).to(equal(["open", str(Path("/project/.context"))]))

    with context("on Linux"):

        with it("should open the file's folder in the desktop's file manager"):
            expect(self.started_with("linux", "/project/story-map.md", False)).to(equal(["xdg-open", str(Path("/project"))]))


def _started(browser: SystemFileBrowser, path: Path, is_folder: bool) -> list[str]:
    """The command browser starts to show path, the program faked where it is started."""
    with patch.object(subprocess, "Popen") as started:
        browser.show(path, is_folder)
    return list(started.call_args.args[0])
