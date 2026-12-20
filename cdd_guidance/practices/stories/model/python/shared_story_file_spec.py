"""A Python shared story file read as the code of its stories' scenarios: each step's code from its function, and each
example from the fixture its examples module builds; and a render of it to markdown, with its steps and its examples."""

import tempfile
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.python.python_story_map import PythonStoryMap
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_EXAMPLES = '''\
from dataclasses import dataclass


@dataclass(frozen=True)
class SessionSeed:
    name: str
    title: str


CHECKOUT_FLOW = SessionSeed("checkout-flow", "Checkout flow")
CHECKOUT_FLOW_TEXT = "Pay for the basket."
BILLING_REPORT = SessionSeed("billing-report", "Billing report")
'''

_SHARED = '''\
"""Edit Ticket Text. Map: story-map.md."""

from shop.shop_examples import BILLING_REPORT, CHECKOUT_FLOW, CHECKOUT_FLOW_TEXT

shared_stories = SharedStories("Maintain Tickets")


def board_of(world):
    return world.Board.load().show()


@shared_stories.scenario("Edit Ticket Text", "Show a ticket's text")
def _(s):
    @s.given("the ticket checkout-flow holds Pay for the basket.")
    def _(world):
        world.project.seed_session(CHECKOUT_FLOW)

    @s.when("the Person opens the board")
    def _(world):
        world.board = board_of(world)

    @s.then("checkout-flow's card shows Pay for the basket.")
    def _(world):
        expect(world.Ticket.card(CHECKOUT_FLOW.name)).to(equal(CHECKOUT_FLOW_TEXT))

    @s.and_("its card is open")
    def _(world):
        pass  # BILLING_REPORT is named here, never read
'''

# The same file, its scenario an outline whose own Examples rows its first comment lines carry, as an outline's rows
# are written there (card 992358649ed4).
_SHARED_OUTLINE = _SHARED.replace(
    "def _(s):\n    @s.given",
    'def _(s):\n'
    '    # examples: this checkout, another project\n'
    '    # outline-examples: {"this checkout": {"example": "this checkout", "project": "the CDD checkout"}, "another project": {"example": "another project", "project": "design-review"}}\n'
    '    @s.given',
)

_MAP = """\
# Story Map

(E) Move Work Forward
    (E) Maintain Tickets
        (S) Person --> Edit Ticket Text
"""


_SHARED_FILE = "story_tests/move-work-forward/maintain-tickets/edit-ticket-text.story.shared.py"


def _project() -> tempfile.TemporaryDirectory:
    """A folder holding the shared story file, in the folder of its sub-epic under story_tests, which joins its story to
    the map's by path, its examples module, and its story map."""
    folder = SPEC_FOLDERS.temporary()
    root = Path(folder.name)
    (root / "shop").mkdir()
    (root / "shop" / "shop_examples.py").write_text(_EXAMPLES, encoding="utf-8")
    (root / _SHARED_FILE).parent.mkdir(parents=True)
    (root / _SHARED_FILE).write_text(_SHARED, encoding="utf-8")
    (root / "story-map.md").write_text(_MAP, encoding="utf-8")
    return folder


with description("a Python shared story file"):
    with before.each:
        self.folder = _project()
        self.root = Path(self.folder.name)
        story = PythonStoryMap().story_file("edit-ticket-text.story.shared.py", _SHARED, self.root).stories[0]
        self.scenario = story.scenarios[0]

    with after.each:
        self.folder.cleanup()

    with description("read as the code of its scenarios"):
        with it("should hold each step in its words, by the kind its function is"):
            expect([(step.keyword, step.text) for step in self.scenario.steps]).to(equal([
                ("Given", "the ticket checkout-flow holds Pay for the basket."),
                ("When", "the Person opens the board"),
                ("Then", "checkout-flow's card shows Pay for the basket."),
            ]))

        # A step is placed on its own decorator through the last line of its function, as its scenario is, never on
        # the first line that holds its words: a scenario named "a ticket on the board is deleted" holds the words of
        # its Given "a ticket on the board", which then opened the whole scenario in place of the Given's function.
        with it("should place each step on its decorator through the last line of its function"):
            steps = [*self.scenario.steps, *self.scenario.steps[2].ands]
            expect([(step.source.start_line, step.source.end_line) for step in steps]).to(equal([(14, 16), (18, 20), (22, 24), (26, 28)]))

        with it("should continue the step before an And"):
            expect([step.text for step in self.scenario.steps[2].ands]).to(equal(["its card is open"]))

        with it("should give a step the code of the helpers it calls"):
            expect(self.scenario.steps[1].body_text).to(contain("world.Board.load().show()"))

        with it("should take each fixture the scenario names as an example with its fields"):
            expect(self.scenario.examples["CHECKOUT_FLOW"].cells()).to(equal({"group": "SessionSeed", "name": "checkout-flow", "title": "Checkout flow"}))

        with it("should take only the fixtures its code reads, not one a comment names"):
            expect(list(self.scenario.examples)).to(equal(["CHECKOUT_FLOW", "CHECKOUT_FLOW_TEXT"]))

        with it("should give an example the members read off it"):
            expect(self.scenario.examples["CHECKOUT_FLOW"].fixture_facts["source_reads"]).to(equal(["name"]))

        # Card 03e19af94b06: a fixture is shared from the examples module, so a scenario made an outline later gets a
        # table of its own rather than a fixture's fields for its columns.
        with it("should mark each fixture the scenario takes as a fixture, no row of the scenario's own Examples table"):
            expect([name for name, example in self.scenario.examples.items() if example.is_fixture]).to(equal(["CHECKOUT_FLOW", "CHECKOUT_FLOW_TEXT"]))

    with description("whose scenario is an outline, its rows on its first comment lines"):
        with before.each:
            self.outline = PythonStoryMap().story_file("edit-ticket-text.story.shared.py", _SHARED_OUTLINE, self.root).stories[0].scenarios[0]

        with it("should read the scenario as an outline"):
            expect(self.outline.is_outline).to(equal(True))

        with it("should take each row the comment lines carry as an example with its cells, after the fixtures it takes"):
            expect([(name, example.cells()) for name, example in self.outline.examples.items() if not example.is_fixture]).to(equal([
                ("this checkout", {"example": "this checkout", "project": "the CDD checkout"}),
                ("another project", {"example": "another project", "project": "design-review"}),
            ]))

        with it("should still hold each step in its words"):
            expect([step.text for step in self.outline.steps][:1]).to(equal(["the ticket checkout-flow holds Pay for the basket."]))

    with description("rendered to markdown"):
        # Rendered once; the examples only read the markdown.
        with before.all:
            folder = _project()
            root = Path(folder.name)
            # A render draws the story map the knowledge graph of the session its practice works in holds.
            practice = PRACTICE_CATALOGUE.create("stories", fidelity="scenarios")
            practice.work_in(Sessions(root).named("main").practices["stories"])
            paths = [str(root / _SHARED_FILE), str(root / "story-map.md")]
            # The render answers a scenarios file for each story; the examples read them one after another.
            self.markdown = "\n".join(practice.fidelities.current.render_files("markdown", paths, "python").content.values())
            folder.cleanup()

        with it("should write the scenario's steps"):
            expect(self.markdown).to(contain("*When* the Person opens the board"))

        with it("should write the examples its fixtures give under the kind of fixture they are"):
            expect(self.markdown).to(contain("#### SessionSeed\n\n| example | name | title |\n| --- | --- | --- |\n| CHECKOUT_FLOW | checkout-flow | Checkout flow |"))
