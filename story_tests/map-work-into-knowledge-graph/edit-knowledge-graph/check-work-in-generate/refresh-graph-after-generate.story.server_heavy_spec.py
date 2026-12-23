"""Refresh Graph After Generate, held to the speed targets its scenarios write: ``graph.refresh`` called from a chat with
the files a generate wrote, on a generated project with a story map as large as this repository's, timed from the call to
its answer."""

import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[3]
for _folder in (_REPO, _REPO / "story_tests"):
    if str(_folder) not in sys.path:
        sys.path.insert(0, str(_folder))

from expects import contain, equal, expect
from mamba import after, before, context, description, it

from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(_REPO).ensure_import_path()

from generated_stories import STORY_MAP, GeneratedStories  # noqa: E402
from written_targets import WrittenTargets  # noqa: E402

_STORY = "map-work-into-knowledge-graph/edit-knowledge-graph/check-work-in-generate/refresh-graph-after-generate"
_TARGETS = WrittenTargets("story_tests/map-work-into-knowledge-graph/edit-knowledge-graph/check-work-in-generate/check_work_in_generate_story.test.md")


class _Refreshed:
    """files written again and refreshed, the second time of two: the first is the warm-up."""

    def __init__(self, stories: GeneratedStories, *files: str) -> None:
        stories.write_again(*files)
        stories.call("graph.refresh", paths=list(files))
        outside = stories.nodes_outside(*files)
        words = stories.write_again(*files)
        self.seconds = stories.call("graph.refresh", paths=list(files)).seconds
        self.files_held_as_written = stories.nodes_saying(words)
        self.nodes_elsewhere_changed = stories.nodes_outside(*files) - outside


with description("the graph of a project with a story map the size of this repository's, refreshed after a generate") as self:
    with before.all:
        self.stories = GeneratedStories()

    with after.all:
        self.stories.close()

    with context("that wrote one Python story test"):
        with before.all:
            self.files = self.stories.python_story_tests[:1]
            self.refreshed = _Refreshed(self.stories, *self.files)

        with it("should hold that story test as it is written now"):
            expect(self.refreshed.files_held_as_written).to(equal(self.files))

        with it("should keep the stories of every other file"):
            expect(self.refreshed.nodes_elsewhere_changed).to(equal(0))

        with it("should keep to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/one-written-python-story-test-is-refreshed", self.refreshed.seconds)).to(equal(""))

    with context("that wrote five scenarios files and story tests"):
        with before.all:
            self.files = self.stories.five_written_files
            self.refreshed = _Refreshed(self.stories, *self.files)

        with it("should hold the five files as they are written now"):
            expect(self.refreshed.files_held_as_written).to(equal(sorted(self.files)))

        with it("should keep the stories of every other file"):
            expect(self.refreshed.nodes_elsewhere_changed).to(equal(0))

        with it("should keep to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/five-written-files-are-refreshed-together", self.refreshed.seconds)).to(equal(""))

    with context("that wrote the story map"):
        with before.all:
            self.refreshed = _Refreshed(self.stories, STORY_MAP)

        with it("should hold the story map as it is written now"):
            expect(self.refreshed.files_held_as_written).to(contain(STORY_MAP))

        with it("should keep the scenarios of each story"):
            expect(self.refreshed.nodes_elsewhere_changed).to(equal(0))

        with it("should keep to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/the-written-story-map-is-refreshed", self.refreshed.seconds)).to(equal(""))

    with context("with the story map, one of its stories renamed by hand"):
        with before.all:
            # The first is the warm-up.
            self.stories.rename_a_story_by_hand()
            self.stories.call("graph.refresh", paths=[STORY_MAP])
            self.outside = self.stories.nodes_outside(STORY_MAP)
            self.name = self.stories.rename_a_story_by_hand()
            self.seconds = self.stories.call("graph.refresh", paths=[STORY_MAP]).seconds

        with it("should hold that story under its new name"):
            expect(self.stories.nodes_saying(self.name)).to(equal([STORY_MAP]))

        with it("should keep the scenarios of every other story"):
            expect(self.stories.nodes_outside(STORY_MAP)).to(equal(self.outside))

        with it("should keep to the target its scenario writes"):
            expect(_TARGETS.missed(f"{_STORY}/the-story-map-with-one-story-renamed-by-hand-is-refreshed", self.seconds)).to(equal(""))
