"""A refresh reads again only the practices its files can change: a practice that reads none of the refreshed files,
held no node read from them, lost no edge of its own to one, and reads after no practice that is read again keeps what
it holds, so a refresh of one story map runs none of Clean Engineering's passes over every class (Ripple-3 part 2, card
bb30815d0a97)."""

import shutil
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS

STORY_MAP = ".context/story-map.md"
CART = "shop/cart.py"
STORY_TEST = "story_tests/buy_thing_1_story.test.md"


def _project(folder: Path) -> None:
    """A story map of two epics, a story test of one of its stories, and a shop of three classes, each calling the
    next."""
    stories = [f"### (S) Shopper --> Buy Thing {index}" for index in range(6)]
    (folder / ".context").mkdir(parents=True)
    (folder / STORY_MAP).write_text("# Story Map\n\n# (E) Shop\n\n## (E) Buy\n\n" + "\n".join(stories) + "\n", encoding="utf-8")
    (folder / "story_tests").mkdir()
    (folder / STORY_TEST).write_text("## Story: Buy Thing 1\n\n### Scenario: Buy one\n", encoding="utf-8")
    (folder / "shop").mkdir()
    for name, called in (("cart", "till"), ("till", "receipt"), ("receipt", "cart")):
        text = f"class {name.title()}:\n    def total(self, other: '{called.title()}') -> int:\n        return other.total(self)\n"
        (folder / f"shop/{name}.py").write_text(text, encoding="utf-8")


class ReadsCounted:
    """How many times each practice of a graph reads its files, counted by its key."""

    def __init__(self, graph: Graph) -> None:
        self.times: dict[str, int] = {}
        for practice in graph.practices.opened.values():
            self._count(practice)

    def _count(self, practice) -> None:
        reading = practice.reading
        reads = reading.read_working_copy

        def read() -> None:
            self.times[practice.key] = self.times.get(practice.key, 0) + 1
            reads()

        reading.read_working_copy = read


with description("a graph's refresh") as self:
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="refreshed-practices-"))
        _project(self.folder)
        self.graph = Graph()
        self.graph.load_working_copy(str(self.folder), {"stories": ".", "clean_engineering": "."}, force=True)
        self.reads = ReadsCounted(self.graph)

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("of a story map alone"):
        with before.all:
            story_map = self.folder / STORY_MAP
            story_map.write_text(story_map.read_text(encoding="utf-8").replace("Buy Thing 0", "Buy Thing Zero"), encoding="utf-8")
            self.reads.times.clear()
            self.graph.refresh([str(story_map)])

        with it("should read Stories again"):
            expect(self.reads.times.get("stories", 0)).to(equal(1))

        with it("should run none of Clean Engineering's passes over its classes"):
            expect(self.reads.times.get("clean_engineering", 0)).to(equal(0))

        with it("should hold the story as the map names it now"):
            names = {node.name for node in self.graph.practices.opened["stories"].reading.in_graph.nodes("Story")}
            expect("Buy Thing Zero" in names and "Buy Thing 0" not in names).to(equal(True))

    with context("of a code file"):
        with before.all:
            cart = self.folder / CART
            cart.write_text(cart.read_text(encoding="utf-8") + "\n    def paid(self) -> bool:\n        return True\n", encoding="utf-8")
            self.reads.times.clear()
            self.graph.refresh([str(cart)])

        with it("should read Clean Engineering again"):
            expect(self.reads.times.get("clean_engineering", 0)).to(equal(1))

        with it("should read Stories again too, as it reads after Clean Engineering"):
            expect(self.reads.times.get("stories", 0)).to(equal(1))

    # Seen on main, 2026-12-11 (card b9893a823107): two story tests deleted while no server held the graph made the
    # refresh after a restart read every practice again, in a worker, for minutes.
    with context("of a story test that is gone"):
        with before.all:
            (self.folder / STORY_TEST).unlink()
            self.reads.times.clear()
            self.graph.refresh([str(self.folder / STORY_TEST)])

        with it("should read Stories again"):
            expect(self.reads.times.get("stories", 0)).to(equal(1))

        with it("should run none of Clean Engineering's passes over its classes"):
            expect(self.reads.times.get("clean_engineering", 0)).to(equal(0))

        with it("should hold no scenario of the story test"):
            names = {node.name for node in self.graph.practices.opened["stories"].reading.in_graph.nodes("Scenario")}
            expect("Buy one" in names).to(equal(False))
