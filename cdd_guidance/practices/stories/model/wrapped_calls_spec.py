"""A story test whose calls a formatter wrapped over lines, as Black and Prettier write a long one: ``with when(`` with its
words on the next line. Each step is at its call, so an edit of it writes its own lines, and a removal names the code it
takes. A step written so was held on the line of its words, or at the same words of another scenario (card d8a4494eed73)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

FOLDER = "story_tests/show-boards/open-boards/open-any-board"
SCENARIOS = f"{FOLDER}/open_any_board_story.test.md"
PYTHON, TYPESCRIPT, JAVASCRIPT = (f"{FOLDER}/open_any_board_story.test.{suffix}" for suffix in ("py", "ts", "js"))
STORY = "show-boards/open-boards/open-any-board"
FILES = {
    MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n",
    SCENARIOS: (
        "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n### Background\n\n*Given* the session is open\n\n#### Scenario: Open a board\n\n*Given* the session holds a board  \n*And* the board is new\n*When* the Person presses the board\n"
        "*Then* the board opens  \n*And* the list closes  \n*But* the menu stays\n\n#### Scenario: Press it again\n\n*When* the Person presses the board\n*Then* the board closes\n\n"
        "#### Scenario Outline: Open by kind\n\n*When* the Person opens a {kind}\n*Then* the {kind} shows\n\n#### Examples\n\n| kind |\n|---|\n| drawing |\n| table |\n"
    ),
}


def _python(call: str, words: str, code: str) -> str:
    return f'        with {call}(\n            "{words}"\n        ):\n            {code}\n'


def _python_scenario(name: str, *steps: tuple[str, str, str]) -> str:
    return f'    with scenario(\n        "{name}"\n    ):\n' + "".join(_python(*step) for step in steps)


def _script(call: str, words: str, code: str) -> str:
    return f'{call}(\n        "{words}",\n        () => {{\n          {code};\n        }},\n      )'


def _script_scenario(name: str, *chains: tuple[tuple[str, str, str], ...]) -> str:
    steps = "".join("      " + "".join(_script(*step) for step in chain) + ";\n" for chain in chains)
    return f'  scenario(\n    "{name}",\n    ({{ given, when, then }}) => {{\n{steps}    }},\n  );\n'


HOLDS, NEW = ("given", "the session holds a board", "hold_a_board()"), ("the board is new", "make_it_new()")
PRESSES, OPENS = ("when", "the Person presses the board", "press()"), ("then", "the board opens", "expect_open()")
CLOSES, STAYS = ("the list closes", "expect_closed()"), ("the menu stays", "expect_menu()")
AGAIN = ("when", "the Person presses the board", "press_again()"), ("then", "the board closes", "expect_board_closed()")


def _by_kind(kind: str) -> tuple[tuple[str, str, str], ...]:
    return ("when", f"the Person opens a {kind}", f'open_a("{kind}")'), ("then", f"the {kind} shows", f'expect_shown("{kind}")')


IN_PYTHON = (
    'from story_test import and_, background, but_, given, scenario, story, then, when\n\nwith story("Open Any Board"):\n    with background.each:\n'
    + _python("given", "the session is open", "open_session()")
    + "\n"
    + "\n".join(
        (
            _python_scenario("Open a board", HOLDS, ("and_", *NEW), PRESSES, OPENS, ("and_", *CLOSES), ("but_", *STAYS)),
            _python_scenario("Press it again", *AGAIN),
            *(_python_scenario(f"Open by kind | {kind}", *_by_kind(kind)) for kind in ("drawing", "table")),
        )
    )
)
IN_SCRIPT = (
    'import { background, scenario, story } from "../../../story-test";\n\nstory("Open Any Board", () => {\n  background("each", ({ given }) => {\n      '
    + _script("given", "the session is open", "open_session()")
    + ";\n  });\n\n"
    + "\n".join(
        (
            _script_scenario("Open a board", (HOLDS, (".and", *NEW)), (PRESSES,), (OPENS, (".and", *CLOSES), (".but", *STAYS))),
            _script_scenario("Press it again", *((step,) for step in AGAIN)),
            *(_script_scenario(f"Open by kind | {kind}", *((step,) for step in _by_kind(kind))) for kind in ("drawing", "table")),
        )
    )
    + "});\n"
)
WRITTEN = {PYTHON: IN_PYTHON, TYPESCRIPT: IN_SCRIPT, JAVASCRIPT: IN_SCRIPT}
FORMATS = {PYTHON: "python", TYPESCRIPT: "typescript", JAVASCRIPT: "javascript"}
# Each removal made in turn in one project, with the code of a person's it takes.
REMOVALS = (
    ("step.remove", "open-a-board/step-3/step-2", ["expect_menu()"]),
    ("step.remove", "open-a-board/step-3/step-1", ["expect_closed()"]),
    ("step.remove", "open-a-board/step-2", ["press()"]),
    ("step.remove", "open-a-board/step-1", ["hold_a_board()", "make_it_new()"]),
    ("step.remove", "open-by-kind/step-1", ['open_a("drawing")', 'open_a("table")']),
    ("example.remove", "open-by-kind/example-1", ['expect_shown("drawing")']),
    ("scenario.remove", "press-it-again", ["press_again()", "expect_board_closed()"]),
    ("background.remove", "background", ["open_session()"]),
)
# What each node said, and where it is.
WORDS = {
    "step-1": HOLDS[1],
    "step-1/step-1": NEW[0],
    "step-2": PRESSES[1],
    "step-3": OPENS[1],
    "step-3/step-1": CLOSES[0],
    "step-3/step-2": STAYS[0],
}


class Wrapped:
    """The seed project whose story test is file, its calls wrapped, as edits called from a chat leave it."""

    def __init__(self, file: str) -> None:
        self.file = file
        self._project = BoardsProject({**FILES, file: WRITTEN[file]}, toolsets=("cdd_guidance.practices.stories.model.story_map:Background",))
        if file != PYTHON:
            self._project.call_from_chat("story-map.activate_format", file=SCENARIOS, format=FORMATS[file])

    @property
    def text(self) -> str:
        return self._project.text_of(self.file)

    def edit(self, tool: str, path: str, **arguments) -> None:
        """tool on the node at path, which the story test's format has to take."""
        self._project.call_from_chat(tool, file=SCENARIOS, read_path=f"{STORY}/{path}", **arguments)
        failed = self._project.failure_of(FORMATS[self.file])
        if failed:
            raise AssertionError(f"{tool} on {path}: {failed}")

    def removed(self, tool: str, path: str) -> tuple[list[str], list[str]]:
        """The code of a person's that tool took out of the story test, and the lines its answer says it took."""
        before = self.text.splitlines()
        self.edit(tool, path)
        left = self.text.splitlines()
        gone = [f"{at}: {line.strip()}" for at, line in enumerate(before, start=1) if line.strip().rstrip(";").endswith(")") and line.strip()[0].isalpha() and line not in left]
        told = self._project.sent.get("code_taken", "").splitlines()
        return [line.partition(": ")[2].rstrip(";") for line in gone], [f"{self.file} said wrong: {told}"] if told != [self.file, *gone] else []

    def changed_by_synch(self) -> list[str]:
        """The story test when a synch writes it again, though nothing waits."""
        before = self.text
        self._project.synch()
        return [] if self.text == before else [self.text]


def removals_in(file: str) -> list[tuple[str, str, list[str], list[str]]]:
    """Each of REMOVALS made in turn in file, with the code it took and what its answer said wrong."""
    project = Wrapped(file)
    made = [(tool, path, *project.removed(tool, path)) for tool, path, _ in REMOVALS]
    return [*made, *project.changed_by_synch()]


def renames_in(file: str) -> str:
    """file once each node of WORDS, then its scenario, says something new."""
    project = Wrapped(file)
    for path, words in WORDS.items():
        project.edit("step.rename", f"open-a-board/{path}", name=f"{words} now")
    project.edit("scenario.rename", "open-a-board", name="Open one board")
    return project.text


def renamed(text: str, quote: str) -> str:
    """text as ``renames_in`` should leave it, its language's calls written in quote: every other character as it was."""
    for words in WORDS.values():
        text = text.replace(f'"{words}"', f"{quote}{words} now{quote}", 1)
    return text.replace('"Open a board"', f"{quote}Open one board{quote}")


def steps_in(file: str) -> str:
    """file once a When is added after the Then of "Press it again", and its second step moved before its first. A Then
    added there would be chained onto its Then as an And (card 27a56b0a00bc)."""
    project = Wrapped(file)
    project.edit("scenario.new_step", "press-it-again", step_type="when", text="the Person presses the list")
    project.edit("step.move_before", "press-it-again/step-2", other={"file": SCENARIOS, "read_path": f"{STORY}/press-it-again/step-1"})
    return project.text


TAKEN = [(tool, path, code, []) for tool, path, code in REMOVALS]


with description("a story test whose calls are wrapped over lines") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("in Python"):
        with before.all:
            self.taken, self.text, self.moved = removals_in(PYTHON), renames_in(PYTHON), steps_in(PYTHON)

        with it("should lose the code of each step, scenario, example and Background removed and no other, the answer naming it"):
            expect(self.taken).to(equal(TAKEN))

        with it("should say the new words of a step and a scenario where it said the old"):
            expect(self.text).to(equal(renamed(IN_PYTHON, '"')))

        with it("should write a step added last, and one moved before another, each with its code"):
            first, then = (_python(*step) for step in AGAIN)
            added = '        with when("the Person presses the list"):\n            raise NotImplementedError\n'
            expect(self.moved).to(equal(IN_PYTHON.replace(first + then, then + first + added)))

    with context("in Python, with a Then added after the Then of a scenario whose last calls are wrapped"):
        with before.all:
            project = Wrapped(PYTHON)
            project.edit("scenario.new_step", "open-a-board", step_type="then", text="the board flashes")
            self.text = project.text

        with it("should write it as an And after the scenario's last wrapped call"):
            expect(self.text).to(contain(_python("but_", *STAYS) + '        with and_("the board flashes"):\n            raise NotImplementedError\n'))

    with context("in TypeScript"):
        with before.all:
            self.taken, self.text, self.moved = removals_in(TYPESCRIPT), renames_in(TYPESCRIPT), steps_in(TYPESCRIPT)

        with it("should lose the code of each step, scenario, example and Background removed and no other, the answer naming it"):
            expect(self.taken).to(equal(TAKEN))

        with it("should say the new words of a step and a scenario where it said the old"):
            expect(self.text).to(equal(renamed(IN_SCRIPT, "'")))

        with it("should write a step added last, and one moved before another, each with its code"):
            first, then = (f"      {_script(*step)};\n" for step in AGAIN)
            expect(self.moved).to(contain(f"{then}{first}      when('the Person presses the list', () => {{"))

    with context("in JavaScript"):
        with before.all:
            self.taken = removals_in(JAVASCRIPT)

        with it("should lose the code of each step, scenario, example and Background removed and no other, the answer naming it"):
            expect(self.taken).to(equal(TAKEN))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
