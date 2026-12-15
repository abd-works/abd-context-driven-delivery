"""An edit of an And or But step, which TypeScript writes as a call chained onto the step before it: taken out of a plain
scenario and of the scenario of each row of an outline, its code named, where it stayed and CDD said it was written. And
of a step below one whose code holds a closing mark in a text, which the reader took for the scenario's end, so the edit
was lost and nobody was told (card d8a4494eed73)."""

from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

FOLDER = "story_tests/show-boards/open-boards/open-any-board"
SCENARIOS, TEST = f"{FOLDER}/open_any_board_story.test.md", f"{FOLDER}/open_any_board_story.test.ts"
STORY = "show-boards/open-boards/open-any-board"


def scenario(name: str, kind: str) -> str:
    return (
        f'  scenario("{name}", ({{ when, then }}) => {{\n    when("the Person opens a {kind}", () => {{\n      open("{kind})}}");\n    }});\n'
        f'    then("the board opens", () => {{\n      expectOpen("{kind}");\n    }}).and("the {kind} shows", () => {{\n      expectShown("{kind}");\n    }});\n  }});\n'
    )


SEED = 'import { scenario, story } from "../../../story-test";\n\nstory("Open Any Board", () => {\n' + "\n".join((scenario("Open a board", "board"), scenario("Open by kind | drawing", "drawing"), scenario("Open by kind | table", "table"))) + "});\n"
FILES = {
    MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n",
    SCENARIOS: (
        "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario: Open a board\n\n*When* the Person opens a board\n*Then* the board opens  \n*And* the board shows\n\n"
        "#### Scenario Outline: Open by kind\n\n*When* the Person opens a {kind}\n*Then* the board opens  \n*And* the {kind} shows\n\n#### Examples\n\n| kind |\n|---|\n| drawing |\n| table |\n"
    ),
    TEST: SEED,
}


def chained(kind: str) -> str:
    """The And of the scenario that opens a board of kind, from the line its call opens on."""
    return f').and("the {kind} shows", () => {{\n      expectShown("{kind}");\n    }}'


def edited(tool: str, path: str, **arguments) -> tuple[list[str], list[str]]:
    """The story test once tool edited the step at path, and after two synchs; and the code its answer says it took."""
    project = BoardsProject(FILES)
    project.call_from_chat("story-map.activate_format", file=SCENARIOS, format="typescript")
    project.call_from_chat(tool, file=SCENARIOS, read_path=f"{STORY}/{path}", **arguments)
    texts, taken = [project.text_of(TEST)], project.sent.get("code_taken", "").splitlines()[1:]
    for _ in range(2):
        project.synch()
        texts.append(project.text_of(TEST))
    return texts, [line.partition(": ")[2] for line in taken]


with description("an And step of a TypeScript story test") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("removed from a plain scenario"):
        with before.all:
            self.texts, self.taken = edited("step.remove", "open-a-board/step-2/step-1")

        with it("should take its call out of the chain, the step before it left, and name its code"):
            expect(self.texts).to(equal([SEED.replace(chained("board"), "")] * 3))
            expect(self.taken).to(equal(['expectShown("board");']))

    with context("removed from an outline, whose story test writes each row as a scenario of its own"):
        with before.all:
            self.texts, self.taken = edited("step.remove", "open-by-kind/step-2/step-1")

        with it("should take its call out of each row's scenario, and name the code of each"):
            expect(self.texts).to(equal([SEED.replace(chained("drawing"), "").replace(chained("table"), "")] * 3))
            expect(self.taken).to(equal(['expectShown("drawing");', 'expectShown("table");']))

    with context("renamed, below a step whose code holds a closing mark in a text"):
        with before.all:
            self.texts, _ = edited("step.rename", "open-a-board/step-2/step-1", name="the board is shown")

        with it("should say its new words in its call"):
            expect(self.texts).to(equal([SEED.replace('"the board shows"', "'the board is shown'")] * 3))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
