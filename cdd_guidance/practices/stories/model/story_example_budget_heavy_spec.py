"""The person's limit for one node edit, 5 s of CDD's own working time (2026-12-14, mcp-fail-loud), held on story.new_example
(card bcc401f28ddf): an example a story's scenarios share added to it from a chat, written as its first Examples table in
its scenarios file of 250 nodes and on the examples line of its Python story test, on the generated project of 640 stories
(story_tests/generated_stories.py). ``story_map_edits_spec`` holds what the edit writes, on a few stories. The figure is
the seconds of one call, after one on another story as a warm-up, recorded as a measured fact."""

import sys
from pathlib import Path

from expects import be_true, equal, expect
from mamba import after, before, description, it

_REPOSITORY = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(_REPOSITORY / "story_tests"))

from generated_stories import SCENARIOS_FILE, GeneratedStories  # noqa: E402
from harness.metrics.measure_types import SPEED  # noqa: E402
from harness.metrics.measured_fact_log import FactAlreadyRecorded  # noqa: E402
from harness.metrics.measurements import Measurements  # noqa: E402
from harness.metrics.target import Target  # noqa: E402

_CELL = "cdd_guidance/practices/stories/model/story/new-example"
_DATASET = "cdd-stories-250-node-scenarios-file"
_LIMIT_SECONDS = 5.0
_SUB_EPIC = "sell-books/check-out-books"


def _story(name: str) -> str:
    """The path of the story of the scenarios file called name, as a chat names it."""
    return f"{_SUB_EPIC}/{name.lower().replace(' ', '-')}-for-check-out-books"


def _meets(took: float) -> bool:
    """Whether took, recorded as the measured fact of the edit on the commit checked out, keeps to the limit. One figure
    for each commit is kept, so a second run on a commit is only judged."""
    target = Target(_CELL, SPEED, _LIMIT_SECONDS, _DATASET)
    try:
        Measurements(_REPOSITORY).record(target, took)
    except FactAlreadyRecorded:
        pass
    return target.met_by(took)


with description("a story of a scenarios file of 250 nodes, its story test in Python, given an example its scenarios share") as self:
    with before.all:
        self.stories = GeneratedStories()
        self.stories.call("story.new_example", file=SCENARIOS_FILE, read_path=_story("Pay By Voucher"), cells={"book": "Warm Up"}, name="warm up order")
        self.added = self.stories.call("story.new_example", file=SCENARIOS_FILE, read_path=_story("Pay By Card"), cells={"book": "Grand Atlas"}, name="atlas order")

    with after.all:
        self.stories.close()

    with it("should write the example in the scenarios file and on its story test's examples line"):
        expect(self.stories.written_in("Grand Atlas")).to(equal((1, 1)))

    with it("should take the example within its limit, recorded as the edit's measured fact"):
        expect(_meets(self.added.seconds)).to(be_true)
