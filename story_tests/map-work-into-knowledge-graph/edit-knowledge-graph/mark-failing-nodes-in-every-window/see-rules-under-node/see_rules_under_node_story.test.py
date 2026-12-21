from __future__ import annotations

from expects import equal, expect
from harness.graph.spec_support import node_sent
from space.kanban.graph_view_examples import STORY_MAP
from space.kanban.graph_view_rule_examples import (
    LISTED_WITH_TICKET,
    STORY_NAME_CAPTURES_SYSTEM_MECHANIC,
    VIOLATIONS,
    entries_in,
    names_of,
    seed_checkout_flow_with_violating_stories,
    seed_checkout_flow_with_violations_in_two_practices,
)

from space.kanban.board_project_examples import open_board_project
from story_test import and_, background, but_, given, pending, scenario, story, then, when


LISTED = [STORY_MAP]


# What the Files app's menu and the Knowledge Graph app's rules list draw, which no Python story test reads: Display
# violations is run by panel/apps/guidance_panel/shared/files/file-menu.spec.ts 'Display Violations Of File Or Folder', a
# node's rules and their messages by panel/apps/knowledge_graph/knowledge-graph-pane.test.tsx.
DRAWN_BY_THE_PAGE = "Drawn by the page; its own tests run it, named above the story."

# Epic: Mark Failing Nodes In Every Window
# Orders: 0.10.2.1

# Story: See Rules Under Node
# Actor: Person
# ^ ---
# ^ fidelity: [specification]
# ^ artifact: [story-scenarios]
# ^ format: md
# ^ section: body
# ^ ---
with story("See Rules Under Node"):
    with scenario("Show the rules a file breaks"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the story map's latest report finds *verb-noun-format* broken at *.context/story-map.md* line 12"):
            raise NotImplementedError
        with when("the Person right-clicks *story-map.md* and chooses *Display violations*"):
            raise NotImplementedError
        with then("the page shows *verb-noun-format* with the violation at line 12 (`ticket.violations_of`)"):
            raise NotImplementedError
        with when("the Person presses the violation"):
            raise NotImplementedError
        with then("*story-map.md* opens at line 12"):
            raise NotImplementedError
    with scenario("Show the rules broken in a folder"):
        pending(DRAWN_BY_THE_PAGE)
        with given("violations in two files of *story_tests/checkout* and one in *.context/story-map.md*"):
            raise NotImplementedError
        with when("the Person displays the violations of *story_tests/checkout*"):
            raise NotImplementedError
        with then("only the two files' violations show"):
            raise NotImplementedError
    with scenario("Say so when nothing is broken"):
        pending(DRAWN_BY_THE_PAGE)
        with given("no report finds a rule broken in *notes.md*"):
            raise NotImplementedError
        with when("the Person displays its violations"):
            raise NotImplementedError
        with then("the page says no rule is broken in *notes.md*"):
            raise NotImplementedError
    with scenario("The Violations switch keeps only nodes that break a rule"):
        with given("the Knowledge Graph app shows checkout-flow's graph with Stories and Clean Engineering on"):
            open_board_project(self)
            seed_checkout_flow_with_violations_in_two_practices(self)
        with when("the Person turns on Violations"):
            self.kept = [entry for entry in entries_in(self, LISTED_WITH_TICKET, VIOLATIONS) if node_sent(entry)["type"] in ("Story", "Parameter")]
            self.violating = {node_type: {node_sent(entry)["name"] for entry in self.kept if node_sent(entry)["type"] == node_type} for node_type in ("Story", "Parameter")}
        with then("the Knowledge Graph app holds only the nodes of Process Ticket Archive name, Handle Ticket Deletion name and Activate Ticket name"):
            expect(self.violating).to(equal({"Story": {"Process Ticket Archive", "Handle Ticket Deletion"}, "Parameter": {"x"}}))
        with and_("each of them lists a rule it breaks or is a candidate for"):
            # The trees are answered whole (card 9b39e3b56078), so each entry carries every rule it runs, and the page lists
            # those turned on (ChosenRules): what Python answers is that each node kept breaks or is a candidate for one.
            failing = [[rule for rule in entry["rules"] if rule["status"] in ("violating", "candidate")] for entry in self.kept]
            expect((bool(self.kept), all(failing))).to(equal((True, True)))
    with scenario("Choosing a rule keeps only the nodes that break it"):
        with given("the Files app shows checkout-flow's violating nodes"):
            open_board_project(self)
            seed_checkout_flow_with_violating_stories(self)
            self.violating = names_of(self, "Story", LISTED, VIOLATIONS)
        with when("the Person chooses the rule story-name-captures-system-mechanic"):
            chosen = {**VIOLATIONS, "rules": [STORY_NAME_CAPTURES_SYSTEM_MECHANIC]}
            self.breaking = names_of(self, "Story", LISTED, chosen)
        with then("the Knowledge Graph app holds only Process Ticket Archive name and Handle Ticket Deletion name"):
            expect((self.breaking, "Delete Ticket" in self.violating)).to(equal(({"Process Ticket Archive", "Handle Ticket Deletion"}, False)))
    with scenario("A node lists its passing, broken and prompt rules"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the Knowledge Graph app shows checkout-flow's graph"):
            raise NotImplementedError
        with when("the Person opens the rules of the Handle Ticket Deletion story"):
            raise NotImplementedError
        with then("story-name-captures-system-mechanic shows a candidate"):
            raise NotImplementedError
        with and_("its other rules show passing, or as prompts where they have no check"):
            raise NotImplementedError
        with and_("Handle Ticket Deletion is marked in the tree as breaking a rule"):
            raise NotImplementedError
    with scenario("Hovering a broken rule shows its message"):
        pending(DRAWN_BY_THE_PAGE)
        with given("the rules of the Handle Ticket Deletion story are open"):
            raise NotImplementedError
        with when("the Person hovers over story-name-captures-system-mechanic"):
            raise NotImplementedError
        with then("the Knowledge Graph app shows Handle Ticket Deletion name's message"):
            raise NotImplementedError
