from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, describe, it

from harness.markdown.front_matter import FrontMatter

ROBOTS = Path(__file__).parent / "robots"


with describe("the agents the hand-out starts robots as"):

    with context("that a strategic card's robot is started as a strategic robot"):

        with before.all:
            self.strategic = FrontMatter.of_file(ROBOTS / "strategic-robot.md")

        with it("is named strategic-robot, as the hand-out's subagent_type names it"):
            expect(self.strategic.fields.get("name")).to(equal("strategic-robot"))

        with it("runs on the strongest model"):
            expect(self.strategic.fields.get("model")).to(equal("opus"))

        with it("thinks at high effort"):
            expect(self.strategic.fields.get("effort")).to(equal("high"))

        with it("keeps every tool, the CDD practice tools among them"):
            expect("tools" in self.strategic.fields).to(equal(False))

        with it("names the robots' official CDD tool list for its practice work"):
            expect(self.strategic.text).to(contain("robot-cdd-tools.md"))

    with context("that a tactical card's robot is started as a tactical robot"):

        with before.all:
            self.tactical = FrontMatter.of_file(ROBOTS / "tactical-robot.md")

        with it("is named tactical-robot, as the hand-out's subagent_type names it"):
            expect(self.tactical.fields.get("name")).to(equal("tactical-robot"))

        with it("runs on a cheaper model"):
            expect(self.tactical.fields.get("model")).to(equal("sonnet"))

        with it("thinks at medium effort"):
            expect(self.tactical.fields.get("effort")).to(equal("medium"))

        with it("can read, search, edit, run a shell and keep its card's steps"):
            tools = [tool.strip() for tool in str(self.tactical.fields.get("tools")).split(",")]
            needed = ["Read", "Grep", "Glob", "Edit", "Write", "Bash", "mcp__plugin_cdd_cdd__item_set_steps", "mcp__plugin_cdd_cdd__item-step_done", "mcp__plugin_cdd_cdd__item_done"]
            expect([tool for tool in needed if tool not in tools]).to(equal([]))

        with it("names the robots' official CDD tool list, and hands practice work back to the lead"):
            expect(self.tactical.text).to(contain("robot-cdd-tools.md"))
