"""The module a base given to a Python class is imported from when no file of the project declares it nor imports it
(card 09de17709a21)."""

from mamba import description, context, it
from expects import equal, expect

from cdd_guidance.practices.clean_engineering.model.base_imports import typing_module_of


with description("the module of a base no file of the project gives"):
    with context("that typing declares"):
        with it("should be typing"):
            expect(typing_module_of("TypedDict")).to(equal("typing"))

    # hasattr(typing, name) is true for each name typing only imports for itself.
    with context("that typing only imports for itself"):
        with it("should be none"):
            expect({name: typing_module_of(name) for name in ("ABCMeta", "defaultdict", "re", "sys")}).to(
                equal({"ABCMeta": "", "defaultdict": "", "re": "", "sys": ""})
            )
