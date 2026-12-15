"""Which line of a story map an epic's estimate is written on, told from the bullets of a person's own that say approx
(card 9b99bbcde8f2)."""

from expects import equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.estimate_line import estimate_on
from cdd_guidance.practices.stories.model.markdown.map_reading import estimate_places

READERS, WRAP = "* approx 200 readers a day look and never buy", "* approx 3 more stories (gift wrap)"


def _estimate_of(*lines: str) -> str:
    """The line the estimate of the epic Fill Cart is written on, among lines under its heading; empty when on none."""
    text = ["# (E) Sell Books", "## (E) Fill Cart", *lines, "## (E) Pay", "### (S) Customer --> Pay By Card", "* approx 1 more story"]
    places = estimate_places(text)
    return text[places[1]] if 1 in places else ""


with description("the estimate of an epic"):
    with it("should be the approx line under its own heading"):
        expect(_estimate_of("", WRAP, "", "### (S) Customer --> Browse Books")).to(equal(WRAP))

    with it("should be the approx line after its last story"):
        expect(_estimate_of("### (S) Customer --> Browse Books", "", WRAP, "")).to(equal(WRAP))

    with it("should be no approx line under an earlier story"):
        expect(_estimate_of("### (S) Customer --> Browse Books", READERS, "### (S) Customer --> Empty Cart")).to(equal(""))
        expect(_estimate_of("### (S) Customer --> Browse Books", READERS, "### (S) Customer --> Empty Cart", WRAP)).to(equal(WRAP))

    with it("should be the last of two after its last story"):
        expect(_estimate_of("### (S) Customer --> Browse Books", READERS, "* approx 4 sprints")).to(equal("* approx 4 sprints"))

    with it("should be the one that counts stories, where one under its heading does not"):
        expect(_estimate_of(READERS, "### (S) Customer --> Browse Books", WRAP)).to(equal(WRAP))

    with it("should be none in a section of the person's own"):
        expect(_estimate_of("### (S) Customer --> Browse Books", "#### What we know", WRAP)).to(equal(""))

    with context("with a sub-epic and a story of its own after it"):
        with it("should be the line after that story, the sub-epic's the one after the sub-epic's own"):
            text = ["# (E) Sell Books", "## (E) Pay", "### (S) Customer --> Pay By Card", "* approx 2 stories", "## (S) Customer --> Browse Books", "* approx 9 stories"]
            expect(estimate_places(text)).to(equal({0: 5, 1: 3}))

    with it("should be read when it says approx alone"):
        expect(estimate_on("* approx")).to(equal("approx"))
