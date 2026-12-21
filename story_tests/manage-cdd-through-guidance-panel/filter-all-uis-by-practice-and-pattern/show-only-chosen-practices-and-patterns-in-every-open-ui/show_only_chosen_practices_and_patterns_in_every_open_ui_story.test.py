from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(next(folder for folder in Path(__file__).resolve().parents if folder.name == "story_tests")))

from expects import contain, equal, expect

from guidance_page_project import STORY_MAP, GuidancePageProject, write_checkout_flow
from space.kanban.knowledge_graph_examples import BILLING_REPORT, CHECKOUT_FLOW, EVERY_PRACTICE
from space.kanban.knowledge_graph_tiers import DomainTier
from story_test import and_, given, pending, scenario, story, then, when

# Epic: Filter All UIs By Practice And Pattern
# A ticket's graph widget opens the guidance page on the ticket's worktree, where the ticket's session is the open one, so
# the graph its panes show is the ticket's session graph (ticket.session.graph); the board header opens it on the board's
# own project (EditorAppClient.openOn, space/kanban/app/src/kanban/board/editor-app-client.ts). The steps here load the
# graph that page shows, on the sessions and the board themselves. What the page then draws, each pane keeping to the
# practices the guidance panel has on, is proven in a real browser by
# show-only-chosen-practices-and-patterns.story.ui_e2e_spec.py beside this file, as the walk of 2026-12-19 did it.
# Model: harness/.context/editor-apps/.context/editor-apps-model.md#graph-extended.
# The files the File Explorer lists are the session's answer (FileListing, space/session/practices/file_listing.py), so
# the steps of "Every practice turned off lists no file of a practice" make the calls the panel and the File Explorer make.

NOTES = "notes.md"


def practices_of_graph(ticket: str) -> list[str]:
    """The practices whose trees the graph shows, opened on ticket's session as its graph widget opens it (main for the
    board header), once billing-report and checkout-flow are seeded with their practices."""
    tier = DomainTier()
    world = tier.open()
    try:
        BILLING_REPORT.seed_into(world.project)
        CHECKOUT_FLOW.seed_into(world.project)
        graph = world.board().placement.ticket(ticket).session.graph
        graph.load_practice_roots(world.app_call())
        return list(graph.inventory().practices)
    finally:
        tier.close(world)


# Story: Show Only Chosen Practices And Patterns In Every Open UI
# Actor: Person
with story("Show Only Chosen Practices And Patterns In Every Open UI"):
    with scenario("The graph shows only the practices of what it was opened from | billing-report's graph widget | Stories, DDD"):
        with given("billing-report has Stories and DDD enabled"):
            pass
        with and_("checkout-flow has Stories, UX and Clean Engineering enabled"):
            pass
        with when("the Person opens the knowledge graph from billing-report's graph widget"):
            self.shown = practices_of_graph(BILLING_REPORT.name)
        with then("the graph shows the Stories, DDD trees"):
            expect(self.shown).to(contain(*BILLING_REPORT.practices))
        with and_("it shows no tree of a practice not listed"):
            expect(self.shown).to(equal(list(BILLING_REPORT.practices)))

    with scenario("The graph shows only the practices of what it was opened from | checkout-flow's graph widget | Stories, UX, Clean Engineering"):
        with given("billing-report has Stories and DDD enabled"):
            pass
        with and_("checkout-flow has Stories, UX and Clean Engineering enabled"):
            pass
        with when("the Person opens the knowledge graph from checkout-flow's graph widget"):
            self.shown = practices_of_graph(CHECKOUT_FLOW.name)
        with then("the graph shows the Stories, UX, Clean Engineering trees"):
            expect(self.shown).to(contain(*CHECKOUT_FLOW.practices))
        with and_("it shows no tree of a practice not listed"):
            expect(self.shown).to(equal(list(CHECKOUT_FLOW.practices)))

    with scenario("The graph shows only the practices of what it was opened from | the board header | Stories, DDD, UX, Clean Engineering, BDD"):
        with given("billing-report has Stories and DDD enabled"):
            pass
        with and_("checkout-flow has Stories, UX and Clean Engineering enabled"):
            pass
        with when("the Person opens the knowledge graph from the board header"):
            self.shown = practices_of_graph("main")
        with then("the graph shows the Stories, DDD, UX, Clean Engineering, BDD trees"):
            expect(self.shown).to(contain(*EVERY_PRACTICE))
        with and_("it shows no tree of a practice not listed"):
            expect(self.shown).to(equal(list(EVERY_PRACTICE)))

    with scenario("A practice turned off leaves every open pane"):
        pending("The page decides it, from the trees it holds and with no read: panel/apps/guidance_panel/shared/files/files-graph.spec.ts 'Show Only Chosen Practices And Patterns In Every Open UI' (the File Explorer's graph) and harness/installation/templates/typescript/harness/graph/explorer-trees.test.ts keptTo (the Knowledge Graph's tree); the e2e spec beside this file walks it")
        with given("the guidance page is open on checkout-flow with DDD turned on beside its practices and every file shown"):
            raise NotImplementedError
        with and_("the Knowledge Graph app and the File Explorer's graph both show the DDD tree"):
            raise NotImplementedError
        with when("the Person turns DDD off in the guidance panel"):
            raise NotImplementedError
        with then("the Knowledge Graph app shows no DDD tree"):
            raise NotImplementedError
        with and_("the File Explorer's graph shows no DDD tree"):
            raise NotImplementedError
    with scenario("Every practice turned off lists no file of a practice"):
        with given("the File Explorer lists checkout-flow's Session files, *story-map.md* among them"):
            self.page = GuidancePageProject()
            write_checkout_flow(self.page.repository)
            self.page.write(NOTES, "# Notes\n")
            expect(self.page.files_listed()).to(contain(STORY_MAP))
        with when("the Person turns every practice off in the guidance panel"):
            for practice in self.page.guidance()["practices"]:
                if practice["is_selected"]:
                    self.page.press("practice", practice["key"])
            self.listed = self.page.files_listed()
        with then("the File Explorer lists no file of a practice, *story-map.md* gone"):
            expect(self.listed).not_to(contain(STORY_MAP))
        with and_("it lists *notes.md*, which no practice declares"):
            expect(self.listed).to(contain(NOTES))
