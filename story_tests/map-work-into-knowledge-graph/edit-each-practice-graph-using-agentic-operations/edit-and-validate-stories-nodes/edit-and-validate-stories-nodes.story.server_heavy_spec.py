"""Edit And Validate Stories Nodes, held to the speed targets its scenarios write: ``validate.validate`` called from a chat
with files written since the graph read them, on a generated project with a story map as large as this repository's, timed
from the call to its answer. Each file is written to break a rule, so the answer names the words it holds now."""

import sys
from collections.abc import Callable
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
for _folder in (_REPO, _REPO / "story_tests"):
    if str(_folder) not in sys.path:
        sys.path.insert(0, str(_folder))

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO).ensure_import_path()

from generated_stories import STORY_MAP, GeneratedStories  # noqa: E402
from written_targets import WrittenTargets  # noqa: E402

_STORY = "map-work-into-knowledge-graph/edit-each-practice-graph-using-agentic-operations/edit-and-validate-stories-nodes"
_TARGETS = WrittenTargets(f"story_tests/{_STORY}/edit_and_validate_stories_nodes_story.test.md")


class _Checked:
    """files written again and checked at fidelity, the second time of two: the first is the warm-up. write writes them
    and answers the words that break the rule."""

    def __init__(self, stories: GeneratedStories, fidelity: str, *files: str, write: Callable[[], str] | None = None) -> None:
        for _ in range(2):
            self.words = write() if write is not None else stories.write_again(*files)
            answered = stories.call("validate.validate", guidance=f"stories-{fidelity}", paths=list(files))
        self.seconds = answered.seconds
        self.violations = [line for line in answered.answer.split("\\n") if "[graph rule]" in line and self.words in line]

    def files_reported(self, *files: str) -> list[str]:
        """Those of files a violation that quotes the words written now names."""
        return [file for file in files if any(f"[{file}]" in line for line in self.violations)]


with description("files of a project with a story map the size of this repository's, written since its graph read them and checked against the Stories rules") as self:
    with before.all:
        self.stories = GeneratedStories()

    with after.all:
        self.stories.close()

    with context("one Python story test"):
        with before.all:
            self.files = self.stories.python_story_tests[:1]
            self.checked = _Checked(self.stories, "scenarios", *self.files)

        with it("should report a violation in what it says now"):
            expect(self.checked.files_reported(*self.files)).to(equal(self.files))

        with it("should keep to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/one-written-python-story-test-is-checked", self.checked.seconds)).to(equal(""))

    with context("five scenarios files and story tests together"):
        with before.all:
            self.files = self.stories.five_written_files
            self.checked = _Checked(self.stories, "scenarios", *self.files)

        with it("should report a violation in what each says now"):
            expect(self.checked.files_reported(*self.files)).to(equal(self.files))

        with it("should keep to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/five-written-files-are-checked-together", self.checked.seconds)).to(equal(""))

    with context("the story map"):
        with before.all:
            self.checked = _Checked(self.stories, "story-map", STORY_MAP)

        with it("should report a violation in what it says now"):
            expect(self.checked.files_reported(STORY_MAP)).to(equal([STORY_MAP]))

        with it("should keep to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/the-written-story-map-is-checked", self.checked.seconds)).to(equal(""))

    with context("the story map, one of its stories renamed by hand"):
        with before.all:
            self.checked = _Checked(self.stories, "story-map", STORY_MAP, write=self.stories.rename_a_story_by_hand)

        with it("should report a violation of that story under its new name"):
            expect(self.checked.files_reported(STORY_MAP)).to(equal([STORY_MAP]))

        with it("should keep to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/the-story-map-with-one-story-renamed-by-hand-is-checked", self.checked.seconds)).to(equal(""))
