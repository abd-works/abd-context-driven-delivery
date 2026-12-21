"""Choose Session Practices And Overlays In Chat Bar: the shared scenarios the Python tiers replay for the
pattern overlays a session chooses from the chat bar.

Scenarios: story_tests/move-work-forward-from-chat-bar/choose-session-practices-and-overlays-in-chat-bar/
choose_session_practices_and_overlays_in_chat_bar_story.test.md (List Available Patterns, Choose Graph Overlays, Display
Overlay Icons).
Map: .context/story-map.md#e-choose-session-practices-and-overlays-in-chat-bar.

Steps reach the ticket only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd tools
spec replay the same steps. Display Overlay Icons is drawn by the chat bar's TypeScript, whose story tests were removed
(commit 8c56ab052); its icons come from the overlay choices the Thens here assert.
"""

from __future__ import annotations

import json
from pathlib import Path

from expects import contain, equal, expect

from space.kanban.session_board_examples import CHECKOUT_FLOW
from space.kanban.story_test import SharedStories, refusal_of

shared_stories = SharedStories("Choose Session Practices And Overlays In Chat Bar")

# Seed: the patterns folder. A folder defines a pattern when it holds the pattern's own guidance, {name}.md, and the chat
# bar shows each pattern with the first and last letter of its name. They are read from the folder, so a pattern added
# there is expected here without editing this story.
PATTERNS_FOLDER = Path(__file__).resolve().parents[3] / "cdd_guidance" / "patterns"


def patterns_in_folder() -> list[tuple[str, str]]:
    names = sorted(folder.name for folder in PATTERNS_FOLDER.iterdir() if (folder / f"{folder.name}.md").is_file())
    return [(name, f"{name[0]}{name[-1]}".upper()) for name in names]


# Interaction: the patterns a person chooses, and a name that is no pattern.
LERN = "lern_domain_driven"
ARCHITECTURE = "cdd_architecture"
NO_PATTERN = "astrology"


def chosen_in(choices: list[dict]) -> list[str]:
    return [choice["pattern"] for choice in choices if choice["is_chosen"]]


def overlays_kept_by(world, seed) -> list[str]:
    return json.loads((world.project.sessions / seed.name / "session.json").read_text(encoding="utf-8")).get("overlays", [])


@shared_stories.scenario("List Available Patterns", "Offer every pattern the patterns folder holds")
def _(s):
    @s.given("checkout-flow's session has chosen no overlays")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_guidelines(*(name for name, _ in patterns_in_folder()))

    @s.when("the chat bar asks checkout-flow for its overlay choices")
    def _(world):
        world.choices = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).overlay_choices())

    @s.then("it receives one choice per pattern in name order, each with its overlay icon")
    def _(world):
        expect([(choice["pattern"], choice["icon"]) for choice in world.choices]).to(equal(patterns_in_folder()))

    @s.and_("none of them is chosen")
    def _(world):
        expect(chosen_in(world.choices)).to(equal([]))


@shared_stories.scenario("List Available Patterns", "Leave out a folder that defines no pattern")
def _(s):
    @s.given("the patterns folder also holds domain_driven_stack, which defines no pattern of its own")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.when("the chat bar asks checkout-flow for its overlay choices")
    def _(world):
        world.choices = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).overlay_choices())

    @s.then("domain_driven_stack is not among them")
    def _(world):
        expect([choice["pattern"] for choice in world.choices]).not_to(contain("domain_driven_stack"))
