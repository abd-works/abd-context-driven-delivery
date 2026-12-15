"""Toggle Practices And Patterns: the shared scenarios the Python tiers replay.

Scenarios: toggle_practices_and_patterns_story.test.md beside this file.

Moved on 2026-12-07 from review-generated-work-in-file-viewer/explore-graph-in-files-app/explore-graph-in-files-app.story.shared.py, whose notes follow.

Explore Graph In Files App: the shared scenarios the Python tiers replay.

Scenarios: story_tests/interact-with-knowledge-graph-using-ui-components/explore-content-with-practice-explorer/render-practice-graph-in-practice-explorer/
explore_graph_in_files_app_story.test.md. Map: .context/story-map.md, (E) Explore Graph In Files App.

Steps reach the session only through the namespace a tier hands them (`world.Ticket`), so the domain spec and the cdd
tools spec replay the same steps. Only the scenarios built so far are here: Expand Practice Tree In Files App, Follow
Relationships Under Node In Files App, Filter Graph By Node Type And Connector In Files App, Apply Pattern Overlays In
Files App and Open Calls Across Files In Files App. Covered by the Files app's own specs (`space/guidance_panel/app/shared/files/files-graph.spec.ts`),
not here, because only the page shows them: each node's kind mark, the load steps while the graph reads, and a call
opened in place in the source view. The Thens below check what the session answers the page for each.
"""

from __future__ import annotations

from expects import equal, expect
from space.kanban.story_test import SharedStories
from space.kanban.graph_view_examples import TICKET_CODE
from space.kanban.graph_view_rule_examples import (
    CHECKOUT_FLOW_WITH_DDD,
    LERN,
    LERN_DOMAIN_TIER_RULES,
    LISTED_WITH_DOMAIN_TIER,
    TICKET_DOMAIN_TIER,
    rule_slugs_on,
    seed_checkout_flow_with_both_tickets,
)

shared_stories = SharedStories("Toggle Practices And Patterns")


@shared_stories.scenario("Toggle Practices And Patterns", "The Knowledge Graph app shows the overlays the session chose")
def _(s):
    @s.given("checkout-flow's session has the LERN overlay chosen on the chat bar")
    def _(world):
        seed_checkout_flow_with_both_tickets(world)
        world.Ticket.load(CHECKOUT_FLOW_WITH_DDD.name).choose_overlays(overlays=[LERN])

    @s.when("the Person opens the Knowledge Graph app")
    def _(world):
        world.on_typescript = rule_slugs_on(world, "Ticket", TICKET_DOMAIN_TIER, LISTED_WITH_DOMAIN_TIER)
        world.on_python = rule_slugs_on(world, "Ticket", TICKET_CODE, LISTED_WITH_DOMAIN_TIER)

    @s.then("Ticket in ticket.ts carries LERN's Domain tier rules among its rules, but Ticket in ticket.py carries none")
    def _(world):
        expect((world.on_typescript.issuperset(LERN_DOMAIN_TIER_RULES), world.on_python & set(LERN_DOMAIN_TIER_RULES))).to(equal((True, set())))


@shared_stories.scenario("Toggle Practices And Patterns", "An overlay taken off leaves the Knowledge Graph app")
def _(s):
    @s.given("the Knowledge Graph app shows checkout-flow's graph with LERN applied")
    def _(world):
        seed_checkout_flow_with_both_tickets(world)
        world.Ticket.load(CHECKOUT_FLOW_WITH_DDD.name).choose_overlays(overlays=[LERN])
        world.before = rule_slugs_on(world, "Ticket", TICKET_DOMAIN_TIER, LISTED_WITH_DOMAIN_TIER)

    @s.when("the Person takes LERN off the session")
    def _(world):
        world.chips = world.data_of(world.Ticket.load(CHECKOUT_FLOW_WITH_DDD.name).choose_overlays(overlays=[]))

    @s.then("the LERN rules on Ticket in ticket.ts leave the Knowledge Graph app")
    def _(world):
        after = rule_slugs_on(world, "Ticket", TICKET_DOMAIN_TIER, LISTED_WITH_DOMAIN_TIER)
        expect((world.before.issuperset(LERN_DOMAIN_TIER_RULES), after & set(LERN_DOMAIN_TIER_RULES))).to(equal((True, set())))

    @s.then("the chat bar's LERN chip shows off")
    def _(world):
        expect({chip["pattern"]: chip["is_chosen"] for chip in world.chips}[LERN]).to(equal(False))
