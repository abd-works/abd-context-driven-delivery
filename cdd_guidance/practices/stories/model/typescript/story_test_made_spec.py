"""A story test made in TypeScript or JavaScript: each step no one has written fails, where it held a comment and
passed, and the file imports the project's own story-test library, where it named a fixed path no project had (card
d8a4494eed73)."""

from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[5]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.boards_project import MAP_FILE, BoardsProject  # noqa: E402
from cdd_guidance.practices.stories.model.opened_story_map import StoryMapEditRefused  # noqa: E402
from cdd_guidance.practices.stories.model.story_test_library import StoryTestLibrary  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS  # noqa: E402

FOLDER = "story_tests/show-boards/open-boards/open-any-board"
SCENARIOS, TEST = f"{FOLDER}/open_any_board_story.test.md", f"{FOLDER}/open_any_board_story.test.ts"
STORY = "show-boards/open-boards/open-any-board"
FILES = {
    MAP_FILE: "# (E) Show Boards\n## (E) Open Boards\n### (S) Person --> Open Any Board\n",
    SCENARIOS: (
        "# Sub-epic: Open Boards\n\n## Story: Open Any Board\n\n#### Scenario: Open a board\n\n*When* the Person opens a board\n*Then* the board opens\n\n"
        "#### Scenario Outline: Open by kind\n\n*When* the Person opens a {kind}\n\n#### Examples\n\n| kind |\n|---|\n| drawing |\n"
    ),
}
BESIDE = "story_tests/show-boards/open-boards/close-any-board/close_any_board_story.test"


def imported(extension: str, files: dict[str, str]) -> str:
    """What a story test with extension in the story's folder imports the library of a project of files by."""
    root = Path(SPEC_FOLDERS.made("story-test-library-"))
    for file, text in files.items():
        (root / file).parent.mkdir(parents=True, exist_ok=True)
        (root / file).write_text(text, encoding="utf-8")
    return StoryTestLibrary(root, extension).imported_from(FOLDER)


def importing(module: str) -> str:
    return f'import {{ scenario, story }} from "{module}";\n'


with description("a story test made in TypeScript") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("to which steps and an example are then added"):
        with before.all:
            project = BoardsProject({**FILES, "app/story-test.ts": "export {};\n"})

            def asked(tool: str, path: str = "", **arguments) -> None:
                project.call_from_chat(tool, file=SCENARIOS, read_path=f"{STORY}/{path}".rstrip("/"), **arguments)

            project.call_from_chat("story-map.activate_format", file=SCENARIOS, format="typescript")
            asked("story.make_story_test", language="typescript")
            asked("scenario.new_step", "open-a-board", step_type="then", text="it stays open")
            asked("step.new_continuation", "open-a-board/step-2", keyword="And", text="its name shows")
            asked("scenario.new_example", "open-by-kind", cells={"kind": "table"})
            self.lines = [line.strip() for line in project.text_of(TEST).splitlines()]

        with it("should fail at each step until its code is written"):
            opened = [at for at, line in enumerate(self.lines) if line.startswith(("given(", "when(", "then(", ".and(", "}).and("))]
            expect(len(opened) >= 5).to(equal(True))
            expect({self.lines[at + 1] for at in opened}).to(equal({'throw new Error("not implemented");'}))

        with it("should import the library the project keeps"):
            expect(self.lines).to(contain('import { background, scenario, story } from "../../../../app/story-test";'))

    with context("where a file of a person's that writes no story stands"):
        with before.all:
            project = BoardsProject({**FILES, TEST: "// notes of mine\n"})
            project.call_from_chat("story-map.activate_format", file=SCENARIOS, format="typescript")
            self.refused = ""
            try:
                project.call_from_chat("story.make_story_test", file=SCENARIOS, read_path=STORY, language="typescript")
            except StoryMapEditRefused as refused:
                self.refused = str(refused)
            self.kept = project.text_of(TEST)

        with it("should be refused, naming the file, which stays as it was"):
            expect(self.refused).to(contain(f"{TEST} is there already and writes no story called Open Any Board"))
            expect(self.kept).to(equal("// notes of mine\n"))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()


with description("the story-test library of a project") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with it("should be imported as the nearest story test does, from where the new one stands"):
        files = {"lib/story-test.ts": "", "story_tests/story-test.ts": "", "story_tests/keep-boards/save_story.test.ts": importing("../story-test"), f"{BESIDE}.ts": importing("../../../../lib/story-test.js")}
        expect(imported(".ts", files)).to(equal("../../../../lib/story-test.js"))

    with it("should be imported by the path to it when that story test names a library that is not there"):
        expect(imported(".js", {"story_tests/story-test.js": "", f"{BESIDE}.js": importing("../../../../tests/story-test.js")})).to(equal("../../../story-test.js"))

    with it("should be imported by the name the project's settings give it"):
        expect(imported(".ts", {"tsconfig.json": '{"compilerOptions": {"paths": {"stories/*": ["app/stories/*"]}}}', "app/stories/story-test.ts": "", f"{BESIDE}.ts": importing("stories/story-test")})).to(equal("stories/story-test"))

    with it("should be imported by its path where a story test names it as no setting does"):
        expect(imported(".ts", {"tests/story-test.ts": "", f"{BESIDE}.ts": importing("tests/story-test")})).to(equal("../../../../tests/story-test"))

    with it("should be looked for at the top of the story tests when the project has none yet"):
        expect((imported(".ts", {}), imported(".js", {}))).to(equal(("../../../story-test", "../../../story-test.js")))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
