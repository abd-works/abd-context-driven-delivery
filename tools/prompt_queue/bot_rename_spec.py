from pathlib import Path

from mamba import after, before, context, describe, it
from expects import equal, expect, raise_error

from harness.installation.json_file import JsonFile
from tools.prompt_queue.prompt_queue import Queue, RobotNameTaken, RobotSession
from space.session.spec_support.spec_folders import SPEC_FOLDERS


GEARS_SESSION = RobotSession(session="band-view", session_file=".sessions/band-view/session.json", branch="band-view", worktree="C:/dev/repo-band-view")


with describe("a robot renamed from the queue band"):
    with before.each:
        self.made = SPEC_FOLDERS.since()
        self.queue = Queue("chat-1", Path(SPEC_FOLDERS.made()) / "prompt-queue.json")
        self.queue.new_bot("Gears", "The band's view", [{"text": "Write the scenarios", "title": "Write the scenarios"}, {"text": "Run the unit tier", "title": "Run the unit tier"}])
        self.queue.new_bot("Sparky", "", [{"text": "Write the brief", "title": "Write the brief"}])

    with after.each:
        self.made.remove()

    with it("gives every card of the robot the new name"):
        self.queue.bot("gears").rename("Cogs")
        expect([prompt.robot for prompt in self.queue.prompts]).to(equal(["Cogs", "Cogs", "Sparky"]))

    with it("keeps the robot's theme under the new name"):
        self.queue.bot("Gears").rename("Cogs")
        expect(self.queue.themes).to(equal({"Cogs": "The band's view"}))

    with it("answers only that it worked"):
        expect(self.queue.bot("Gears").rename("Cogs")).to(equal({"ok": True}))

    with it("changes the spelling of the robot's own name"):
        self.queue.bot("Gears").rename("GEARS")
        expect(self.queue.prompts[0].robot).to(equal("GEARS"))

    with it("refuses a name another robot has, matched with no regard to case"):
        expect(lambda: self.queue.bot("Gears").rename(" sparky ")).to(raise_error(RobotNameTaken))

    with it("keeps the robot's cards under its name when the new name is refused"):
        try:
            self.queue.bot("Gears").rename("Sparky")
        except RobotNameTaken:
            pass
        expect([prompt.robot for prompt in self.queue.prompts]).to(equal(["Gears", "Gears", "Sparky"]))

    with it("refuses the lead's name"):
        expect(lambda: self.queue.bot("Gears").rename("Lead")).to(raise_error(RobotNameTaken))

    with it("changes nothing for a name of only spaces"):
        self.queue.bot("Gears").rename("   ")
        expect(([prompt.robot for prompt in self.queue.prompts], self.queue.themes)).to(equal((["Gears", "Gears", "Sparky"], {"Gears": "The band's view"})))

    with it("writes the queue's file once, so a failed write cannot leave its cards renamed and its theme under the old name"):
        writes = []
        write = JsonFile.write
        JsonFile.write = lambda file, value: (writes.append(value), write(file, value))[1]
        try:
            self.queue.bot("Gears").rename("Cogs")
        finally:
            JsonFile.write = write
        expect(len(writes)).to(equal(1))

    with context("that the robot has a kind, a session and is paused"):
        with before.each:
            self.queue.bot("Gears").set_kind("strategic")
            self.queue.open_robot_session("Gears", GEARS_SESSION)
            self.queue.bot("Gears").pause()
            self.writes = []
            write = JsonFile.write
            JsonFile.write = lambda file, value: (self.writes.append(value), write(file, value))[1]
            try:
                self.queue.bot("Gears").rename("Cogs")
            finally:
                JsonFile.write = write

        with it("writes its cards, theme, kind, session and pause under the new name in the same save"):
            saved = self.writes[0]
            expect(([prompt["robot"] for prompt in saved["prompts"]], saved["themes"], saved["kinds"], list(saved["robot_sessions"]), saved["paused_robots"])).to(equal((["Cogs", "Cogs", "Sparky"], {"Cogs": "The band's view"}, {"Cogs": "strategic"}, ["Cogs"], ["Cogs"])))

    with context("that the robot has a theme and no cards"):
        with before.each:
            self.queue.set_theme("Bolt", "Token savings")

        with it("keeps its theme under the new name"):
            self.queue.bot("Bolt").rename("Rivet")
            expect(self.queue.themes).to(equal({"Gears": "The band's view", "Rivet": "Token savings"}))

        with it("is refused a name another robot has"):
            expect(lambda: self.queue.bot("Bolt").rename("Gears")).to(raise_error(RobotNameTaken))

    with context("that another robot holds a name only by its theme"):
        with before.each:
            self.queue.set_theme("Bolt", "Token savings")

        with it("refuses that name"):
            expect(lambda: self.queue.bot("Gears").rename("bolt")).to(raise_error(RobotNameTaken))

        with it("keeps both robots as they were when the name is refused"):
            try:
                self.queue.bot("Gears").rename("Bolt")
            except RobotNameTaken:
                pass
            expect(([prompt.robot for prompt in self.queue.prompts], self.queue.themes)).to(equal((["Gears", "Gears", "Sparky"], {"Gears": "The band's view", "Bolt": "Token savings"})))
