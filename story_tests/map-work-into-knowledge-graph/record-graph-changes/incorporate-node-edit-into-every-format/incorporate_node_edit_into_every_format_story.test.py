from __future__ import annotations

from pathlib import Path

from expects import contain, equal, expect

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import FILES as SHOP_FILES  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.class_facts_spec_support import SHOP_CARD  # noqa: E402
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures import boards_project as boards  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures import browser_tickets as tickets  # noqa: E402
from story_test import and_, given, scenario, story, then, when  # noqa: E402

# The board map with a second sub-epic, Close Boards, whose story Close Any Board has its own scenarios file and shared
# story file, so a scenario moved there from Open Any Board leaves its sub-epic's story tests for another's.
CLOSE_BOARDS_MAP = "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n## (E) Close Boards\n### (S) Person --> Close Any Board\n"
CLOSE_SCENARIOS = "story_tests/show-boards/close-boards/close_boards_story.test.md"
CLOSE_SHARED = "story_tests/show-boards/close-boards/close-boards.story.shared.py"
CLOSE_ANY_BOARD = "show-boards/close-boards/close-any-board"
TWO_SUB_EPICS = {
    boards.MAP_FILE: CLOSE_BOARDS_MAP,
    boards.SCENARIOS_FILE: boards.FILES[boards.SCENARIOS_FILE],
    boards.SHARED_FILE: boards.FILES[boards.SHARED_FILE],
    CLOSE_SCENARIOS: "# Sub-epic: Close Boards\n\n## Story: Close Any Board\n\n#### Scenario: Close a board\n\n*When* the Person closes the board\n",
    CLOSE_SHARED: 'shared_stories = SharedStories("Close Boards")\n\n\n@shared_stories.scenario("Close Any Board", "Close a board")\ndef _(s):\n'
    '    @s.when("the Person closes the board")\n    def _(world):\n        world.close()\n',
}
FORMATS_CHOSEN = ("space.session.practices.practice_session_output:FidelitySessionOutput",)

# The shop of the Clean Engineering class facts, with the module desk beside shop, and a spec of Ledger that imports it
# through its module and patches one of its operations by its whole dotted name, which no import rewrite reaches.
DESK_CARD = "desk/.context/desk-model.md"
SHOP_DRAWING = "shop/.context/shop-model.drawio"
DESK_DRAWING = "desk/.context/desk-model.drawio"
LEDGER_SPEC = "shop/ledger_spec.py"
PATCHED = 'patch("shop.ledger.Ledger.record")'
SHOP_WITH_SPEC = {
    **SHOP_FILES,
    LEDGER_SPEC: f"from unittest.mock import patch\n\nfrom shop.ledger import Ledger\n\n\ndef test_record():\n    with {PATCHED} as record:\n        Ledger([])\n",
}


def failures_told(project: EditedProject) -> list[str]:
    """What the graph's change log keeps as each active format's failure, the words the guidance panel's error icon
    shows."""
    log = project.graph.changes
    return [said for said in (log.failure_of(format) for format in dict.fromkeys(each.format for each in project.graph.active_fidelity_formats)) if said]


# Story: Incorporate Node Edit Into Every Format
# Actor: Knowledge Graph
with story("Incorporate Node Edit Into Every Format"):
    with scenario("A scenario moved to a story of another sub-epic takes its story test code with it"):
        with given("a scenario of Open Any Board is written in its sub-epic's shared story file"):
            self.project = boards.BoardsProject(TWO_SUB_EPICS, shown_first=boards.MAP_FILE)
        with when("the Person moves the scenario under Close Any Board, a story of another sub-epic"):
            # PersistentNode.persist -> Graph.incorporate_changes -> PersistentNode.incorporate(change) in each format:
            # its own lines taken out of open-boards.story.shared.py and put in close-boards.story.shared.py
            self.project.call_from_chat("graph.batch", edits=[{"tool": "scenario.move_under", "arguments": {
                "file": boards.SCENARIOS_FILE, "read_path": boards.SCENARIO, "parent": {"file": boards.MAP_FILE, "read_path": CLOSE_ANY_BOARD}}}])
        with then("the shared story file of Close Any Board holds the scenario's code"):
            expect(self.project.text_of(CLOSE_SHARED)).to(contain('@shared_stories.scenario("Close Any Board", "Open a board")', '@s.when("the Person presses the board")'))
        with and_("that of Open Any Board holds it no more, and no format waits on the move"):
            expect((self.project.shared, self.project.python_failure, self.project.synch())).to(equal((boards.FILES[boards.SHARED_FILE].split("\n\n\n@shared_stories")[0] + "\n", "", [])))

    with scenario("A scenario moved to a story of another sub-epic takes its browser story test code with it"):
        with given("a scenario of Activate Ticket is written in its sub-epic's browser story test, and Open Ticket of another sub-epic has none"):
            self.shop = tickets.shop_read()
        with when("the Person moves the scenario under Open Ticket"):
            # OpenedStoryMap.scenario_moved_in_code -> _moved_to_other_sub_epic: ScreenSpecFile.scenario_taken_out from
            # activate-and-move.story.ui.spec.ts, scenario_put_in the describe of Open Ticket in its own browser story test
            tickets.scenario_moved_to_open_ticket(self.shop)
        with then("a browser story test of Open Ticket in its own folder holds the scenario's test, with the imports of the one it came from"):
            expect(self.shop.text(tickets.OWN)).to(equal(f"{tickets.HEADER_MOVED}test.describe('Open Ticket', () => {{\n{tickets.OPEN_IN_WORKTREE}}});\n"))
        with and_("the browser story test of Activate Ticket's sub-epic holds it no more, and no format waits on the move"):
            expect(("Open a ticket in its own worktree" in self.shop.text(tickets.BROWSER), self.shop.graph.changes.failure_of("typescript"))).to(equal((False, "")))

    with scenario("A format that holds no place of the node writes nothing and says so"):
        with given("the story Open Any Board has a Python story test and no TypeScript one, with both formats chosen"):
            self.project = boards.BoardsProject(TWO_SUB_EPICS, shown_first=boards.MAP_FILE, toolsets=FORMATS_CHOSEN)
            for fidelity in ("scenarios", "acceptance_tests"):
                self.project.call_from_chat("fidelity-session-output.choose_format", session="boards", practice="stories", fidelity=fidelity, format="typescript", is_chosen=True)
        with when("the Person moves its scenario Open a board under Close Any Board"):
            self.project.call_from_chat("graph.batch", edits=[{"tool": "scenario.move_under", "arguments": {
                "file": boards.SCENARIOS_FILE, "read_path": boards.SCENARIO, "parent": {"file": boards.MAP_FILE, "read_path": CLOSE_ANY_BOARD}}}])
        with then("the Python story test of Close Any Board writes the scenario"):
            expect(self.project.text_of(CLOSE_SHARED)).to(contain('"Close Any Board", "Open a board"'))
        with and_("nothing was written in TypeScript, and no failure is told"):
            expect((self.project.failure_of("typescript"), self.project.python_failure, self.project.synch())).to(equal(("", "", [])))

    with scenario("A class moved to another module is drawn again in each drawing that shows it"):
        with given("the drawing of the module shop shows the class Ledger"):
            self.shop = EditedProject(SHOP_WITH_SPEC, formats=("markdown", "python", "drawio"))
            self.shop.draw(SHOP_DRAWING, SHOP_CARD)
        with when("the Agent moves Ledger to the module desk"):
            self.shop.call("ooad-class.move_to", file=SHOP_CARD, read_path="shop/ledger", to="desk")
        with then("the drawing of shop no longer shows Ledger, and the drawing of desk shows it"):
            desk = self.shop.root / DESK_DRAWING
            expect(("Ledger" in self.shop.texts[SHOP_DRAWING], desk.exists() and "Ledger" in desk.read_text(encoding="utf-8"))).to(equal((False, True)))

    with scenario("A line a move cannot make right is left to fix"):
        with given("a spec imports Ledger from shop.ledger and patches shop.ledger.Ledger.record"):
            self.shop = EditedProject(SHOP_WITH_SPEC, formats=("markdown", "python"))
        with when("the Agent moves Ledger to the module desk"):
            self.shop.call("ooad-class.move_to", file=SHOP_CARD, read_path="shop/ledger", to="desk")
        with then("the spec imports Ledger from desk.ledger"):
            expect(self.shop.texts[LEDGER_SPEC]).to(contain("from desk.ledger import Ledger"))
        with and_("the patch line is left to fix in the change log, naming the spec and its line"):
            expect(failures_told(self.shop)).to(contain(contain(f"{LEDGER_SPEC}:7", "shop.ledger.Ledger.record", "left to fix")))
