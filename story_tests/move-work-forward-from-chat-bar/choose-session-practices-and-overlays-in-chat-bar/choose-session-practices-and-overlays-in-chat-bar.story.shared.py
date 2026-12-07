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


@shared_stories.scenario("List Available Patterns", "Offer every pattern the patterns folder holds")  # id:st-6few8s id:sc-cfv69w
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


@shared_stories.scenario("List Available Patterns", "Leave out a folder that defines no pattern")  # id:st-6few8s id:sc-2z6rya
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


@shared_stories.scenario("Choose Graph Overlays", "Choose a pattern as the session's overlay")  # id:st-j4whq9 id:sc-nz9r3w
def _(s):
    @s.given("checkout-flow's session has chosen no overlays")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.when("the Person chooses lern_domain_driven as an overlay of checkout-flow")
    def _(world):
        world.choices = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).choose_overlays(overlays=[LERN]))

    @s.then("checkout-flow's overlay choices show lern_domain_driven chosen")
    def _(world):
        expect(chosen_in(world.choices)).to(equal([LERN]))

    @s.and_("checkout-flow's session.json keeps lern_domain_driven among its overlays")
    def _(world):
        expect(overlays_kept_by(world, CHECKOUT_FLOW)).to(equal([LERN]))


@shared_stories.scenario("Choose Graph Overlays", "Choose a second pattern beside the first")  # id:st-j4whq9 id:sc-944qxp
def _(s):
    @s.given("checkout-flow's session has chosen lern_domain_driven")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session_fields(CHECKOUT_FLOW, overlays=[LERN])

    @s.when("the Person also chooses cdd_architecture")
    def _(world):
        world.choices = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).choose_overlays(overlays=[LERN, ARCHITECTURE]))

    @s.then("checkout-flow's overlay choices show lern_domain_driven and cdd_architecture chosen")
    def _(world):
        expect(chosen_in(world.choices)).to(equal([ARCHITECTURE, LERN]))


@shared_stories.scenario("Choose Graph Overlays", "Take a chosen pattern out")  # id:st-j4whq9 id:sc-7n1fzf
def _(s):
    @s.given("checkout-flow's session has chosen lern_domain_driven and cdd_architecture")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.project.seed_session_fields(CHECKOUT_FLOW, overlays=[LERN, ARCHITECTURE])

    @s.when("the Person takes lern_domain_driven out of checkout-flow's overlays")
    def _(world):
        world.choices = world.data_of(world.Ticket.load(CHECKOUT_FLOW.name).choose_overlays(overlays=[ARCHITECTURE]))

    @s.then("checkout-flow's overlay choices show only cdd_architecture chosen")
    def _(world):
        expect(chosen_in(world.choices)).to(equal([ARCHITECTURE]))


@shared_stories.scenario("Choose Graph Overlays", "Apply the chosen overlays to the session's graph")  # id:st-j4whq9 id:sc-g7va9k
def _(s):
    @s.given("checkout-flow's session has its graph open with no overlays")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)
        world.ticket = world.Ticket.load(CHECKOUT_FLOW.name)
        world.graph = world.ticket.session.graph

    @s.when("the Person chooses lern_domain_driven as an overlay of checkout-flow")
    def _(world):
        world.ticket.choose_overlays(overlays=[LERN])

    @s.then("checkout-flow's graph applies lern_domain_driven")
    def _(world):
        expect([pattern.pattern for pattern in world.graph.applied_patterns.patterns]).to(equal([LERN]))


@shared_stories.scenario("Choose Graph Overlays", "Refuse a name that is no pattern")  # id:st-j4whq9 id:sc-zl943u
def _(s):
    @s.given("checkout-flow's session has chosen no overlays")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.when("the Person chooses astrology as an overlay of checkout-flow")
    def _(world):
        world.refused = refusal_of(lambda: world.Ticket.load(CHECKOUT_FLOW.name).choose_overlays(overlays=[NO_PATTERN]))

    @s.then("the choice is refused, naming astrology as no pattern")
    def _(world):
        expect(str(world.refused)).to(contain(f"{NO_PATTERN} is no pattern"))

    @s.but_("checkout-flow's overlays are not changed")
    def _(world):
        expect(overlays_kept_by(world, CHECKOUT_FLOW)).to(equal([]))
