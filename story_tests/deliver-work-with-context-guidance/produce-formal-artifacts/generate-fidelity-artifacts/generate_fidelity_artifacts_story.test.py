# ---
# fidelity: [specification]
# artifact: [story-scenarios]
# format: py
# ---
#
# Generate Fidelity Artifacts, as GWT structure only. Generated from the markdown beside it, which holds the domain
# terms, the evidence and the examples. Each scenario is proven by the specs its story's evidence names.

from __future__ import annotations

from expects import contain, expect

from cdd_guidance.actions.generate.generate import Generate
from harness.agent_tools.tool_call import ToolCall
from space.session import Sessions
from space.session.spec_support.throwaway_project import ThrowawayProject
from story_test import and_, given, scenario, story, then, when


# Seed: the story map whose sub-epic Take Orders the session works on.
TAKE_ORDERS_MAP = "# (E) Sell Books\n\n## (E) Take Orders\n\n### (S) Customer --> Place Order\n"


with story("Generate Fidelity Artifact"):
    with scenario("Refuse a misspelt slug sent alone"):
        with given('the bookshop session works on Stories'):
            pass
        with when('Claude Code generates with guidance stories_story_map'):
            pass
        with then('the call is refused, saying no practice or fidelity has the slug stories_story_map'):
            pass
        with and_('the refusal lists stories-story-map among the slugs there are'):
            pass
    with scenario("Run prose once as text"):
        with given('the bookshop session works on Stories'):
            pass
        with when('Claude Code generates with guidance write the story map'):
            pass
        with then('the answer holds write the story map'):
            pass
    with scenario("Work on the practice a mapping names by its slug"):
        with given('the bookshop session works on Stories'):
            pass
        with when('Claude Code generates with the guidance mapping {toolset: stories, fidelity: story_map}'):
            pass
        with then('the answer holds the rules of stories-story-map'):
            pass
    with scenario("Refuse a mapping that names no toolset"):
        with given('the bookshop session works on Stories'):
            pass
        with when('Claude Code generates with the guidance mapping {foo: bar}'):
            pass
        with then('{foo: bar} is refused, saying a mapping names its practice in toolset'):
            pass
        with and_('the refusal lists stories-story-map among the slugs there are'):
            pass
    with scenario("Name the areas the session works in"):
        with given("the session's primary area of change holds the sub-epic Take Orders, at ++sell-books/take-orders++"):
            self.project = ThrowawayProject()
            story_map = self.project.root / ".context" / "story-map.md"
            story_map.parent.mkdir(exist_ok=True)
            story_map.write_text(TAKE_ORDERS_MAP, encoding="utf-8")
            Sessions(self.project.root).current().add_to_area("primary_area_of_change", "stories", ["sell-books/take-orders"])
        with when("Claude Code generates with guidance ++stories-story-map++"):
            # Generate.for_call -> SessionBrief.session_context -> SessionFilter.areas
            generate = Generate().for_call(ToolCall({}, self.project.root))
            self.told = generate.session_context
        with then("the answer names ++sell-books/take-orders++ as the primary area of change, where the work is written"):
            expect(self.told).to(contain("- Primary area of change, where the work is written: stories `sell-books/take-orders`"))
        with and_("the answer says to put a node written outside the areas in one with session.add_to_area"):
            expect(self.told).to(contain("put it in one with `session.add_to_area`"))
            self.project.close()
