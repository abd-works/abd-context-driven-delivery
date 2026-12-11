"""Two node edits that reach one scenarios file at once, through the story map's tools, as an agent and the Story UI
send them (issue #161): each writes its own lines, and neither is lost or moved under "Kept from this file". A story
keeps its description on the story map, and the lines under its heading in its scenarios file are its notes, so a
story's description edited through its scenarios file is written on the story map.

Found live on card da1c3d65a9b5: two step.edit_text calls (the tool is step.rename now) on two Ands of one Then left one step with its old text,
indented, and put its new text under "Kept from this file"; story.edit_description, sent beside a
scenario.edit_description on one of its scenarios, answered without writing the story's description."""

import json
import threading
from pathlib import Path

from expects import contain, equal, expect
from mamba import before, context, description, it

from harness.agent_tools.agent_tools import ToolsetReference
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import ThrowawayProject  # noqa: E402

TOOLSETS = (
    "cdd_guidance.practices.stories.model.story_map:StoryMap",
    "cdd_guidance.practices.stories.model.story_map:Epic",
    "cdd_guidance.practices.stories.model.story_map:Story",
    "cdd_guidance.practices.stories.model.story_map:Scenario",
    "cdd_guidance.practices.stories.model.story_map:Step",
    "space.session.sessions:Sessions",
)
MAP_FILE = ".context/story-map.md"
# Seed: the orders map, whose Take Orders sub-epic keeps its scenarios beside it.
ORDERS_MAP = "# (E) Manage Orders\n## (E) Take Orders\n### (S) Customer --> Submit Order\n"
SCENARIOS_FILE = "story_tests/manage-orders/take-orders/take_orders_story.test.md"
# Seed: Submit Order's scenarios, a Then with two Ands chained onto it, as the Files app's All files scenario has them.
SCENARIOS = (
    "# Sub-epic: Take Orders\n"
    "\n"
    "## Story: Submit Order\n"
    "\n"
    "The customer places what the cart holds.\n"
    "\n"
    "#### Scenario: A customer submits an order\n"
    "\n"
    "Found live on the shop.\n"
    "\n"
    "*Given* a cart with two items\n"
    "*When* the customer submits it\n"
    "*Then* an order is placed\n"
    "*And* the cart is empty\n"
    "*And* the stock goes down\n"
)
STORY = "manage-orders/take-orders/submit-order"
SCENARIO = f"{STORY}/a-customer-submits-an-order"
# The two Ands chained onto the Then, the third step.
FIRST_AND = f"{SCENARIO}/step-3/step-1"
SECOND_AND = f"{SCENARIO}/step-3/step-2"
KEPT = "Kept from this file"


class OrdersProject:
    """A throwaway project holding the orders map and Submit Order's scenarios, whose story map tools run on a
    ProjectToolsets, as the Story UI's server reaches them."""

    def __init__(self, scenarios: str = SCENARIOS) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        self.write(".sessions/orders/session.json", json.dumps({"name": "orders"}))
        self.write(MAP_FILE, ORDERS_MAP)
        self.write(SCENARIOS_FILE, scenarios)
        self.server = ProjectToolsets(project=self.root)
        self.server.start([ToolsetReference.parsed(text) for text in TOOLSETS])
        self.call("sessions.switch", name="orders", create=True)
        self.call("story-map.show", file=SCENARIOS_FILE)

    def write(self, file: str, text: str) -> None:
        target = self.root / file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def text(self, file: str = SCENARIOS_FILE) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def call(self, tool: str, **arguments):
        return json.loads(json.dumps(self.server.invoke(tool, arguments), default=data_of))

    def at_once(self, *calls: tuple[str, dict]) -> list[Exception]:
        """Each of calls sent from a thread of its own, all let go together, as two chats send them; what each raised."""
        start = threading.Barrier(len(calls))
        failures: list[Exception] = []

        def sent(tool: str, arguments: dict) -> None:
            start.wait()
            try:
                self.call(tool, **arguments)
            except Exception as failure:  # noqa: BLE001 - the examples check what was raised
                failures.append(failure)

        threads = [threading.Thread(target=sent, args=call) for call in calls]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()
        return failures


def _ands_shown(shown: dict, step: str) -> list[tuple[str, str]]:
    """The path and words of each And the map shown chains onto the step at path step."""
    pending = [shown]
    while pending:
        part = pending.pop()
        if part.get("read_path") == step:
            return [(each["read_path"], each["text"]) for each in part.get("ands") or []]
        pending.extend(child for key in ("epics", "stories", "scenarios", "steps") for child in part.get(key) or [])
    return []


def _said(read_path: str, text: str) -> tuple[str, dict]:
    return "step.rename", {"file": SCENARIOS_FILE, "read_path": read_path, "name": text}


with description("Two node edits that reach one scenarios file at once") as self:
    with context("with two Ands of one Then given new text"):
        with before.all:
            self.project = OrdersProject()
            self.failures = self.project.at_once(_said(FIRST_AND, "the cart holds nothing"), _said(SECOND_AND, "the stock goes down by two"))
            self.written = self.project.text()

        with it("should save both"):
            expect(self.failures).to(equal([]))

        with it("should write the first And's new text on its own line"):
            expect(self.written.splitlines()).to(contain("*And* the cart holds nothing"))

        with it("should write the second And's new text on its own line"):
            expect(self.written.splitlines()).to(contain("*And* the stock goes down by two"))

        with it("should keep nothing apart from the scenarios"):
            expect(KEPT in self.written).to(equal(False))

    with context("with a story's description and its scenario's description edited"):
        with before.all:
            self.project = OrdersProject()
            self.failures = self.project.at_once(
                ("story.edit_description", {"file": SCENARIOS_FILE, "read_path": STORY, "description": "The customer orders what the cart holds."}),
                ("scenario.edit_description", {"file": SCENARIOS_FILE, "read_path": SCENARIO, "description": "Seen in the shop's own checkout."}),
            )
            self.written = self.project.text()

        with it("should save both"):
            expect(self.failures).to(equal([]))

        with it("should write the story's description under its heading on the story map, which holds it"):
            expect(self.project.text(MAP_FILE).splitlines()).to(contain("The customer orders what the cart holds."))

        with it("should write the scenario's description under its heading"):
            expect(self.written.splitlines()).to(contain("Seen in the shop's own checkout."))

        with it("should keep nothing apart from the scenarios"):
            expect(KEPT in self.written).to(equal(False))

    with context("with a story's description edited alone"):
        with before.all:
            self.project = OrdersProject()
            self.project.call("story.edit_description", file=SCENARIOS_FILE, read_path=STORY, description="The customer orders what the cart holds.")

        with it("should write the story's description under its heading on the story map, which holds it"):
            expect(self.project.text(MAP_FILE)).to(equal(ORDERS_MAP + "\nThe customer orders what the cart holds.\n"))

        with it("should leave the story's notes in its scenarios file as they were"):
            expect(self.project.text()).to(equal(SCENARIOS))

    # Card beefc934b3b4: step.remove of an And chained onto a Then was refused, "cannot write this edit on its own lines
    # yet", so a line a replay wrote twice could not be taken out.
    with context("with an And chained onto a Then removed"):
        with before.all:
            self.project = OrdersProject()
            self.project.call("step.remove", file=SCENARIOS_FILE, read_path=FIRST_AND)
            self.shown = self.project.call("story-map.show", file=SCENARIOS_FILE)

        with it("should take out its line, every other line left as it was"):
            expect(self.project.text()).to(equal(SCENARIOS.replace("*And* the cart is empty\n", "")))

        with it("should keep the And after it as the Then's only And, at the first And's place"):
            expect(_ands_shown(self.shown, f"{SCENARIO}/step-3")).to(equal([(FIRST_AND, "the stock goes down")]))

    with context("with an And a replay wrote twice under a Then, its second copy removed"):
        with before.all:
            self.project = OrdersProject(SCENARIOS.replace("*And* the cart is empty\n", "*And* the cart is empty\n*And* the cart is empty\n"))
            self.project.call("step.remove", file=SCENARIOS_FILE, read_path=SECOND_AND)
            self.shown = self.project.call("story-map.show", file=SCENARIOS_FILE)

        with it("should write the And once"):
            expect(self.project.text()).to(equal(SCENARIOS))

        with it("should keep the Then's two Ands at their places"):
            expect(_ands_shown(self.shown, f"{SCENARIO}/step-3")).to(equal([(FIRST_AND, "the cart is empty"), (SECOND_AND, "the stock goes down")]))

