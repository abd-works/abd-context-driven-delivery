"""A story's Background on the lines of a scenarios file, its givens written in each way a scenarios file is read in."""

from expects import equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.markdown.section_lines import SectionLines

HEAD, TAIL = "## Story: Buy\n\n### Background\n\n", "\n#### Scenario: One\n\n*Given* a hat\n"
SET_UP = "\n```realization\nshop = 1\nclerk = 1\n```\n"


def _after(givens: str, edit: str, *arguments) -> str:
    """givens, those of the Background, as edit leaves them."""
    lines = SectionLines(HEAD + givens + TAIL, 1)
    getattr(lines.background_at(3), edit)(*arguments)
    assert lines.text.endswith(TAIL), lines.text
    return lines.text[: -len(TAIL)].removeprefix(HEAD)

TOGETHER = "*Given* a Shop  \n*Given* a Clerk\n" + SET_UP
BULLETS = "- Given a Shop\n  - And a till\n- Given a Clerk\n"
PARTED = "The Shop of the old town.\n\n*Given* a Shop\n\n| book | price |\n| --- | --- |\n| Tales | 5 |\n\n*And* a till\n\n*Given* a Clerk\n"

with description("the givens of a Background in a scenarios file") as self:
    with context("with one realization block under them all"):

        with it("should take a new given above the block"):
            expect(_after(TOGETHER, "given_put", 1, "Given", "a shelf")).to(equal("*Given* a Shop  \n*Given* a Clerk  \n*Given* a shelf\n" + SET_UP))

        with it("should keep the block until the last of them goes"):
            expect(_after(TOGETHER, "givens_taken", 1, 1)).to(equal("*Given* a Shop\n" + SET_UP))

    with context("with a realization block each"):
        with it("should lose the block of the one taken out alone"):
            one, other = "*Given* a Shop\n\n```realization\nshop = 1\n```\n", "\n*Given* a Clerk\n\n```realization\nclerk = 1\n```\n"
            expect(_after(one + other, "givens_taken", 1, 1)).to(equal(one))

    with context("written as bullets"):

        with it("should be reworded, added to and taken out as bullets"):
            expect(_after(BULLETS, "given_said", 1, "two tills")).to(equal(BULLETS.replace("a till", "two tills")))
            expect(_after(BULLETS, "given_put", 2, "Given", "a shelf")).to(equal(BULLETS + "- Given a shelf\n"))
            expect(_after(BULLETS, "givens_taken", 0, 2)).to(equal("- Given a Clerk\n"))

    with context("parted by blank lines, and a table under one"):

        with it("should all go with their Background, its table too, and leave what a person wrote beside them"):
            text = HEAD + PARTED + TAIL
            lines = SectionLines(text, 1)
            lines.background_at(3).taken()
            expect(lines.text).to(equal("## Story: Buy\n\nThe Shop of the old town.\n" + TAIL))

        with it("should lose the one taken out, with its table"):
            expect(_after(PARTED, "givens_taken", 0, 2)).to(equal("The Shop of the old town.\n\n*Given* a Clerk\n"))
