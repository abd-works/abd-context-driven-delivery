from expects import equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.declared_names import BraceDeclaredNames, PythonDeclaredNames

_CONTINUED = 'with story("Add Book To Cart"):\n    with scenario("Add one book"):\n        with when("the Customer adds Tiny Tales"):\n            pass\n        with and_("the Clerk packs it"):\n            pass\n'


def _python(head: str) -> str:
    """The story test under head, its names declared for the And its last lines were written with."""
    text = head + _CONTINUED
    last = len(text.splitlines())
    return PythonDeclaredNames(text, last - 1, last).text


def _typescript(head: str, callback: str, step: str) -> str:
    """The story test under head whose scenario takes callback, its names declared for step, written last in it."""
    text = f'{head}\nstory("Add Book To Cart", () => {{\n  scenario("a => b (one)", {callback} => {{\n    {step}("the Cart total is 5", () => {{\n    }});\n  }});\n}});\n'
    return BraceDeclaredNames(text, 4, 5).text


with description("The names a story test calls on the lines an edit wrote (card 00559e4dcf67)"):
    with context("in Python"):
        with it("should be imported from the step library, each in its place by the alphabet"):
            given = "from __future__ import annotations\n\nfrom space.kanban.story_test import scenario, story, when  # noqa: E402\n\n"
            expect(_python(given)).to(equal(given.replace("import scenario", "import and_, scenario") + _CONTINUED))

        with it("should be imported among the names of an import in brackets over several lines"):
            given = "from story_test import (\n    scenario,  # one\n    story,\n    when,\n)\n\n"
            expect(_python(given)).to(equal(given.replace("    scenario", "    and_, scenario") + _CONTINUED))

        with it("should leave a file that declares them another way as it is"):
            heads = ["from story_test import *\n\n", "from story_test import scenario, story, when\nfrom steps import and_\n\n", "from story_test import scenario, story, when\n\n\ndef and_(words):\n    return words\n\n\n"]
            expect([_python(head) for head in heads]).to(equal([head + _CONTINUED for head in heads]))

    with context("in TypeScript"):
        with it("should be imported from the step library, and no other import changed"):
            head = 'import type { StepFn } from "../../story-test";\nimport { books } from "../examples";\nimport { scenario, story } from "../../story-test";\n'
            block = 'story("Add Book To Cart", () => {\n  background("each", ({ given }) => {\n  });\n});\n'
            expect(BraceDeclaredNames(head + block, 5, 6).text).to(equal(head.replace("{ scenario", "{ background, scenario") + block))

        with it("should be taken by the callback of the scenario that calls the step, in the order of the phases"):
            head = 'import { scenario, story } from "../../story-test";'
            expect([_typescript(head, taken, step) for taken, step in (("({ when })", "then"), ("({ when, then }: ScenarioSteps)", "given"))]).to(equal([
                _typescript(head, taken, step) for taken, step in (("({ when, then })", "then"), ("({ given, when, then }: ScenarioSteps)", "given"))
            ]))

        with it("should be taken by a callback that took nothing"):
            head = 'import { scenario, story } from "../../story-test";'
            expect(_typescript(head, "()", "when")).to(equal(_typescript(head, "({ when })", "when")))

        with it("should leave a callback that takes its steps as one object as it is"):
            head = 'import { scenario, story } from "../../story-test";\nconst { when } = steps;'
            expect([taken in _typescript(head, taken, "when") for taken in ("(steps)", "()")]).to(equal([True, True]))
