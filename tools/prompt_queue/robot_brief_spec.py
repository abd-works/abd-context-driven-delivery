import os
import shutil
import tempfile
from pathlib import Path
from types import SimpleNamespace

from mamba import after, before, context, describe, it
from expects import be_none, contain, equal, expect, raise_error

from harness.installation.data_class import data_of
from tools.prompt_queue.robot_brief import BriefLevel, BriefLevelNotKept, BriefLevelUnknown, RobotBrief

# The standing rules the queue ships, which every robot's brief starts with.
SHIPPED_BRIEF = Path(__file__).parent / "hooks" / "queue" / "robot-brief.md"


with describe(RobotBrief):
    with before.each:
        self.folder = Path(tempfile.mkdtemp())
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
        self.brief.edit("global", "Run specs with PYTHONUTF8=1")
        shown = data_of(self.brief.show_whole())
        expect(shown["levels"][0]).to(equal({"name": "global", "path": str(self.folder / "home" / "robot-brief.md"), "text": "Run specs with PYTHONUTF8=1"}))

    with context("that the person saves an edit to a level"):
        with before.each:
            self.answer = self.brief.edit("project", "Never edit .context/story-map.md by hand")

        with it("writes the text to the level's file, making its folder"):
            expect((self.folder / "repo" / ".cdd" / "robot-brief.md").read_text(encoding="utf-8")).to(equal("Never edit .context/story-map.md by hand"))

        with it("answers only that it worked"):
            expect(self.answer).to(equal({"ok": True}))

        with it("shows the saved text on the level"):
            expect(self.brief.levels[1].text).to(equal("Never edit .context/story-map.md by hand"))

    with it("refuses an edit of a level that is none of global, project and session, writing nothing"):
        expect(lambda: self.brief.edit("team", "Hello")).to(raise_error(BriefLevelUnknown))

    with it("refuses an edit of a level kept nowhere, such as the session level of a call in no session"):
        brief = RobotBrief("chat-1", [*self.levels[:2], BriefLevel("session", None)], self.folder / "standing.md", self.folder / "chat-1" / "robot-brief.md")
        expect(lambda: brief.edit("session", "Work only on the board")).to(raise_error(BriefLevelNotKept))

    with context("that the hand-out joins the brief"):
        with before.each:
            self.brief.edit("global", "Run specs with PYTHONUTF8=1")
            self.brief.edit("project", "Never edit the story map by hand")
            self.brief.edit("session", "Work only on the board")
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
            self.brief.edit("session", "Work only on the story explorer")
            self.brief.join()
            expect((self.folder / "chat-1" / "robot-brief.md").read_text(encoding="utf-8")).to(contain("Work only on the story explorer"))

    with it("adds nothing for a level with no text"):
        self.brief.edit("global", "Run specs with PYTHONUTF8=1")
        self.brief.join()
        joined = (self.folder / "chat-1" / "robot-brief.md").read_text(encoding="utf-8")
        expect(("## Project" in joined, "## Session" in joined)).to(equal((False, False)))

    with it("adds nothing for a level whose text is only spaces"):
        self.brief.edit("project", "  \n ")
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

        with it("keeps the global level in the cdd home, beside what an install never writes over"):
            expect(RobotBrief.load("", call=self.call).levels[0].path).to(equal(str((self.folder / ".cdd" / "robot-brief.md").resolve())))

        with it("keeps the global level in the stable lane's home when the dev lane's server answers, so both lanes read one"):
            os.environ["CDD_HOME"] = str(self.folder / ".cdd" / "dev")
            expect(RobotBrief.load("", call=self.call).levels[0].path).to(equal(str((self.folder / ".cdd" / "robot-brief.md").resolve())))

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
            expect((Path(path), Path(path).read_text(encoding="utf-8"))).to(equal((self.folder / "chats" / "chat-1" / "robot-brief.md", SHIPPED_BRIEF.read_text(encoding="utf-8").strip() + "\n")))

    with it("is no level when its file is kept nowhere: its path and text are empty"):
        level = BriefLevel("session", None)
        expect((level.path, level.text, level.part)).to(equal(("", "", "")))
        expect(level.file).to(be_none)
