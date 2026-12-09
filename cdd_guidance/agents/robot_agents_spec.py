from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, describe, it

from harness.markdown.front_matter import FrontMatter

ROBOTS = Path(__file__).parent / "robots"


with describe("the agents the hand-out starts robots as"):

    with context("that a code card's robot is started as a robot"):

        with before.all:
            self.robot = FrontMatter.of_file(ROBOTS / "robot.md")

        with it("is named robot, as the hand-out's subagent_type names it"):
            expect(self.robot.fields.get("name")).to(equal("robot"))

        with it("runs on the strongest model"):
            expect(self.robot.fields.get("model")).to(equal("opus"))

        with it("thinks at high effort"):
            expect(self.robot.fields.get("effort")).to(equal("high"))

        with it("keeps every tool, the CDD practice tools among them"):
            expect("tools" in self.robot.fields).to(equal(False))

        with it("names the robots' official CDD tool list for its practice work"):
            expect(self.robot.text).to(contain("robot-cdd-tools.md"))

    with context("that a research, review or mechanical card's robot is started as a researcher"):

        with before.all:
            self.researcher = FrontMatter.of_file(ROBOTS / "researcher.md")

        with it("is named researcher, as the hand-out's subagent_type names it"):
            expect(self.researcher.fields.get("name")).to(equal("researcher"))

        with it("runs on a cheaper model"):
            expect(self.researcher.fields.get("model")).to(equal("sonnet"))

        with it("thinks at medium effort"):
            expect(self.researcher.fields.get("effort")).to(equal("medium"))

        with it("can read, search, edit, run a shell and keep its card's steps"):
            tools = [tool.strip() for tool in str(self.researcher.fields.get("tools")).split(",")]
            needed = ["Read", "Grep", "Glob", "Edit", "Write", "Bash", "mcp__plugin_cdd_cdd__item_set_steps", "mcp__plugin_cdd_cdd__item-step_done", "mcp__plugin_cdd_cdd__item_done"]
            expect([tool for tool in needed if tool not in tools]).to(equal([]))

        with it("names the robots' official CDD tool list, and hands practice work back to the lead"):
            expect(self.researcher.text).to(contain("robot-cdd-tools.md"))
