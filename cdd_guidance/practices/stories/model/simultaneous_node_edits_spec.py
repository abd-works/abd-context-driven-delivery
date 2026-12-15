"""Two node edits that reach one scenarios file at once, through the story map's tools, as an agent and the Story UI
send them (issue #161): each writes its own lines, and neither is lost or moved under "Kept from this file". A story's
description edited through its scenarios file is written in that file, the lines under its heading there (card
49f94b25d9f3: it was written on the story map, which read the Domain terms and Evidence headings it held as nodes of
its own).

Found live on card da1c3d65a9b5: two step.edit_text calls (the tool is step.rename now) on two Ands of one Then left one step with its old text,
indented, and put its new text under "Kept from this file"; story.edit_description, sent beside a
scenario.edit_description on one of its scenarios, answered without writing the story's description."""

import json
import threading
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from harness.agent_tools.agent_tools import ToolsetReference
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall, ToolRequest
from harness.installation.repository_toolsets import RepositoryToolsets

RepositoryToolsets(Path(__file__).resolve().parents[4]).ensure_import_path()

import cdd_guidance.practices  # noqa: E402,F401 - registers the practices with the practice catalogue
from harness.installation.data_class import data_of  # noqa: E402
from harness.mcp.mcp_server import ProjectToolsets  # noqa: E402
from space.session.spec_support.throwaway_project import OPEN_PROJECTS, ThrowawayProject  # noqa: E402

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
SUB_EPIC = "manage-orders/take-orders"
SUB_EPIC_HEADING = "# Sub-epic: Take Orders\n\n"
# A paragraph under a heading of a scenarios file, with the Domain terms the file keeps under it.
TERMS_BELOW = "{paragraph}\n\n### Domain terms\n\n- ++order++ - what the cart holds once placed\n"
SCENARIO = f"{STORY}/a-customer-submits-an-order"
# The two Ands chained onto the Then, the third step.
FIRST_AND = f"{SCENARIO}/step-3/step-1"
SECOND_AND = f"{SCENARIO}/step-3/step-2"
KEPT = "Kept from this file"
# A block of steps under a heading of its own inside the scenario, as a scenario rewritten as scenarios of its own
# had it, and a scenario after it.
_BLOCK = "\n##### Example: another project\n\n*Given* a cart in another project\n*When* the customer submits it\n*Then* an order is placed there\n"
_NEXT_SCENARIO = "\n#### Scenario: A customer submits an empty cart\n\n*Given* an empty cart\n*When* the customer submits it\n*Then* no order is placed\n"
NEXT_SCENARIO = f"{STORY}/a-customer-submits-an-empty-cart"
# The heading of that block once its steps were removed one by one, as step.remove left it before card 797e48560497.
_EMPTIED_BLOCK = "\n##### Example: another project\n\n"
# A story's description as a scenarios file writes it under the story's heading: its Domain terms and its Evidence.
TERMS_FIRST = "### Domain terms\n\n- ++order++ - what the cart holds once placed\n\n### Evidence\n\n| Source | Note |\n|--------|------|\n| `shop.py` | Observed |"
TERMS_AGAIN = "The customer places what the cart holds.\n\n### Domain terms\n\n- ++order++ - what the cart holds once placed\n\n### Evidence\n\n| Source | Note |\n|--------|------|\n| `shop.py` | Observed, the order placed |"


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

    def call_from_chat(self, tool: str, **arguments):
        """tool called as an agent in a chat calls it, as the cdd server answers a chat's call."""
        call = ToolCall(arguments, self.root, ToolRequest(tool=tool, answers_a_chat=True))
        with CALLS_BEING_ANSWERED.answering(call):
            return json.loads(json.dumps(self.server.answer(tool, call), default=data_of))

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


def _failure(call) -> Exception | None:
    """What call raised; none when it raised nothing."""
    try:
        call()
    except Exception as failure:  # noqa: BLE001 - the examples check what was raised
        return failure
    return None


def _notes_held(project: OrdersProject, path: str) -> list[str]:
    """The notes each node the project's knowledge graph holds of the story at path keeps, once the graph has read its
    scenarios file."""
    graph = ToolCall({}, project.root).session.graph
    graph.reads.open_files([project.root / SCENARIOS_FILE])
    stories = graph.practices.named("stories").reading.in_graph
    return [node.facts.get("notes") for node in stories.nodes("Story") if node.path == path]


def _names(shown: dict) -> list[str]:
    """The name of every part the map shown holds, at every depth."""
    found, pending = [], [shown]
    while pending:
        part = pending.pop()
        found.append(part.get("name"))
        pending.extend(child for key in ("epics", "stories", "scenarios", "steps") for child in part.get(key) or [])
    return found


def _said(read_path: str, text: str) -> tuple[str, dict]:
    return "step.rename", {"file": SCENARIOS_FILE, "read_path": read_path, "name": text}


with description("Two node edits that reach one scenarios file at once") as self:
    with before.all:
        self.made_describe = SPEC_FOLDERS.since()

    with context("with two Ands of one Then given new text"):
        with before.all:
            self.made_all = SPEC_FOLDERS.since()
            self.project = OrdersProject()
            self.failures = self.project.at_once(_said(FIRST_AND, "the cart holds nothing"), _said(SECOND_AND, "the stock goes down by two"))
            self.written = self.project.text()

        with after.all:
            made = getattr(self, "made_all", None)
            if made is not None:
                made.remove()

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

        with it("should write the story's description under its heading in the scenarios file it was given"):
            expect(self.written.splitlines()).to(contain("The customer orders what the cart holds."))

        with it("should write the scenario's description under its heading"):
            expect(self.written.splitlines()).to(contain("Seen in the shop's own checkout."))

        with it("should keep nothing apart from the scenarios"):
            expect(KEPT in self.written).to(equal(False))

    with context("with a story's description edited alone"):
        with before.all:
            self.project = OrdersProject()
            self.project.call("story.edit_description", file=SCENARIOS_FILE, read_path=STORY, description="The customer orders what the cart holds.")

        with it("should write the story's description under its heading in the scenarios file it was given"):
            expect(self.project.text()).to(equal(SCENARIOS.replace("The customer places what the cart holds.", "The customer orders what the cart holds.")))

        with it("should leave the story map as it was"):
            expect(self.project.text(MAP_FILE)).to(equal(ORDERS_MAP))

    with context("with a story's description holding its Domain terms and Evidence headings, edited through its scenarios file"):
        with before.all:
            self.project = OrdersProject()
            self.project.call("story.edit_description", file=SCENARIOS_FILE, read_path=STORY, description=TERMS_FIRST)
            self.project.call("story.edit_description", file=SCENARIOS_FILE, read_path=STORY, description=TERMS_AGAIN)
            self.shown = self.project.call("story-map.show", file=SCENARIOS_FILE)

        with it("should write the description with its headings under the story's heading, once"):
            expect(self.project.text()).to(equal(SCENARIOS.replace("The customer places what the cart holds.\n", TERMS_AGAIN + "\n")))

        with it("should still show the story and its scenario"):
            expect(_names(self.shown)).to(contain("Submit Order", "A customer submits an order"))

    with context("with a story's description holding a heading the scenarios file heads its own parts with"):
        with before.all:
            self.project = OrdersProject()
            self.refused = _failure(lambda: self.project.call("story.edit_description", file=SCENARIOS_FILE, read_path=STORY, description="Placed from the cart.\n\n#### Scenario: A customer pays"))

        with it("should refuse the description, naming the heading"):
            expect(str(self.refused)).to(contain("#### Scenario: A customer pays"))

        with it("should leave the scenarios file as it was"):
            expect(self.project.text()).to(equal(SCENARIOS))

    with context("with a story's description holding a heading as high as the story's own"):
        with before.all:
            self.project = OrdersProject()
            self.refused = _failure(lambda: self.project.call("story.edit_description", file=SCENARIOS_FILE, read_path=STORY, description="Placed from the cart.\n\n## Evidence"))

        with it("should refuse the description, naming the heading"):
            expect(str(self.refused)).to(contain("## Evidence"))

    with context("with a story's description holding a heading, edited on the story map"):
        with before.all:
            self.project = OrdersProject()
            self.refused = _failure(lambda: self.project.call("story.edit_description", file=MAP_FILE, read_path=STORY, description=TERMS_FIRST))

        with it("should refuse the description, naming the heading"):
            expect(str(self.refused)).to(contain("### Domain terms"))

        with it("should leave the story map as it was"):
            expect(self.project.text(MAP_FILE)).to(equal(ORDERS_MAP))

    # Card df1025fcc70a: an epic's description edited through a scenarios file wrote every line under its heading, so
    # a description of one paragraph took the Domain terms out with it.
    with context("with a sub-epic's description edited through its scenarios file, its Domain terms below it"):
        with before.all:
            self.project = OrdersProject(SCENARIOS.replace(SUB_EPIC_HEADING, SUB_EPIC_HEADING + TERMS_BELOW.format(paragraph="Orders are taken from the cart.") + "\n"))
            self.project.call("epic.edit_description", file=SCENARIOS_FILE, read_path=SUB_EPIC, description="Orders are taken from the cart by the shop.")

        with it("should write the description in place of the paragraph alone, the Domain terms kept under it"):
            expect(self.project.text()).to(equal(SCENARIOS.replace(SUB_EPIC_HEADING, SUB_EPIC_HEADING + TERMS_BELOW.format(paragraph="Orders are taken from the cart by the shop.") + "\n")))

    with context("with a story's description edited through its scenarios file, its Domain terms below it"):
        with before.all:
            self.project = OrdersProject(SCENARIOS.replace("The customer places what the cart holds.\n", TERMS_BELOW.format(paragraph="The customer places what the cart holds.")))
            self.project.call("story.edit_description", file=SCENARIOS_FILE, read_path=STORY, description="The customer orders what the cart holds.")
            self.read = OrdersProject(self.project.text())

        with it("should write the description in place of the paragraph alone, the Domain terms kept under it"):
            expect(self.project.text()).to(equal(SCENARIOS.replace("The customer places what the cart holds.\n", TERMS_BELOW.format(paragraph="The customer orders what the cart holds."))))

        with it("should keep the story's notes on the knowledge graph as a read of the file keeps them"):
            expect(_notes_held(self.project, STORY)).to(equal(_notes_held(self.read, STORY)))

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


    # Card 797e48560497: a block of steps under a heading of its own inside a scenario, such as "##### Example:", was
    # rewritten as a scenario of its own and its steps removed one by one; the heading stayed, heading nothing, and no
    # node tool could reach it, since the heading is no node. The removal that empties it takes it out.
    with context("with every step of a block under a heading inside a scenario removed, another scenario after it"):
        with before.all:
            self.project = OrdersProject(SCENARIOS + _BLOCK + _NEXT_SCENARIO)
            for step in ("step-6", "step-5", "step-4"):
                self.project.call("step.remove", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/{step}")
            self.project.call("step.rename", file=SCENARIOS_FILE, read_path=f"{NEXT_SCENARIO}/step-1", name="a cart with nothing in it")

        with it("should take out the heading with the block's last step, the next scenario parted from the one above as before"):
            expect(self.project.text()).to(equal(SCENARIOS + _NEXT_SCENARIO.replace("*Given* an empty cart", "*Given* a cart with nothing in it")))

    with context("with every step of a block under a heading at the end of the file removed"):
        with before.all:
            self.project = OrdersProject(SCENARIOS + _BLOCK)
            for step in ("step-6", "step-5", "step-4"):
                self.project.call("step.remove", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/{step}")

        with it("should end the file as it ended before the block"):
            expect(self.project.text()).to(equal(SCENARIOS))

    with context("with one step of a block under a heading removed, others left under it"):
        with before.all:
            self.project = OrdersProject(SCENARIOS + _BLOCK)
            self.project.call("step.remove", file=SCENARIOS_FILE, read_path=f"{SCENARIO}/step-6")

        with it("should keep the heading over the steps left"):
            expect(self.project.text()).to(equal(SCENARIOS + _BLOCK.replace("*Then* an order is placed there\n", "")))

    # Card 797e48560497: a heading a removal left heading nothing before step.remove took it out goes the next time
    # the scenario is written, by any edit, such as its description written again as it was.
    with context("with a heading inside a scenario left heading nothing, the scenario's description written again as it was"):
        with before.all:
            self.project = OrdersProject(SCENARIOS + _EMPTIED_BLOCK + _NEXT_SCENARIO)
            self.project.call("scenario.edit_description", file=SCENARIOS_FILE, read_path=SCENARIO, description="Found live on the shop.")
            self.project.call("step.rename", file=SCENARIOS_FILE, read_path=f"{NEXT_SCENARIO}/step-1", name="a cart with nothing in it")

        with it("should take out the heading, the next scenario parted from the one above as before"):
            expect(self.project.text()).to(equal(SCENARIOS + _NEXT_SCENARIO.replace("*Given* an empty cart", "*Given* a cart with nothing in it")))

    with context("with a heading inside a scenario at the end of the file left heading nothing, the scenario's description written again as it was"):
        with before.all:
            self.project = OrdersProject(SCENARIOS + _EMPTIED_BLOCK)
            self.project.call("scenario.edit_description", file=SCENARIOS_FILE, read_path=SCENARIO, description="Found live on the shop.")

        with it("should end the file as it ended before the block"):
            expect(self.project.text()).to(equal(SCENARIOS))

    with after.all:
        made = getattr(self, "made_describe", None)
        if made is not None:
            made.remove()
        OPEN_PROJECTS.close_all()
