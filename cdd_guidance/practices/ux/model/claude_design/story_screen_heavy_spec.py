"""Mamba spec for a story's prototype screen with its script run by Node: the position it shows for the step group on
show, an outline row taking the outline's positions, and a press moving the explorer to the next step group. Heavy: runs
Node."""

import json
import re
import shutil
import subprocess

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ux.model.claude_design.story_screen import StoryScreen, WrittenMarkup


RUN = """
class DCLogic { constructor() { this.props = {}; this.state = null; } setState(next) { this.state = Object.assign({}, this.state || {}, next); } forceUpdate() {} }
const Component = new Function('DCLogic', SCRIPT + '; return Component;')(DCLogic);
const screen = new Component();
const moves = [];
screen.props = Object.assign({ go: (...to) => moves.push(to) }, PROPS);
screen.state = screen.fromFixture({ planRepository: { plans: 4 } }, '', {}, '', BOUND);
const vals = screen.renderVals();
vals.advance({ target: { closest: (selector) => PRESSED } });
setTimeout(() => console.log(JSON.stringify({ position: vals.position, moves, cart: vals.cart ?? null, credentials: vals.credentials ?? null,
  bound: vals.bound, repositories: vals.repositories, go: typeof vals.go })), 5);
"""


BOUND = {"cart": {"plan": "Ace"}, "credentials": {"email": "sam@example.com"}}


def _props(story: str, scenario: str, step_index: int, scenario_path: str = "choose-lines/add-line-to-cart/add-one-more-line", row: int = -1) -> dict:
    """The props the explorer hands the screen: the story and scenario by name and by path, the outline row's place
    (-1 for none), and the step group's place."""
    return {"story": story, "storyId": "choose-lines/add-line-to-cart", "scenario": scenario, "scenarioId": scenario_path, "row": row, "stepIndex": step_index}


def run(script, props, pressed="({})", bound=None):
    code = (RUN.replace("SCRIPT", repr(script)).replace("PROPS", json.dumps(props)).replace("PRESSED", pressed)
            .replace("BOUND", json.dumps(BOUND if bound is None else bound)))
    node = subprocess.run([shutil.which("node") or "node", "-e", code], capture_output=True, text=True, check=True)
    return json.loads(node.stdout)


with description("a story's prototype screen, run") as self:
    with before.all:
        html = StoryScreen(
            title="Add Line To Cart",
            story="Add Line To Cart",
            markup=WrittenMarkup(head="", body="<main></main>"),
            positions={"choose-lines/add-line-to-cart/add-one-more-line": [{"page": "plans"}, {"page": "cart"}],
                       "choose-lines/add-line-to-cart/add-a-line-with-plan": [{"page": "plans"}, {"page": "cart", "sheet": "plan"}],
                       "choose-lines/add-line-to-cart/add-a-line-with-plan/1": [{"page": "plans"}, {"page": "plans", "error": "unsold"}]},
            story_position={"page": "home"},
        ).html
        self.script = re.search(r"data-dc-script[^>]*>(.*)</script>", html, re.S).group(1)

    with context("with the objects a scenario bound"):
        with it("should hand the markup each one under its own name"):
            shown = run(self.script, _props("Add Line To Cart", "Add one more line", 0))
            expect((shown["cart"], shown["credentials"])).to(equal(({"plan": "Ace"}, {"email": "sam@example.com"})))

        with it("should hand the markup all of them at once, with the repositories its Givens filled and the explorer's go"):
            shown = run(self.script, _props("Add Line To Cart", "Add one more line", 0))
            expect((shown["bound"], shown["repositories"], shown["go"])).to(equal((BOUND, {"planRepository": {"plans": 4}}, "function")))

        with it("should hand the markup none when the scenario bound none"):
            shown = run(self.script, _props("Sign In", "Sign in", 0), bound={})
            expect((shown["cart"], shown["bound"])).to(equal((None, {})))

    with context("on a scenario's step group"):
        with it("should show the position for that group's stepIndex"):
            shown = run(self.script, _props("Add Line To Cart", "Add one more line", 1))
            expect(shown["position"]).to(equal({"page": "cart"}))

        with it("should keep the last position past the scenario's last group"):
            shown = run(self.script, _props("Add Line To Cart", "Add one more line", 5))
            expect(shown["position"]).to(equal({"page": "cart"}))

    with context("on an outline's example row that keeps no positions of its own"):
        with it("should take the outline's positions, found by the outline's path"):
            shown = run(self.script, _props("Add Line To Cart", "Add a line with Atlas", 1, "choose-lines/add-line-to-cart/add-a-line-with-plan", 0))
            expect(shown["position"]).to(equal({"page": "cart", "sheet": "plan"}))

    with context("on an outline's example row that keeps positions of its own"):
        with it("should take the row's positions, found by the outline's path and the row's place"):
            shown = run(self.script, _props("Add Line To Cart", "Add a line with Zephyr", 1, "choose-lines/add-line-to-cart/add-a-line-with-plan", 1))
            expect(shown["position"]).to(equal({"page": "plans", "error": "unsold"}))

    with context("on a scenario named like one it keeps positions for, at another path"):
        with it("should show the story's position"):
            shown = run(self.script, _props("Add Line To Cart", "Add one more line", 0, "choose-lines/add-line-to-cart/add-one-more-line-again"))
            expect(shown["position"]).to(equal({"page": "home"}))

    with context("on a scenario it keeps no positions for"):
        with it("should show the story's position"):
            shown = run(self.script, _props("Add Line To Cart", "Remove a line", 0, "choose-lines/add-line-to-cart/remove-a-line"))
            expect(shown["position"]).to(equal({"page": "home"}))

    with context("when a button is pressed"):
        with it("should move the explorer to the next step group before the scenario's last outcome, by path and place"):
            shown = run(self.script, _props("Add Line To Cart", "Add one more line", 0), pressed="({})")
            expect(shown["moves"]).to(equal([["choose-lines/add-line-to-cart", "choose-lines/add-line-to-cart/add-one-more-line", -1, 1]]))

        with it("should stay at the scenario's last outcome"):
            shown = run(self.script, _props("Add Line To Cart", "Add one more line", 1), pressed="({})")
            expect(shown["moves"]).to(equal([]))

    with context("when the press lands on no button or link"):
        with it("should leave the explorer where it is"):
            shown = run(self.script, _props("Add Line To Cart", "Add one more line", 0), pressed="null")
            expect(shown["moves"]).to(equal([]))
