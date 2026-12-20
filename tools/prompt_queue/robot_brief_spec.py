import json
import os
import shutil
from pathlib import Path
from types import SimpleNamespace

from mamba import after, before, context, describe, it
from expects import be_none, contain, equal, expect, raise_error

from harness.chat.chat import Chat
from harness.installation.data_class import data_of
from harness.installation.project_guidelines import CDD_ROOT
from space.session.files.file_manager import PathOutsideRootsError
from space.session.spec_support.throwaway_project import ExampleHome
from tools.prompt_queue.robot_brief import BriefLevel, BriefLevelKeptNowhere, BriefLevelNotShown, RobotBrief
from space.session.spec_support.spec_folders import SPEC_FOLDERS

# The standing rules the queue ships, which every robot's brief starts with.
SHIPPED_BRIEF = Path(__file__).parent / "hooks" / "queue" / "robot-brief.md"


def refused(path: str) -> None:
    """The session's files reading a path outside its roots, as the Files app's viewer would be refused it."""
    raise PathOutsideRootsError(path)


def shown_in(folder: Path, read) -> SimpleNamespace:
    """The session a level's file is read and shown in, as the call's session holds it: its name, the checkout it works
    in, which the Files page that shows the file is opened for, and its files, read as the viewer reads them."""
    return SimpleNamespace(name="fix-board", checkout=SimpleNamespace(root=folder / "repo"), session_files=SimpleNamespace(read=read))


def opened_file(path: Path, folder: Path) -> dict:
    """The open_file a chat is sent for path: the file, with the checkout and session the call that asked works in."""
    return {"path": str(path), "project": str(folder / "repo"), "session": "fix-board"}


def written(brief: RobotBrief, name: str, text: str) -> None:
    """The person's instructions at a level, written in its file as they write it from the Files app's viewer."""
    file = next(level.file for level in brief.levels if level.name == name)
    file.parent.mkdir(parents=True, exist_ok=True)
    file.write_text(text, encoding="utf-8")


with describe(RobotBrief):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        (self.folder / "standing.md").write_text("# Robot brief\n\nPlan the card's steps.\n", encoding="utf-8")
        self.levels = [BriefLevel("global", self.folder / "home" / "robot-brief.md"),
                       BriefLevel("project", self.folder / "repo" / ".cdd" / "robot-brief.md"),
                       BriefLevel("session", self.folder / "repo" / ".sessions" / "fix-board" / "robot-brief.md")]
        self.brief = RobotBrief("chat-1", self.levels, self.folder / "standing.md", self.folder / "chat-1" / "robot-brief.md")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("holds its levels in the order they are joined: global, project, session"):
        expect([level.name for level in self.brief.levels]).to(equal(["global", "project", "session"]))

    with it("reads a level as empty while its file is not there"):
        expect(self.brief.levels[1].text).to(equal(""))

    with it("answers each level's name, the file it is kept in and its text, for the band"):
        written(self.brief, "global", "Run specs with PYTHONUTF8=1")
        shown = data_of(self.brief.show_whole())
        expect(shown["levels"][0]).to(equal({"name": "global", "path": str(self.folder / "home" / "robot-brief.md"), "text": "Run specs with PYTHONUTF8=1", "is_written": True}))

    # Card b7f2ce8e8d8a: the lead writes a project or session file it finds not written as it sets up the queue.
    with describe("a level the lead reads to know whether to write it"):
        with it("is not written while its file is not there"):
            expect(self.brief.levels[1].is_written).to(equal(False))

        with it("is not written while its file holds only the heading opening it wrote"):
            self.levels[1].created()
            expect(self.brief.levels[1].is_written).to(equal(False))

        with it("is written once the file holds anything beyond that heading"):
            self.levels[1].created()
            written(self.brief, "project", self.levels[1].text + "\n- Read cdd_architecture.md first\n")
            expect(self.brief.levels[1].is_written).to(equal(True))

        with it("is not written for a level kept nowhere"):
            expect(BriefLevel("session", None).is_written).to(equal(False))

    with context("that the hand-out joins the brief"):
        with before.each:
            written(self.brief, "global", "Run specs with PYTHONUTF8=1")
            written(self.brief, "project", "Never edit the story map by hand")
            written(self.brief, "session", "Work only on the board")
            self.answer = self.brief.join()
            self.joined = (self.folder / "chat-1" / "robot-brief.md").read_text(encoding="utf-8")

        with it("answers the whole path of the joined brief, in the chat's folder"):
            expect(self.answer).to(equal({"path": str(self.folder / "chat-1" / "robot-brief.md")}))

        with it("starts with the standing rules"):
            expect(self.joined.startswith("# Robot brief\n\nPlan the card's steps.")).to(equal(True))

        with it("holds the global, project and session instructions after them, in that order, each under its own heading"):
            places = [self.joined.index(words) for words in ("Plan the card's steps.", "## Global instructions", "Run specs with PYTHONUTF8=1",
                                                              "## Project instructions", "Never edit the story map by hand", "## Session instructions", "Work only on the board")]
            expect(places).to(equal(sorted(places)))

        with it("is written anew at the next join, so a robot started after an edit reads it"):
            written(self.brief, "session", "Work only on the story explorer")
            self.brief.join()
            expect((self.folder / "chat-1" / "robot-brief.md").read_text(encoding="utf-8")).to(contain("Work only on the story explorer"))

    # Card b7f2ce8e8d8a: a level written in sections, as the lead writes them, keeps its sections under its own heading.
    with context("that the person wrote a level in sections, under a title line of their own"):
        with before.each:
            written(self.brief, "project", "# Project robot instructions\n\nEach line points at where the rule is written.\n\n## The architecture is mandatory\n\n- Read cdd_architecture.md\n\n```\n# a shell comment\n```\n")
            self.brief.join()
            self.part = (self.folder / "chat-1" / "robot-brief.md").read_text(encoding="utf-8").split("## Project instructions\n\n")[1]

        with it("joins it without its title line, under the level's heading"):
            expect(self.part.startswith("Each line points at where the rule is written.")).to(equal(True))

        with it("joins each of its sections one level below the level's heading"):
            expect(self.part).to(contain("\n### The architecture is mandatory\n"))

        with it("leaves a line of a code block as it is written"):
            expect(self.part).to(contain("\n# a shell comment\n"))

    with it("adds nothing for a level with no text"):
        written(self.brief, "global", "Run specs with PYTHONUTF8=1")
        self.brief.join()
        joined = (self.folder / "chat-1" / "robot-brief.md").read_text(encoding="utf-8")
        expect(("## Project" in joined, "## Session" in joined)).to(equal((False, False)))

    with it("adds nothing for a level whose text is only spaces"):
        written(self.brief, "project", "  \n ")
        self.brief.join()
        expect((self.folder / "chat-1" / "robot-brief.md").read_text(encoding="utf-8")).not_to(contain("## Project"))

    with describe("loaded for a chat's call"):
        with before.each:
            self.saved = {name: os.environ.get(name) for name in ("CDD_HOME", "CDD_CHATS_FOLDER")}
            os.environ["CDD_HOME"] = str(self.folder / ".cdd")
            os.environ["CDD_CHATS_FOLDER"] = str(self.folder / "chats")
            self.call = SimpleNamespace(chat_id="chat-1", project=self.folder / "repo", session=SimpleNamespace(work_folder=self.folder / "repo" / ".sessions" / "fix-board"))

        with after.each:
            for name, value in self.saved.items():
                os.environ.pop(name, None) if value is None else os.environ.__setitem__(name, value)

        with it("keeps the global level in the .cdd folder of the CDD the server runs from, under a name of its own, so it ships with CDD and is never the project level of the CDD repository itself"):
            expect(RobotBrief.load("", call=self.call).levels[0].path).to(equal(str(CDD_ROOT / ".cdd" / "global-robot-brief.md")))

        with context("whose checkout keeps the global instructions itself, as a checkout of CDD does"):
            with before.each:
                (self.folder / "repo" / ".cdd").mkdir(parents=True, exist_ok=True)
                (self.folder / "repo" / ".cdd" / "global-robot-brief.md").write_text("# Global robot instructions\n", encoding="utf-8")

            with it("keeps the global level in that checkout, so the person edits the file their branch commits and the viewer reads it under the session's roots, whichever checkout the cdd server runs from"):
                expect(RobotBrief.load("", call=self.call).levels[0].path).to(equal(str(self.folder / "repo" / ".cdd" / "global-robot-brief.md")))

        with it("keeps the project level in the chat's checkout's .cdd folder"):
            expect(RobotBrief.load("", call=self.call).levels[1].path).to(equal(str(self.folder / "repo" / ".cdd" / "robot-brief.md")))

        with it("keeps the session level in the folder of the session the chat has open"):
            expect(RobotBrief.load("", call=self.call).levels[2].path).to(equal(str(self.folder / "repo" / ".sessions" / "fix-board" / "robot-brief.md")))

        with it("keeps the session level nowhere for a call in no session"):
            call = SimpleNamespace(chat_id="chat-1", project=None, session=None)
            expect([level.path for level in RobotBrief.load("", call=call).levels[1:]]).to(equal(["", ""]))

        with it("copies the robots' official CDD tool list beside the joined brief, where the standing rules say it is"):
            path = Path(RobotBrief.load("chat-1", call=self.call).join()["path"])
            expect(path.with_name("robot-cdd-tools.md").read_text(encoding="utf-8")).to(equal(SHIPPED_BRIEF.with_name("robot-cdd-tools.md").read_text(encoding="utf-8")))

        with it("joins the brief in the chat's own folder, after the standing rules the queue ships"):
            path = RobotBrief.load("chat-1", call=self.call).join()["path"]
            expect((Path(path), Path(path).read_text(encoding="utf-8").startswith(SHIPPED_BRIEF.read_text(encoding="utf-8").strip() + "\n"))).to(equal((self.folder / "chats" / "chat-1" / "robot-brief.md", True)))

    with describe("a level the person opens from the band"):
        # A chat's check-in looks for its transcript in the Claude Code settings folder: the example's own empty one
        # (ExampleHome), never the person's, where the search read every project they have, 65 to 100 ms.
        with before.each:
            self.home = ExampleHome()
            self.saved_chats = os.environ.get("CDD_CHATS_FOLDER")
            os.environ["CDD_CHATS_FOLDER"] = str(self.folder / "chats")
            Chat.load("chat-1").check_in()
            self.read = []
            self.session = shown_in(self.folder, self.read.append)
            self.brief = RobotBrief("chat-1", self.levels, self.folder / "standing.md", self.folder / "chat-1" / "robot-brief.md", self.session)

        with after.each:
            os.environ.pop("CDD_CHATS_FOLDER", None) if self.saved_chats is None else os.environ.__setitem__("CDD_CHATS_FOLDER", self.saved_chats)
            self.home.close()

        with context("whose file is not there yet"):
            with before.each:
                self.brief.open("project")

            with it("creates its file, folders and all, so the viewer has a file to show"):
                expect((self.folder / "repo" / ".cdd" / "robot-brief.md").is_file()).to(equal(True))

            with it("starts the file with the level's heading and a line saying what the level holds, so the viewer never shows a blank page"):
                expect((self.folder / "repo" / ".cdd" / "robot-brief.md").read_text(encoding="utf-8")).to(contain("# Project robot instructions"))

            with it("asks the chat to show the file in its chat bar's file viewer"):
                expect([message["kind"] for message in data_of(Chat.load("chat-1").messages())]).to(equal(["open_file"]))

            # Issue 305: a chat of a second worktree of the repository had its file read in the first checkout's session,
            # whose roots do not hold it, so the open names the checkout and session the call works in.
            with it("names the file with the checkout and the session the call works in, so the file opens in that checkout's Files page and is read in that session"):
                expect([json.loads(message["text"]) for message in data_of(Chat.load("chat-1").messages())]).to(equal([opened_file(self.folder / "repo" / ".cdd" / "robot-brief.md", self.folder)]))

            with it("joins nothing for a level whose file holds only what opening it wrote"):
                self.brief.join()
                expect((self.folder / "chat-1" / "robot-brief.md").read_text(encoding="utf-8")).not_to(contain("## Project"))

            with it("joins what the person added under the heading, without the heading opening it wrote"):
                file = self.folder / "repo" / ".cdd" / "robot-brief.md"
                file.write_text(file.read_text(encoding="utf-8") + "\nNever edit the story map by hand\n", encoding="utf-8")
                self.brief.join()
                expect((self.folder / "chat-1" / "robot-brief.md").read_text(encoding="utf-8").split("## Project instructions\n\n")[1]).to(equal("Never edit the story map by hand\n"))

        with it("leaves a file the person already wrote as it is"):
            written(self.brief, "global", "Run specs with PYTHONUTF8=1")
            self.brief.open("global")
            expect((self.folder / "home" / "robot-brief.md").read_text(encoding="utf-8")).to(equal("Run specs with PYTHONUTF8=1"))

        with it("reads the file through the session's files first, so a file the viewer would refuse is refused here"):
            self.brief.open("session")
            expect(self.read).to(equal([str(self.folder / "repo" / ".sessions" / "fix-board" / "robot-brief.md")]))

        with context("whose file is outside the session's roots"):
            with before.each:
                self.brief = RobotBrief("chat-1", self.levels, self.folder / "standing.md", self.folder / "chat-1" / "robot-brief.md", shown_in(self.folder, refused))

            with it("is refused naming the file, for the band to show"):
                expect(lambda: self.brief.open("global")).to(raise_error(PathOutsideRootsError, contain(str(self.folder / "home" / "robot-brief.md"))))

            with it("asks the chat to show nothing"):
                expect(lambda: self.brief.open("global")).to(raise_error(PathOutsideRootsError))
                expect(data_of(Chat.load("chat-1").messages())).to(equal([]))

        with it("is refused for a level kept nowhere, naming it"):
            brief = RobotBrief("chat-1", [BriefLevel("session", None)], self.folder / "standing.md", self.folder / "chat-1" / "robot-brief.md", self.session)
            expect(lambda: brief.open("session")).to(raise_error(BriefLevelKeptNowhere, contain("session")))

        with it("is refused for a call in no session, which no Files page can show the file in, naming the level"):
            brief = RobotBrief("chat-1", self.levels, self.folder / "standing.md", self.folder / "chat-1" / "robot-brief.md", None)
            expect(lambda: brief.open("global")).to(raise_error(BriefLevelNotShown, contain("global")))

        with it("is refused for a level the brief does not have, naming it"):
            expect(lambda: self.brief.open("team")).to(raise_error(BriefLevelKeptNowhere, contain("team")))

    with it("is no level when its file is kept nowhere: its path and text are empty"):
        level = BriefLevel("session", None)
        expect((level.path, level.text, level.part)).to(equal(("", "", "")))
        expect(level.file).to(be_none)
