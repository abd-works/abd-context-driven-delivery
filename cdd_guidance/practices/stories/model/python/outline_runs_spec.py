"""A Scenario Outline whose Python story test writes each row of its Examples table as a scenario of its own, called by
the outline's name and the row's cells. ``example.remove`` took the row off the scenarios file and left its scenario in
the story test (card d8a4494eed73)."""

from dataclasses import replace
from pathlib import Path

from expects import contain, end_with, equal, expect, start_with
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import ToolCall  # noqa: E402
from harness.graph.change_log import NodeChange  # noqa: E402
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

SCENARIOS = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.md"
TEST = "story_tests/show-boards/open-boards/open-any-board/open_any_board_story.test.py"
OUTLINE = "show-boards/open-boards/open-any-board/open-a-board-by-its-kind"
HEAD = "from story_test import given, scenario, story, then, when\n\nwith story(\"Open Any Board\"):\n"


def run(kind: str, shown: str) -> str:
    return (
        f'    with scenario("Open a board by its kind | {kind} | {shown}"):\n        with when("the Person opens a {kind}"):\n            self.shown = open_board("{kind}")\n'
        f'        with then("the board shows {shown}"):\n            expect(self.shown).to(equal("{shown}"))\n'
    )


HELPED_WHEN = '        with signed_in():\n            with when("the Person opens a drawing"):\n                self.shown = open_board("drawing")\n'
WHITEBOARD, DRAWING, TABLE = run("whiteboard", "its cards"), run("drawing", "its cells"), run("table", "its lines")
CLOSED = '    with scenario("Close a board"):\n        with when("the Person closes the board"):\n            close_board()\n'
FILES = {
    MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n",
    SCENARIOS: (
        "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario Outline: Open a board by its kind\n\n"
        "*When* the Person opens a {kind}\n*Then* the board shows {shown}\n\n"
        "#### Examples\n\n| kind | shown |\n|---|---|\n| *whiteboard* | `its cards` |\n| *drawing* | its cells |\n"
    ),
    TEST: f"{HEAD}{WHITEBOARD}\n{DRAWING}",
}
# The story test once a person put the When of the second row's scenario under a helper of theirs.
HELPED = FILES[TEST].replace('        with when("the Person opens a drawing"):\n            self.shown = open_board("drawing")\n', HELPED_WHEN)

# The second row's scenario once a person set it up in a step the outline does not say.
KEPT_DRAWING = DRAWING.replace('        with when("the Person', '        with given("a drawing is kept"):\n            keep("drawing")\n        with when("the Person')


def waiting(kind: str, path: str, name: str, **kept) -> NodeChange:
    """The removal of the kind of node called name at path, kept in the change log."""
    return NodeChange(f"cdd_guidance.practices.stories.model.story_map.{kind}", path, SCENARIOS, "remove", {}, position=1, node_name=name, practice="stories", **kept)


REMOVED = waiting("Example", f"{OUTLINE}/example-1", "example-1", named_before={"run": "Open a board by its kind | whiteboard | its cards"})


def edit(project: BoardsProject, tool: str, example: str, **arguments) -> None:
    project.call_from_chat(tool, file=SCENARIOS, read_path=f"{OUTLINE}/{example}", **arguments)


def edited(tool: str, read_path: str, **arguments) -> BoardsProject:
    """The seed project once tool, called from a chat, edited the outline or the step of it at read_path."""
    project = BoardsProject(FILES)
    project.call_from_chat(tool, file=SCENARIOS, read_path=read_path, **arguments)
    return project


with description("an outline whose Python story test writes each row as a scenario of its own") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with a row removed"):
        with before.all:
            self.project = BoardsProject(FILES)
            edit(self.project, "example.remove", "example-1")

        with it("should take the row's scenario out of the story test, every other line as it was"):
            expect(self.project.text_of(TEST)).to(equal(f"{HEAD}\n{DRAWING}"))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

        with context("and a cell of the row left then changed"):
            with before.all:
                edit(self.project, "example.edit_field", "example-1", field="shown", text="its shapes")

            with it("should call that row's scenario by the cell's new words"):
                expect(self.project.text_of(TEST)).to(contain('with scenario("Open a board by its kind | drawing | its shapes"):'))

            with it("should say them in each step that names the cell, and leave the step's code and the other step as they were"):
                expect(self.project.text_of(TEST)).to(contain('"the board shows its shapes"):\n            expect(self.shown).to(equal("its cells"))', 'with when("the Person opens a drawing"):'))

            with it("should tell the chat which code it left, by line, since it may still use the old value"):
                told = self.project.sent["code_left"]
                expect(told).to(contain(TEST, 'expect(self.shown).to(equal("its cells"))'))
                expect(told).not_to(contain("open_board"))

            with it("should fail in Python for nothing"):
                expect(self.project.python_failure).to(equal(""))

    with context("with a row added"):
        with before.all:
            self.project = BoardsProject(FILES)
            self.project.call_from_chat("scenario.new_example", file=SCENARIOS, read_path=OUTLINE, cells={"kind": "table", "shown": "its lines"})

        with it("should write the row's scenario after the last, each step saying the row's cells and failing until written"):
            added = self.project.text_of(TEST).partition(DRAWING)[2]
            expect(added).to(contain('with scenario("Open a board by its kind | table | its lines"):', 'with when("the Person opens a table"):', 'with then("the board shows its lines"):', "raise NotImplementedError"))

        with it("should leave every line already there"):
            expect(self.project.text_of(TEST)).to(start_with(f"{HEAD}{WHITEBOARD}\n{DRAWING}"))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with a row's removal waiting in Python until graph.synch"):
        with before.all:
            left = FILES[SCENARIOS].replace("| *whiteboard* | `its cards` |\n", "")
            self.project = BoardsProject({**FILES, SCENARIOS: left}, (REMOVED,), python_passed=0)
            self.waiting = self.project.synch()

        with it("should take the row's scenario out of the story test"):
            expect(self.project.text_of(TEST)).to(equal(f"{HEAD}\n{DRAWING}"))

        with it("should leave nothing waiting"):
            expect(self.waiting).to(equal([]))

    with context("with a step's removal waiting in Python until graph.synch"):
        with before.all:
            left = FILES[SCENARIOS].replace("*When* the Person opens a {kind}\n", "")
            self.project = BoardsProject({**FILES, SCENARIOS: left}, (waiting("Step", f"{OUTLINE}/step-1", "the Person opens a {kind}"),), python_passed=0)
            self.waiting = self.project.synch()

        with it("should take it, and only it, out of each row's scenario"):
            expect([line.strip() for line in self.project.text_of(TEST).splitlines() if line.startswith("        with ")]).to(equal(['with then("the board shows its cards"):', 'with then("the board shows its cells"):']))

        with it("should leave nothing waiting"):
            expect(self.waiting).to(equal([]))

    with context("with the outline's removal waiting in Python until graph.synch"):
        with before.all:
            left = FILES[SCENARIOS].partition("#### Scenario Outline")[0]
            self.project = BoardsProject({**FILES, SCENARIOS: left}, (waiting("Scenario", OUTLINE, "Open a board by its kind"),), python_passed=0)
            self.waiting = self.project.synch()

        with it("should take every row's scenario out of the story test"):
            expect(self.project.text_of(TEST)).not_to(contain("with scenario("))

        with it("should leave nothing waiting"):
            expect(self.waiting).to(equal([]))

    with context("with a row removed whose scenario the story test calls otherwise"):
        with before.all:
            self.project = BoardsProject({**FILES, TEST: f"{HEAD}{run('white board', 'its cards')}\n{DRAWING}"})
            edit(self.project, "example.remove", "example-1")

        with it("should leave the story test as it was"):
            expect(self.project.text_of(TEST)).to(equal(f"{HEAD}{run('white board', 'its cards')}\n{DRAWING}"))

        with it("should say which scenario no row names, which one Python looked for, and what to do about it"):
            expect(self.project.python_failure).to(contain("'Open a board by its kind | white board | its cards'", "'Open a board by its kind | whiteboard | its cards'", "a name of its own"))

    # graph.synch ended on change 3257 for every chat: the row's scenario had been taken out by hand, and the refusal
    # asked for a name to be given to a scenario that was in no file.
    with context("with a row's removal waiting in Python until graph.synch, its scenario taken out already"):
        with before.all:
            left = FILES[SCENARIOS].replace("| *whiteboard* | `its cards` |\n", "")
            self.project = BoardsProject({**FILES, SCENARIOS: left, TEST: f"{HEAD}{DRAWING}"}, (REMOVED,), python_passed=0)
            self.waiting = self.project.synch()

        with it("should leave nothing waiting"):
            expect(self.waiting).to(equal([]))

        with it("should leave the story test as it was"):
            expect(self.project.text_of(TEST)).to(equal(f"{HEAD}{DRAWING}"))

    with context("with a row's removal waiting in Python until graph.synch, its scenario called otherwise"):
        with before.all:
            left = FILES[SCENARIOS].replace("| *whiteboard* | `its cards` |\n", "")
            self.project = BoardsProject({**FILES, SCENARIOS: left, TEST: f"{HEAD}{run('white board', 'its cards')}\n{DRAWING}"}, (REMOVED,), python_passed=0)
            self.waiting = self.project.synch()

        with it("should answer it under waiting, naming the scenario no row names"):
            expect(" ".join(self.waiting)).to(contain("'Open a board by its kind | white board | its cards'"))

        with it("should leave the story test as it was"):
            expect(self.project.text_of(TEST)).to(equal(f"{HEAD}{run('white board', 'its cards')}\n{DRAWING}"))

    with context("with a row's removal, then the outline's, waiting in Python until graph.synch"):
        with before.all:
            left = FILES[SCENARIOS].partition("#### Scenario Outline")[0]
            outline_out = replace(waiting("Scenario", OUTLINE, "Open a board by its kind"), position=2)
            self.project = BoardsProject({**FILES, SCENARIOS: left}, (REMOVED, outline_out), python_passed=0)
            self.waiting = self.project.synch()

        with it("should take every row's scenario out of the story test"):
            expect(self.project.text_of(TEST)).not_to(contain("with scenario("))

        with it("should leave nothing waiting"):
            expect(self.waiting).to(equal([]))

    with context("with a row removed from a chat whose scenario is gone already"):
        with before.all:
            self.project = BoardsProject({**FILES, TEST: f"{HEAD}{DRAWING}"})
            edit(self.project, "example.remove", "example-1")

        with it("should leave the story test as it was"):
            expect(self.project.text_of(TEST)).to(equal(f"{HEAD}{DRAWING}"))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with a row removed in a batch whose scenario is gone already"):
        with before.all:
            self.project = BoardsProject({**FILES, TEST: f"{HEAD}{DRAWING}"})
            self.answer = self.project.call_from_chat("graph.batch", edits=[{"tool": "example.remove", "arguments": {"file": SCENARIOS, "read_path": f"{OUTLINE}/example-1"}}])

        with it("should take the row out of the scenarios file"):
            expect((self.answer["failed"], "whiteboard" in self.project.text_of(SCENARIOS))).to(equal((False, False)))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    # An edit of the outline or of one of its steps is an edit of every scenario that runs one of its rows.
    with context("that is renamed"):
        with before.all:
            self.project = edited("scenario.rename", OUTLINE, name="Open any kind of board")

        with it("should call each row's scenario by the new name and the row's cells"):
            expect(self.project.text_of(TEST)).to(equal(FILES[TEST].replace("Open a board by its kind", "Open any kind of board")))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("that is removed"):
        with before.all:
            self.project = edited("scenario.remove", OUTLINE)

        with it("should take every row's scenario out of the story test"):
            expect(self.project.text_of(TEST)).not_to(contain("with scenario("))

        with it("should leave none of them on the graph"):
            expect([node.name for node in ToolCall({}, self.project.root).session.graph.practices.named("stories").reading.in_graph.nodes("Scenario")]).to(equal([]))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with a step saying something new"):
        with before.all:
            self.project = edited("step.rename", f"{OUTLINE}/step-1", name="the Person picks a {kind}")

        with it("should say it in each row's scenario, with the row's cell, the step's code as it was"):
            expect(self.project.text_of(TEST)).to(equal(FILES[TEST].replace("the Person opens a", "the Person picks a")))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with a step given another keyword"):
        with before.all:
            self.project = edited("step.edit_keyword", f"{OUTLINE}/step-1", keyword="Given")

        with it("should open the step with it in each row's scenario"):
            expect(self.project.text_of(TEST)).to(equal(FILES[TEST].replace("with when(", "with given(")))

    # A When, a step of its own after the outline's Then: a Then would be chained onto it (card 27a56b0a00bc).
    with context("with a step added"):
        with before.all:
            self.project = edited("scenario.new_step", OUTLINE, step_type="when", text="the Person marks the {kind}")

        with it("should write it in each row's scenario, with the row's cell"):
            expect(self.project.text_of(TEST)).to(contain('with when("the Person marks the whiteboard"):', 'with when("the Person marks the drawing"):'))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with a Then added after the outline's Then"):
        with before.all:
            self.project = edited("scenario.new_step", OUTLINE, step_type="then", text="the list marks the {kind}")

        with it("should write it as an And in each row's scenario, with the row's cell"):
            expect(self.project.text_of(TEST)).to(contain('with and_("the list marks the whiteboard"):', 'with and_("the list marks the drawing"):'))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with a step continued"):
        with before.all:
            self.project = edited("step.new_continuation", f"{OUTLINE}/step-2", keyword="And", text="the list marks the {kind}")

        with it("should write the And in each row's scenario, with the row's cell"):
            expect(self.project.text_of(TEST)).to(contain('("the list marks the whiteboard"):', '("the list marks the drawing"):'))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with a step removed"):
        with before.all:
            self.project = edited("step.remove", f"{OUTLINE}/step-1")

        with it("should take it out of each row's scenario and leave the other step"):
            expect([line.strip() for line in self.project.text_of(TEST).splitlines() if line.startswith("        with ")]).to(equal(['with then("the board shows its cards"):', 'with then("the board shows its cells"):']))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    # Ten of the 111 rows this repository's story tests run so write more or fewer steps than their outline.
    with context("with a step edited, where one row's scenario writes a step more than the outline, so another stands at its place"):
        with before.all:
            kept = {**FILES, TEST: f"{HEAD}{WHITEBOARD}\n{KEPT_DRAWING}"}
            self.removed, self.renamed, self.celled = BoardsProject(kept), BoardsProject(kept), BoardsProject(kept)
            edit(self.removed, "step.remove", "step-1")
            edit(self.renamed, "step.rename", "step-2", name="the board lists {shown}")
            edit(self.celled, "example.edit_field", "example-2", field="shown", text="its shapes")

        with it("should leave that scenario's steps as they are, with their code"):
            expect(self.removed.text_of(TEST)).to(end_with(KEPT_DRAWING))
            expect(self.renamed.text_of(TEST)).to(end_with(KEPT_DRAWING))
            expect(self.celled.text_of(TEST)).to(end_with(KEPT_DRAWING.replace("| its cells", "| its shapes")))

        with it("should edit the step in the other row's scenario"):
            expect(self.removed.text_of(TEST)).not_to(contain("the Person opens a whiteboard"))
            expect(self.renamed.text_of(TEST)).to(contain("the board lists its cards"))

        with it("should name the line it left alone"):
            expect(self.removed.sent["code_left"]).to(equal(f"{TEST}\n11: a drawing is kept"))
            expect(self.renamed.sent["code_left"]).to(equal(f"{TEST}\n13: the Person opens a drawing"))

        with it("should fail in Python for nothing"):
            expect([each.python_failure for each in (self.removed, self.renamed, self.celled)]).to(equal(["", "", ""]))

    with context("with a step moved before another"):
        with before.all:
            self.project = edited("step.move_before", f"{OUTLINE}/step-2", other={"file": SCENARIOS, "read_path": f"{OUTLINE}/step-1"})

        with it("should move it in each row's scenario"):
            expect([line.strip()[5:9] for line in self.project.text_of(TEST).splitlines() if line.startswith("        with ")]).to(equal(["then", "when", "then", "when"]))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with a step removed, where the story test holds a scenario no row gives its name"):
        with before.all:
            self.stray = f"{FILES[TEST]}\n{TABLE}"
            self.project = BoardsProject({**FILES, TEST: self.stray})
            self.project.call_from_chat("step.remove", file=SCENARIOS, read_path=f"{OUTLINE}/step-1")

        with it("should write none of them, so a synch takes the step out once"):
            expect(self.project.text_of(TEST)).to(equal(self.stray))

        with it("should name that scenario"):
            expect(self.project.python_failure).to(contain("Open a board by its kind | table | its lines"))

    with context("with a step removed, where a helper of a person's holds that step in one row's scenario"):
        with before.all:
            self.project = BoardsProject({**FILES, TEST: HELPED})
            self.project.call_from_chat("step.remove", file=SCENARIOS, read_path=f"{OUTLINE}/step-1")
            self.at_once, self.told = self.project.text_of(TEST), self.project.sent.get("code_taken")
            self.failure = self.project.python_failure
            self.project.synch()
            self.waiting = self.project.synch()

        with it("should write none of the scenarios, so no synch takes another step out of the others"):
            expect([self.at_once, self.project.text_of(TEST)]).to(equal([HELPED, HELPED]))

        with it("should tell that the removal waits, and name no code as taken"):
            expect(self.failure).to(contain("remove", "step-1", TEST))
            expect([self.told, len(self.waiting)]).to(equal([None, 1]))

    with context("with a step moved before another, where a helper of a person's holds one in one row's scenario"):
        with before.all:
            self.project = BoardsProject({**FILES, TEST: HELPED})
            self.project.call_from_chat("step.move_before", file=SCENARIOS, read_path=f"{OUTLINE}/step-2", other={"file": SCENARIOS, "read_path": f"{OUTLINE}/step-1"})
            self.texts = [self.project.text_of(TEST)]
            for _ in range(2):
                self.project.synch()
                self.texts.append(self.project.text_of(TEST))

        with it("should move it in none of the scenarios, and no synch moves it back and forth in the others"):
            expect(self.texts).to(equal([HELPED] * 3))

    with context("that is moved before another scenario"):
        with before.all:
            files = {**FILES, SCENARIOS: FILES[SCENARIOS].replace("#### Scenario Outline", "#### Scenario: Close a board\n\n*When* the Person closes the board\n\n#### Scenario Outline"), TEST: f"{HEAD}{CLOSED}\n{WHITEBOARD}\n{DRAWING}"}
            self.project = BoardsProject(files)
            self.project.call_from_chat("scenario.move_before", file=SCENARIOS, read_path=OUTLINE, other={"file": SCENARIOS, "read_path": f"{OUTLINE.rpartition('/')[0]}/close-a-board"})

        with it("should move its rows' scenarios before that one's"):
            expect([line.strip() for line in self.project.text_of(TEST).splitlines() if "with scenario(" in line]).to(equal(['with scenario("Open a board by its kind | whiteboard | its cards"):', 'with scenario("Open a board by its kind | drawing | its cells"):', 'with scenario("Close a board"):']))

        with it("should fail in Python for nothing"):
            expect(self.project.python_failure).to(equal(""))

    with context("with its story's missing scenarios written"):
        with before.all:
            self.project = BoardsProject(FILES)
            self.project.call_from_chat("story.write_missing_scenarios", file=SCENARIOS, read_path=OUTLINE.rpartition("/")[0])

        with it("should write no scenario for the outline its rows' scenarios run"):
            expect(self.project.text_of(TEST)).to(equal(FILES[TEST]))

    with context("with its story's missing scenarios written, one row's among them"):
        with before.all:
            self.project = BoardsProject({**FILES, TEST: f"{HEAD}{WHITEBOARD}"})
            self.project.call_from_chat("story.write_missing_scenarios", file=SCENARIOS, read_path=OUTLINE.rpartition("/")[0])

        with it("should write that row's scenario and no other"):
            expect([line.strip() for line in self.project.text_of(TEST).splitlines() if "with scenario(" in line]).to(equal(['with scenario("Open a board by its kind | whiteboard | its cards"):', 'with scenario("Open a board by its kind | drawing | its cells"):']))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
