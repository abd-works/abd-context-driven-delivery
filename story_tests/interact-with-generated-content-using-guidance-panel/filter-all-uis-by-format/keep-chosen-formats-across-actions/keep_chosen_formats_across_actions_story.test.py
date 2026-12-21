from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import equal, expect

from guidance_page_project import GuidancePageProject, formats_chosen, write_checkout_flow
from story_test import and_, given, scenario, story, then, when

# Epic: Filter All UIs By Format

PICKED = ["diagram", "markdown", "code"]
ACTIONS = ["render", "sketch", "iterate", "document"]

def open_panel() -> GuidancePageProject:
    page = GuidancePageProject()
    write_checkout_flow(page.repository)
    return page


def open_with_every_format() -> GuidancePageProject:
    """checkout-flow with Specification chosen beside Discovery, whose scenarios offer code, and its three formats picked."""
    page = open_panel()
    page.press("stage", "specification")
    for label in PICKED:
        if label not in formats_chosen(page.guidance()):
            page.press("format", label)
    return page


def written(guidance: dict, action: str) -> list[str]:
    """The formats the command of action names, by their chips' names."""
    named = guidance["commands"][action].split(" format=")[1].split(",")
    formats = guidance["formats"]
    return [name for name in formats["names"] if set(named) & {used for format in formats["every"] if format["name"] == name for used in format["used"]}]


# Story: Keep Chosen Formats Across Actions
# Actor: Chat Bar
with story("Keep Chosen Formats Across Actions"):
    with scenario("The picked formats stay picked when the action changes"):
        with given("++checkout-flow++ is the active ticket"):
            self.page = open_with_every_format()
        with and_("the diagram, markdown and code formats are picked for its fidelity"):
            expect(sorted(formats_chosen(self.page.guidance()))).to(equal(sorted(PICKED)))
        with when("the Person switches the band's action from generate to ${action}"):
            # the chat bar runs the command the selection holds for the action it shows
            self.guidance = self.page.guidance()
        with then("the diagram, markdown and code formats stay picked"):
            expect(sorted(formats_chosen(self.guidance))).to(equal(sorted(PICKED)))
        with and_("${action} writes those formats"):
            expect({action: sorted(written(self.guidance, action)) for action in ACTIONS}).to(equal({action: sorted(PICKED) for action in ACTIONS}))

    with scenario("Turning a format off applies to every later action"):
        with given("the diagram, markdown and code formats are picked"):
            self.page = open_with_every_format()
        with when("the Person turns the code format off"):
            self.page.press("format", "code")
        with then("generate, render, sketch, iterate and document all write diagram and markdown only"):
            guidance = self.page.guidance()
            expect({action: sorted(written(guidance, action)) for action in ["generate", *ACTIONS]}).to(equal({action: ["diagram", "markdown"] for action in ["generate", *ACTIONS]}))
