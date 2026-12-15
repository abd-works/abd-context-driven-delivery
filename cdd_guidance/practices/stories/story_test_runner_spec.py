"""A story test's scenarios run inside the shared fixtures of its story tree: every ``story_fixtures.py`` in the story
file's folder or a folder above it whose ``around_scenario()`` the story_test runner enters before each scenario's first
given and leaves after its last then, so what a scenario opens is closed when it ends (card 4eeb9d1d1fcc)."""

import shutil
import sys
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it
from mamba.loader import Loader
from mamba.reporter import Reporter
from mamba.runnable import ExecutionContext

sys.path.insert(0, str(Path(__file__).parent / "templates" / "py"))
import story_test  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

_FIXTURES = '''import contextlib
from pathlib import Path

EVENTS = Path(__file__).with_name("events.txt")


@contextlib.contextmanager
def around_scenario():
    with EVENTS.open("a", encoding="utf-8") as events:
        events.write("enter\\n")
    try:
        yield
    finally:
        with EVENTS.open("a", encoding="utf-8") as events:
            events.write("leave\\n")
'''

_STORY = '''from pathlib import Path

from story_test import given, scenario, story, then

EVENTS = Path(__file__).parents[1] / "events.txt"


def note(event):
    with EVENTS.open("a", encoding="utf-8") as events:
        events.write(event + "\\n")


with story("Note what runs"):
    with scenario("Note it"):
        with given("a given"):
            note("{given}")
            {failure}
        with then("a then"):
            note("then")
'''


def _ran(folder: Path, given: str, failure: str = "pass") -> list[str]:
    """What a story test noted, run in stories/ below folder, with the fixtures in folder above it: its one scenario's
    given notes given and runs failure, and its then notes then."""
    (folder / "story_fixtures.py").write_text(_FIXTURES, encoding="utf-8")
    story_file = folder / "stories" / "note_what_runs_story.test.py"
    story_file.parent.mkdir()
    story_file.write_text(_STORY.format(given=given, failure=failure), encoding="utf-8")
    module = story_test.load_story_module(str(story_file))
    reporter = Reporter()
    reporter.start()
    for group in Loader().load_examples_from(module):
        group.execute(reporter, ExecutionContext())
    return (folder / "events.txt").read_text(encoding="utf-8").split()


with description("a story test's scenario"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="story-fixtures-"))

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a story_fixtures.py in a folder above the story file"):
        with it("runs inside its around_scenario, entered before the first given and left after the last then"):
            expect(_ran(self.folder, "given")).to(equal(["enter", "given", "then", "leave"]))

    with context("whose given fails"):
        with it("still leaves the fixtures it entered"):
            expect(_ran(self.folder, "failing", "raise RuntimeError('the given fails')")[-1]).to(equal("leave"))


_BACKGROUND = '''    with background.{scope}:
        with given("a cart is open"):
            note("cart")
        with and_("the till is open"):
            note("till")
'''
_SCENARIOS = '''    with scenario("Add one"):
        with given("a book"):
            note("book")
        with then("it is held"):
            note("one")

    with scenario("Add two"):
{among}        with given("two books"):
            note("books")
        with then("both are held"):
            note("two")
'''


def _ran_with(folder: Path, body: str) -> list[str]:
    """What the steps of a story with body noted, in the order they ran, and which of its examples failed."""
    story_file = folder / "add_book_story.test.py"
    story_file.write_text(f"from __future__ import annotations\n\nfrom story_test import and_, background, given, scenario, story, then\n\nNOTED = []\nnote = NOTED.append\n\nwith story(\"Add Book\"):\n{body}", encoding="utf-8")
    module = story_test.load_story_module(str(story_file))
    reporter = Reporter()
    reporter.start()
    for group in Loader().load_examples_from(module):
        group.execute(reporter, ExecutionContext())
    return [*module.NOTED, *(f"failed: {example.name}" for example in reporter.failed_examples)]


def _indented(text: str) -> str:
    return "".join(f"    {line}" if line.strip() else line for line in text.splitlines(True))


# Card 934afc5ccc2b: a background the CDD tools write stands beside the scenarios, and its givens ran before none of them.
with description("a story test's background") as self:
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made(prefix="story-background-"))
        self.ran = lambda body: _ran_with(self.folder, body)
        self.scenarios = _SCENARIOS.format(among="")

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should run before each scenario beside it, whatever it is called"):
        each = ["cart", "till", "book", "one", "cart", "till", "books", "two"]
        expect([self.ran(_BACKGROUND.format(scope=scope) + self.scenarios) for scope in ("each", "background")]).to(equal([each] * 2))

    with it("should run before each scenario in its block"):
        expect(self.ran(_BACKGROUND.format(scope="each") + _indented(self.scenarios))).to(equal(["cart", "till", "book", "one", "cart", "till", "books", "two"]))

    with it("should fail the scenarios beside it when a given of it fails"):
        failing = _BACKGROUND.format(scope="background").replace('note("till")', 'raise AssertionError("the till is shut")')
        expect(self.ran(failing + self.scenarios)).to(equal(["cart", "cart", "failed: it Then it is held", "failed: it Then both are held"]))

    with it("should run once for the story when it is for all, beside another before each"):
        each = _BACKGROUND.format(scope="each").replace("cart", "clerk").replace("till", "lamp")
        expect(self.ran(_BACKGROUND.format(scope="all") + each + self.scenarios)).to(equal(["cart", "till", "clerk", "lamp", "book", "one", "clerk", "lamp", "books", "two"]))

    with it("should run before the givens after it, for the one scenario it is written in"):
        expect(self.ran(_SCENARIOS.format(among=_indented(_BACKGROUND.format(scope="background"))))).to(equal(["book", "one", "cart", "till", "books", "two"]))
