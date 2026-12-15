"""A scenario made a Scenario Outline, and rows added to an outline's Examples table, through the story map's node tools
(card df08e39abbcc): two scenarios that differ only in their values are folded into one outline, its steps keeping
their paths, so every link to a step, such as a UX map's link to step-2, still finds it."""

import json
import time
from pathlib import Path

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.graph.writes_after_answer import WRITES_AFTER_ANSWER
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.opened_story_map import StoryMapEditRefused  # noqa: E402
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402

TOOLSETS = (
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Epic",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "cdd_guidance.practices.stories.model.story_map:Example",
    "space.session.practices.practice_session_output:FidelitySessionOutput",
    "space.session.sessions:Sessions",
)
MAP_FILE = ".context/story-map.md"
# Seed: the board map, whose Open Boards sub-epic keeps its scenarios beside it.
BOARD_MAP = "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n"
SCENARIOS_FILE = "story_tests/show-boards/open-boards/open_boards_story.test.md"
# Seed: two scenarios of Open Any Board that differ only in their values, as Open Any UI's two whiteboard scenarios do.
SCENARIOS = (
    "# Sub-epic: Open Boards\n"
    "\n"
    "## Story: Open Any Board\n"
    "\n"
    "#### Scenario: Open a whiteboard's board\n"
    "\n"
    "*Given* the session checkout-flow holds `.context/story-map.whiteboard`\n"
    "*When* the Person presses story-map.whiteboard\n"
    "*Then* the story map's board opens\n"
    "\n"
    "#### Scenario: Open another project's whiteboard board\n"
    "\n"
    "*Given* the session design-review holds `design/.context/story-map.whiteboard`\n"
    "*When* the Person presses story-map.whiteboard\n"
    "*Then* design-review's board opens\n"
)
STORY = "show-boards/open-boards/open-any-board"
SCENARIO = f"{STORY}/open-a-whiteboard-s-board"
# A scenario already an outline, whose table names each row in its example column.
NAMED_OUTLINE = (
    "# Sub-epic: Open Boards\n"
    "\n"
    "## Story: Open Any Board\n"
    "\n"
    "#### Scenario Outline: Open a whiteboard's board\n"
    "\n"
    "*Given* the session <session> holds <whiteboard>\n"
    "*Then* <board> opens\n"
    "\n"
    "##### Examples\n"
    "\n"
    "| example | session | whiteboard | board |\n"
    "| --- | --- | --- | --- |\n"
    "| the checkout | checkout-flow | .context/story-map.whiteboard | the story map's board |\n"
)
# The Examples tables a sub-epic keeps for every story under it, each under a heading of its group.
SUB_EPIC_EXAMPLES = (
    "## Examples\n"
    "\n"
    "### checkout-flow boards\n"
    "\n"
    "| board | file |\n"
    "| --- | --- |\n"
    "| ++story map board++ | .context/story-map.whiteboard |\n"
    "\n"
)
# A shared story test of Open Any Board, whose scenario's step takes a value its examples module builds, as Render Practice
# Graph In Practice Explorer's takes LISTED.
EXAMPLES_MODULE = "boards/boards_examples.py"
EXAMPLES_MODULE_TEXT = 'CHECKOUT_WHITEBOARD = ".context/story-map.whiteboard"\n'
SHARED_STORY_TEST = "story_tests/show-boards/open-boards/open-any-board.story.shared.py"
SHARED_STORY_TEST_TEXT = (
    "from boards.boards_examples import CHECKOUT_WHITEBOARD\n"
    "\n"
    "shared_stories = SharedStories(\"Open Boards\")\n"
    "\n"
    "\n"
    "@shared_stories.scenario(\"Open Any Board\", \"Open a whiteboard's board\")\n"
    "def _(s):\n"
    "    @s.given(\"the session checkout-flow holds `.context/story-map.whiteboard`\")\n"
    "    def _(world):\n"
    "        world.seed(CHECKOUT_WHITEBOARD)\n"
)
# Open Any Board's story test in a brace language, whose scenario's block carries no examples comment.
BRACE_STORY_TEST = (
    'import {{ scenario, story }} from "{library}";\n'
    "\n"
    "/**\n"
    " * Story: Open Any Board\n"
    " */\n"
    'story("Open Any Board", () => {{\n'
    "  scenario(\"Open a whiteboard's board\", ({{ given }}) => {{\n"
    '    given("the session checkout-flow holds `.context/story-map.whiteboard`", () => {{\n'
    "    }});\n"
    "  }});\n"
    "}});\n"
)
FIRST_ROW = {"project": "the CDD checkout", "session": "checkout-flow", "whiteboard": ".context/story-map.whiteboard", "board": "the story map's board"}
SECOND_ROW = {"project": "++another project++", "session": "design-review", "whiteboard": "design/.context/story-map.whiteboard", "board": "design-review's board"}


class BoardsProject:
    """A throwaway project holding the board map and Open Any Board's scenarios, and any other files given, whose story
    map tools run on a ProjectToolsets, as the Story UI's server reaches them."""

    def __init__(self, scenarios: str = SCENARIOS, files: dict | None = None) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        self.write(".sessions/boards/session.json", json.dumps({"name": "boards"}))
        self.write(MAP_FILE, BOARD_MAP)
        self.write(SCENARIOS_FILE, scenarios)
        for file, text in (files or {}).items():
            self.write(file, text)
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        self.call("sessions.switch", name="boards", create=True)

    def write(self, file: str, text: str) -> None:
        target = self.root / file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def text(self) -> str:
        return (self.root / SCENARIOS_FILE).read_text(encoding="utf-8")

    def call(self, tool: str, **arguments):
        return json.loads(json.dumps(self.server.invoke(tool, arguments), default=data_of))

    def call_from_chat(self, tool: str, **arguments):
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call: answered while the call
        is being answered, and its writes in the other formats made after its answer, before this returns."""
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            answer = json.loads(json.dumps(self.server.answer(tool, call), default=data_of))
        WRITES_AFTER_ANSWER.of(call.session.graph.changes).write_waiting()
        return answer

    def shown(self) -> dict:
        return self.call("story-map.show", file=SCENARIOS_FILE)

    def scenario(self, story_map: dict, path: str = SCENARIO) -> dict:
        return _part_at(story_map, path)


class BraceOutline:
    """Open Any Board's scenario, its story test in a brace language chosen for the acceptance tests, made an outline
    and given the first and second rows through its node tools."""

    def __init__(self, language: str, suffix: str, library: str) -> None:
        self.language = language
        self.file = f"story_tests/show-boards/open-boards/open_any_board_story.test.{suffix}"
        self.text = BRACE_STORY_TEST.format(library=library)
        self.project = BoardsProject(files={self.file: self.text})
        self.project.call("fidelity-session-output.choose_format", session=".sessions/boards/session.json", practice="stories", fidelity="acceptance_tests", format=language, is_chosen=True)
        self.project.call("scenario.make_outline", file=SCENARIOS_FILE, read_path=SCENARIO)
        self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, cells=FIRST_ROW)
        self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, cells=SECOND_ROW)

    def failure(self) -> str:
        return ToolCall({}, self.project.root).session.graph.changes.failure_of(self.language)

    def written(self) -> str:
        return (self.project.root / self.file).read_text(encoding="utf-8")

    def expected(self) -> str:
        """The story test with both rows on comment lines first in the scenario's callback, each named by its place."""
        rows = {"example-1": FIRST_ROW, "example-2": SECOND_ROW}
        return self.text.replace("({ given }) => {\n", f"({{ given }}) => {{\n    // examples: example-1, example-2\n    // outline-examples: {json.dumps(rows, ensure_ascii=False)}\n")


def _part_at(held, path: str):
    """The part of an answered story map at read_path path; none when it holds none."""
    if isinstance(held, dict):
        if held.get("read_path") == path:
            return held
        held = list(held.values())
    if isinstance(held, list):
        for each in held:
            found = _part_at(each, path)
            if found is not None:
                return found
    return None


def _failure(call) -> Exception | None:
    try:
        call()
    except Exception as failure:  # noqa: BLE001 - the examples check what was raised
        return failure
    return None


with description("A scenario folded into a Scenario Outline through its node tools") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("made an outline"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.project = BoardsProject()
            self.steps_before = [step["read_path"] for step in self.project.scenario(self.project.shown())["steps"]]
            self.answered = self.project.call("scenario.make_outline", file=SCENARIOS_FILE, read_path=SCENARIO)

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

        with it("should write its heading as a Scenario Outline's, at the level it was written"):
            expect(self.project.text().splitlines()).to(contain("#### Scenario Outline: Open a whiteboard's board"))

        with it("should change no other line"):
            expect(self.project.text()).to(equal(SCENARIOS.replace("#### Scenario: Open a whiteboard's board", "#### Scenario Outline: Open a whiteboard's board")))

        with it("should keep each step at the path it had"):
            expect([step["read_path"] for step in self.project.scenario(self.answered)["steps"]]).to(equal(self.steps_before))

        with it("should show each step at that path again once the map is shown again"):
            expect([step["read_path"] for step in self.project.scenario(self.project.shown())["steps"]]).to(equal(self.steps_before))

        with context("that is made an outline again"):
            with before.all:
                self.again = _failure(lambda: self.project.call("scenario.make_outline", file=SCENARIOS_FILE, read_path=SCENARIO))

            with it("should refuse, naming it an outline already"):
                expect(lambda: (_ for _ in ()).throw(self.again)).to(raise_error(StoryMapEditRefused, contain("is a Scenario Outline already")))

        with context("with a first example row added"):
            with before.all:
                self.answered = self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, cells=FIRST_ROW)

            with it("should write an Examples table under the outline, one level below its heading, with the row's columns"):
                expect(self.project.text()).to(contain(
                    "*Then* the story map's board opens\n"
                    "\n"
                    "##### Examples\n"
                    "\n"
                    "| project | session | whiteboard | board |\n"
                    "| --- | --- | --- | --- |\n"
                    "| the CDD checkout | checkout-flow | .context/story-map.whiteboard | the story map's board |\n"
                    "\n"
                    "#### Scenario: Open another project's whiteboard board\n"
                ))

            with it("should answer the row under the outline, named by its place"):
                expect([(each["name"], each["row"]) for each in self.project.scenario(self.answered)["examples"]]).to(equal([("example-1", {"example": "example-1", **FIRST_ROW})]))

            with context("then a second row"):
                with before.all:
                    self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, cells=SECOND_ROW)

                with it("should write the row just after the first"):
                    expect(self.project.text()).to(contain(
                        "| the CDD checkout | checkout-flow | .context/story-map.whiteboard | the story map's board |\n"
                        "| ++another project++ | design-review | design/.context/story-map.whiteboard | design-review's board |\n"
                        "\n"
                        "#### Scenario: Open another project's whiteboard board\n"
                    ))

                with it("should show both rows under the outline, each named by its place"):
                    expect([each["name"] for each in self.project.scenario(self.project.shown())["examples"]]).to(equal(["example-1", "example-2"]))

                with context("then a field of the second row edited"):
                    with before.all:
                        self.project.call("example.edit_field", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/example-2", field="session", text="design-review-2")

                    with it("should write the field on the second row, where the graph placed it"):
                        expect(self.project.text()).to(contain("| ++another project++ | design-review-2 | design/.context/story-map.whiteboard | design-review's board |\n\n#### Scenario: Open another"))

            with context("then a row naming a column the table does not have"):
                with before.all:
                    self.before = self.project.text()
                    self.adding = _failure(lambda: self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, cells={**FIRST_ROW, "chip": "◇"}))

                with it("should refuse, naming the column"):
                    expect(lambda: (_ for _ in ()).throw(self.adding)).to(raise_error(StoryMapEditRefused, contain("chip")))

                with it("should leave the file as it was"):
                    expect(self.project.text()).to(equal(self.before))

    with context("an outline whose table names each row in its example column, with a row added"):
        with before.all:
            self.project = BoardsProject(NAMED_OUTLINE)
            self.answered = self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, cells={"session": "design-review", "whiteboard": "design/.context/story-map.whiteboard", "board": "design-review's board"}, name="another project")

        with it("should write the row's name in the example column"):
            expect(self.project.text().splitlines()[-1]).to(equal("| another project | design-review | design/.context/story-map.whiteboard | design-review's board |"))

        with it("should answer the row by its name"):
            expect([each["name"] for each in self.project.scenario(self.answered)["examples"]]).to(equal(["the checkout", "another project"]))

    # Issue #188, the "is not a Scenario Outline" refusals: a scenario added through the tools, given its steps, made an
    # outline and given a first row naming itself in its example column, refused every later row.
    with context("a scenario added from a chat through its tools, given steps, made an outline and given two rows"):
        with before.all:
            self.project = BoardsProject()
            story = "show-boards/open-boards/open-any-board"
            self.project.call_from_chat("story.new_scenario", file=SCENARIOS_FILE, read_path=story, name="Each board shows its icon")
            added = f"{story}/each-board-shows-its-icon"
            self.project.call_from_chat("scenario.new_step", file=SCENARIOS_FILE, read_path=added, step_type="given", text="the board {board} is {state}")
            self.project.call_from_chat("scenario.new_step", file=SCENARIOS_FILE, read_path=added, step_type="then", text="its icon is {icon}")
            self.project.call_from_chat("scenario.make_outline", file=SCENARIOS_FILE, read_path=added)
            self.first = _failure(lambda: self.project.call_from_chat("scenario.new_example", file=SCENARIOS_FILE, read_path=added, name="open", cells={"example": "open", "board": "story map", "state": "open", "icon": "▲"}))
            self.second = _failure(lambda: self.project.call_from_chat("scenario.new_example", file=SCENARIOS_FILE, read_path=added, name="closed", cells={"example": "closed", "board": "story map", "state": "closed", "icon": "▽"}))

        with it("should take the first row"):
            expect(self.first).to(equal(None))

        with it("should take the second row, refusing nothing"):
            expect(self.second).to(equal(None))

        with it("should write both rows under the outline"):
            expect(self.project.text()).to(contain("| open | story map | open | ▲ |\n| closed | story map | closed | ▽ |\n"))

    # Card afb2da96b7cb: a TypeScript or JavaScript story test had no writer for an outline's rows, so make_outline and
    # new_example failed there and waited in the change log, as Python's did before 26a3658b6.
    with context("whose story test in TypeScript carries no examples comment, made an outline and given two rows"):
        with before.all:
            self.brace = BraceOutline("typescript", "ts", "../../story-test")

        with it("should fail in TypeScript for nothing"):
            expect(self.brace.failure()).to(equal(""))

        with it("should write both rows on comment lines first in the scenario's callback, every other line as it was"):
            expect(self.brace.written()).to(equal(self.brace.expected()))

    with context("whose story test in JavaScript carries no examples comment, made an outline and given two rows"):
        with before.all:
            self.brace = BraceOutline("javascript", "js", "../../story-test.js")

        with it("should fail in JavaScript for nothing"):
            expect(self.brace.failure()).to(equal(""))

        with it("should write both rows on comment lines first in the scenario's callback, every other line as it was"):
            expect(self.brace.written()).to(equal(self.brace.expected()))

    with context("a scenario that is no outline, with a row added"):
        with before.all:
            self.project = BoardsProject()
            self.adding = _failure(lambda: self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, cells=FIRST_ROW))

        with it("should refuse, the scenario having no Examples table rows run through"):
            expect(lambda: (_ for _ in ()).throw(self.adding)).to(raise_error(StoryMapEditRefused, contain("not a Scenario Outline")))

        with it("should leave the file as it was"):
            expect(self.project.text()).to(equal(SCENARIOS))

    # Card 03e19af94b06, outline tools case C: the scenario's story test takes a value its examples module builds, an
    # example the scenario holds that is no row of an outline's own table, and its sub-epic keeps Examples tables.
    with context("whose story test takes a value its examples module builds, made an outline in a file whose sub-epic keeps Examples tables, then given its first row with a name"):
        with before.all:
            self.project = BoardsProject(SCENARIOS.replace("## Story: Open Any Board\n", SUB_EPIC_EXAMPLES + "## Story: Open Any Board\n"), {EXAMPLES_MODULE: EXAMPLES_MODULE_TEXT, SHARED_STORY_TEST: SHARED_STORY_TEST_TEXT})
            self.project.call("scenario.make_outline", file=SCENARIOS_FILE, read_path=SCENARIO)
            self.adding = _failure(lambda: self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, name="this checkout", cells={"project": "the CDD checkout", "graph": "the CDD checkout's graph"}))

        with it("should take the row, refusing nothing"):
            expect(self.adding).to(equal(None))

        with it("should write the outline's own Examples table with the row's columns, its name in the example column"):
            expect(self.project.text()).to(contain(
                "*Then* the story map's board opens\n"
                "\n"
                "##### Examples\n"
                "\n"
                "| example | project | graph |\n"
                "| --- | --- | --- |\n"
                "| this checkout | the CDD checkout | the CDD checkout's graph |\n"
            ))

        with it("should leave the sub-epic's Examples table as it was"):
            expect(self.project.text()).to(contain(SUB_EPIC_EXAMPLES))

        # Card 992358649ed4 (issue #188): the Python story test had no writer for the outline's rows, so the row was
        # queued in the change log rather than written, and the scenario read back from it was no outline.
        with it("should fail in Python for nothing"):
            expect(ToolCall({}, self.project.root).session.graph.changes.failure_of("python")).to(equal(""))

        with it("should write the outline's row in its story test, on comment lines at the top of its scenario"):
            expect((self.project.root / SHARED_STORY_TEST).read_text(encoding="utf-8")).to(contain(
                "@shared_stories.scenario(\"Open Any Board\", \"Open a whiteboard's board\")\n"
                "def _(s):\n"
                "    # examples: this checkout\n"
                "    # outline-examples: {\"this checkout\": {\"example\": \"this checkout\", \"project\": \"the CDD checkout\", \"graph\": \"the CDD checkout's graph\"}}\n"
                "    @s.given(\"the session checkout-flow holds `.context/story-map.whiteboard`\")\n"
            ))

        with context("then a second row"):
            with before.all:
                started = time.monotonic()
                self.adding = _failure(lambda: self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, name="another project", cells={"project": "++another project++", "graph": "design-review's graph"}))
                self.took = time.monotonic() - started

            with it("should take the row, refusing nothing"):
                expect(self.adding).to(equal(None))

            with it("should write the row in the scenarios file and its story test within a second"):
                expect(self.took < 1.0).to(equal(True))

            with it("should fail in Python for nothing"):
                expect(ToolCall({}, self.project.root).session.graph.changes.failure_of("python")).to(equal(""))

            with it("should write both rows on the story test's comment lines, the import of the fixture as it was"):
                expect((self.project.root / SHARED_STORY_TEST).read_text(encoding="utf-8")).to(contain(
                    "from boards.boards_examples import CHECKOUT_WHITEBOARD\n",
                    "    # examples: this checkout, another project\n"
                    "    # outline-examples: {\"this checkout\": {\"example\": \"this checkout\", \"project\": \"the CDD checkout\", \"graph\": \"the CDD checkout's graph\"}, \"another project\": {\"example\": \"another project\", \"project\": \"++another project++\", \"graph\": \"design-review's graph\"}}\n"
                    "    @s.given(",
                ))

            # The "is not a Scenario Outline" refusals of issue #188: a scenario read again from a story test that did not
            # carry its rows was no outline, so a later row was refused.
            with context("then its scenarios file and story test read into the graph again, and a third row added"):
                with before.all:
                    ToolCall({}, self.project.root).session.session_graph.read_again([self.project.root / SCENARIOS_FILE, self.project.root / SHARED_STORY_TEST])
                    self.adding = _failure(lambda: self.project.call("scenario.new_example", file=SCENARIOS_FILE, read_path=SCENARIO, name="a third project", cells={"project": "billing", "graph": "billing's graph"}))

                with it("should take the row, refusing nothing"):
                    expect(self.adding).to(equal(None))

                with it("should write the row in its story test"):
                    expect((self.project.root / SHARED_STORY_TEST).read_text(encoding="utf-8")).to(contain("    # examples: this checkout, another project, a third project\n"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
