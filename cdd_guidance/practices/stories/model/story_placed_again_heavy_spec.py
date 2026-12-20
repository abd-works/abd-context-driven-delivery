"""The person's limit for reading one story renamed on the story map by hand: 5 s of CDD's own working time (2026-12-14,
card 55f0218e9885), on a generated project with as many stories and story tests as this repository has. The refresh read
every story test again for the one story, 17.2 to 17.7 s on this repository. ``story_placed_again_spec`` holds which files
are read, on a few stories. The project is a session's, its graph opened by names as the cdd server opens it, so the
rename is a hand edit like any other, made in the story test and its folder as story.rename makes it (``hand_edits_spec``).
The figure is the time of one refresh in this process, its rules run, after a first one as a warm-up, recorded as a
measured fact."""

import time
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.edited_bookshop import Shop
from harness.graph.file_lines import long_path
from harness.metrics.measure_types import SPEED
from harness.metrics.measured_fact_log import FactAlreadyRecorded
from harness.metrics.measurements import Measurements
from harness.metrics.target import Target
from space.session.spec_support.folder_reaper import remove_folder

_REPOSITORY = Path(__file__).resolve().parents[4]
_STORY_MAP = ".context/story-map.md"
_DATASET = "640-stories-160-story-tests"
_RENAMED = f"story/rename/hand-edit/{_DATASET}"
_LIMIT_SECONDS = 5.0
_EPICS = ("Books", "Stock", "Accounts", "Readers", "Events", "Games", "Parcels", "Shifts")
_SUB_EPICS = ("Find", "Return", "Announce", "Price", "Count", "Move", "Close", "Check")
_STORIES = ("By Card", "By Voucher", "By Invoice", "On Pickup", "In Two Parts", "By Bank", "By Phone", "At Desk", "By Gift", "Next Month")
# The first stories of the first sub-epics of each epic have a story test each: 8 x 4 x 5 files of 8 scenarios.
_SUB_EPICS_TESTED = 4
_STORIES_TESTED = 5
_SCENARIOS = 8
_TILL = "class Till:\n    def open(self):\n        return self\n\n    def take(self, price):\n        self.held = price\n"


class _ManyStoryTests:
    """The generated project, its graph read whole, its story map changed as a person's editor changes it."""

    def __init__(self) -> None:
        files = {_STORY_MAP: "\n\n".join(_map_lines()) + "\n", "shop/till.py": _TILL}
        for epic in _EPICS:
            for sub_epic in _SUB_EPICS[:_SUB_EPICS_TESTED]:
                for story in _STORIES[:_STORIES_TESTED]:
                    files.update([_story_test(f"Sell {epic}", f"{sub_epic} {epic}", f"{sub_epic} {epic} {story}")])
        self._shop = Shop(files, chosen=(("acceptance_tests", "python"),))
        self.root = self._shop.project
        self._shop.call("story-map.show", file=_STORY_MAP)
        self._graph = self._shop.graph
        # A session's graph reads a story's files when the story is opened: every story test is opened, as each story
        # shown with its scenarios is.
        self._graph.reads.open_files([self.root / file for file in files if file.startswith("story_tests/")])

    def seconds_to_rename(self, old: str, new: str) -> float:
        """The seconds a refresh of the story map took once the story called old was renamed new in its file."""
        path = long_path(self.root / _STORY_MAP)
        text = path.read_text(encoding="utf-8")
        path.write_text(text.replace(f"--> {old}\n", f"--> {new}\n"), encoding="utf-8")
        started = time.perf_counter()
        self._graph.reads.refresh([str(self.root / _STORY_MAP)], checks=True)
        return time.perf_counter() - started

    def scenarios_by_story(self) -> dict[str, int]:
        """How many scenarios the graph holds under each story that has any, by the story's name."""
        stories = self._graph.practices.named("stories").reading.in_graph.nodes("Story")
        counts = {story.name: len(self._graph.edges.from_parent("scenarios", story)) for story in stories}
        return {name: count for name, count in counts.items() if count}

def _story_test(epic: str, sub_epic: str, story: str) -> tuple[str, str]:
    """The story test of story, by its file under the folder its epic, sub-epic and story name, and its text."""
    folder = "/".join(name.lower().replace(" ", "-") for name in (epic, sub_epic, story))
    opening = f'from shop.till import Till\nfrom story_test import and_, given, scenario, story, then, when\n\n# Story: {story}\nwith story("{story}"):\n'
    scenarios = "".join(_scenario_lines(story, books) for books in range(1, _SCENARIOS + 1))
    return f"story_tests/{folder}/{story.lower().replace(' ', '_')}_story.test.py", opening + scenarios


def _map_lines() -> list[str]:
    """The story map: 8 epics of 8 sub-epics of 10 stories."""
    lines = []
    for epic in _EPICS:
        lines.append(f"# (E) Sell {epic}")
        for sub_epic in (f"{each} {epic}" for each in _SUB_EPICS):
            lines.append(f"## (E) {sub_epic}")
            lines.extend(f"### (S) Customer --> {sub_epic} {story}" for story in _STORIES)
    return lines


def _scenario_lines(story: str, books: int) -> str:
    """One scenario of a story test, of 6 steps, three of them calling the till or reading it."""
    steps = [
        ("given", f"a till for {story}", "till = Till()"),
        ("and_", f"a basket of {books} books", f"basket = {books}"),
        ("when", f"the Customer pays for {books} books", "till.open()\n            till.take(basket)"),
        ("then", f"the till holds the price of {books}", "assert till.held == basket"),
        ("and_", f"the basket holds {books} books", "assert basket"),
        ("and_", f"the receipt lists {books} books", "assert till"),
    ]
    written = "".join(f'        with {keyword}("{said}"):\n            {body}\n' for keyword, said, body in steps)
    return f'    with scenario("{story} for {books} books"):\n{written}'


def _meets(took: float) -> bool:
    """Whether took, recorded as the measured fact of the rename on the commit checked out, keeps to the limit. One
    figure for each commit is kept, so a second run on a commit is only judged."""
    target = Target(_RENAMED, SPEED, _LIMIT_SECONDS, _DATASET)
    try:
        Measurements(_REPOSITORY).record(target, took)
    except FactAlreadyRecorded:
        pass
    return target.met_by(took)


with description("a graph of 640 stories and 160 story tests") as self:
    with before.all:
        self.stories = _ManyStoryTests()

    with after.all:
        remove_folder(self.stories.root)

    with context("with one story that has a story test renamed on the story map by hand"):
        with before.all:
            # The first is the warm-up.
            self.stories.seconds_to_rename("Find Books By Card", "Find Books By Cheque")
            self.held = self.stories.scenarios_by_story()
            self.took = self.stories.seconds_to_rename("Find Stock By Voucher", "Find Stock By Coupon")

        with it("should keep the scenarios of every story test, the renamed story's under its new name"):
            renamed = {("Find Stock By Coupon" if name == "Find Stock By Voucher" else name): count for name, count in self.held.items()}
            expect((len(self.held), self.stories.scenarios_by_story())).to(equal((160, renamed)))

        with it("should read the map again within the person's limit for it"):
            expect(_meets(self.took)).to(equal(True))
