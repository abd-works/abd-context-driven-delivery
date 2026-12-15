"""The words of a step with the marks they carry, as step.link writes a link in them (card 2ddc36cd2d89)."""

from expects import contain, equal, expect, raise_error
from mamba import description, it

from cdd_guidance.practices.stories.model.step_terms import StepTerms, TermNotInStep

MODEL = ".context/domain-model.md#story-map"


def _linked(words: str) -> str:
    return StepTerms(words).linked("story map", MODEL)


with description("the words of a step") as self:
    with it("should link a term where they say it first"):
        expect(_linked("the Lead opens the story map beside another story map")).to(equal(f"the Lead opens the ++[story map]({MODEL})++ beside another story map"))

    with it("should link a term where the step's own words say it, not in code marks or in the name of a column"):
        expect(_linked("`the story map.md` holds <story map> of the story map")).to(equal(f"`the story map.md` holds <story map> of the ++[story map]({MODEL})++"))

    with it("should refuse a term they say in code marks alone"):
        expect(lambda: _linked("the Lead opens `the story map.md`")).to(raise_error(TermNotInStep, contain("do not say story map outside a link, code marks and a column's name")))
