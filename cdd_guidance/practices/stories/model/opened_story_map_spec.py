"""A story map opened in a session, a story's rename, description and actor, and a step's words, saved by rendering the
one node through the markdown adapter on its own lines, in the story map and at the heading its scenarios file names
it under, every other line left as it was; an actor change no story map's own lines can take is refused, every file
left as it was."""

import json
import shutil

from expects import contain, equal, expect, raise_error
from mamba import after, before, context, description, it

from harness.agent_tools.tool_call import ToolCall
from harness.graph.change_log import NodeChange
from harness.graph.persistent_node import OwnLinesNotWritten
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from cdd_guidance.practices.stories.model.opened_story_map import StoryMapEditRefused
from cdd_guidance.practices.stories.model.story_map import HEADED_IN_FACT, Epic, Story, StoryMap
from space.session.spec_support.throwaway_project import ThrowawayProject

_MAP_FILE = ".context/story-map.md"
_STORY_MAP = (
    "# (E) Sell Books\n"
    "\n"
    "## (E) Take Orders\n"
    "\n"
    "### (S) Customer --> Gift Order\n"
    "\n"
    "A gift is wrapped.\n"
    "\n"
    "### (S) Customer --> Pay Order\n"
)
# The scenarios file of the Take Orders sub-epic, which an edit of a story's heading on the map links it to.
_SCENARIOS_FILE = "story_tests/sell-books/take-orders/take_orders_story.test.md"
_SCENARIOS = (
    "# Sub-epic: Take Orders\n"
    "\n"
    "## Story: Gift Order\n"
    "\n"
    "#### Scenario: Gift an order\n"
    "\n"
    "*Given* a Customer with an open order\n"
    "*When* the Customer marks the order as a gift\n"
    "*Then* the order is wrapped\n"
)
# Gift Order's scenarios file with a second scenario, before which a scenario is added at a place.
_TWO_SCENARIOS = _SCENARIOS + (
    "\n"
    "#### Scenario: Pay an order\n"
    "\n"
    "*Given* a Customer with an open order\n"
    "*When* the Customer pays\n"
    "*Then* the order is paid\n"
)
# A story map that holds only its title, as a new project's does before its first epic.
_TITLE_ONLY = "# Story Map — Pattern Overlays\n"
_UNMAPPED_FILE ="story_tests/sell-books/ship-orders/ship_orders_story.test.md"
_UNMAPPED = (
    "# Sub-epic: Ship Orders\n"
    "\n"
    "## Story: Ship Order\n"
    "\n"
    "#### Scenario: Ship an order\n"
    "\n"
    "*Given* a paid order\n"
    "*When* the order ships\n"
    "*Then* the Customer is told\n"
)


_STORY_TEST_FILE = "story_tests/sell-books/take-orders/gift-order/gift_order_story.test.py"
_STORY_TEST = (
    "from story_test import given, scenario, story, then, when\n"
    "\n"
    "# Story: Gift Order\n"
    'with story("Gift Order"):\n'
    '    with scenario("Gift an order"):\n'
    '        with given("a Customer with an open order"):\n'
    "            pass\n"
    '        with when("the Customer marks the order as a gift"):\n'
    "            pass\n"
    '        with then("the order is wrapped"):\n'
    "            pass\n"
)


class _Project:
    """A throwaway project whose open session holds the story map, its scenarios file, and a scenarios file of a story
    no story map lists, its knowledge graph read by the first load."""

    def __init__(self) -> None:
        self.root = ThrowawayProject().root
        (self.root / ".git").mkdir()
        session = self.root / ".sessions" / "orders"
        session.mkdir(parents=True)
        (session / "session.json").write_text(json.dumps({"name": "orders"}), encoding="utf-8")
        for file, text in ((_MAP_FILE, _STORY_MAP), (_SCENARIOS_FILE, _SCENARIOS), (_UNMAPPED_FILE, _UNMAPPED)):
            (self.root / file).parent.mkdir(parents=True, exist_ok=True)
            (self.root / file).write_text(text, encoding="utf-8")
        self.call = ToolCall({}, self.root)

    def story(self, file: str, name: str):
        """The story called name, on the map the session's graph holds of file, loaded as a tool loads it, so a graph
        opened by names has read the files behind it, its scenarios file and story tests (``StoryNode.load``)."""
        story_map = StoryMap.load(file, call=self.call)
        found = next(story for story in story_map.descendants.stories() if story.name == name)
        return Story.load(file, found.read_path, call=self.call)

    def write(self, file: str, text: str) -> None:
        """file written with text before the graph is first read."""
        (self.root / file).parent.mkdir(parents=True, exist_ok=True)
        (self.root / file).write_text(text, encoding="utf-8")

    def text(self, file: str) -> str:
        return (self.root / file).read_text(encoding="utf-8")

    def map_held(self) -> StoryMap:
        """The map of the story map's file, made from what the session's graph holds now."""
        opened = StoryMap.load(_MAP_FILE, call=self.call).opened
        return opened._made_from_graph()

    def removed(self) -> None:
        shutil.rmtree(self.root, ignore_errors=True)


def _said(story_map: StoryMap) -> list[tuple]:
    """What each part of story_map says and where the graph holds it: its kind, name, description, node id, path, number
    and links."""
    return [(part.semantic_type(), part.name, part.description_text, part.node_id, part.read_path, part.sequential_order, part.node_links) for part in story_map.written_parts]


def _headed(story_map: StoryMap) -> list[tuple]:
    """What the heading of each epic and story of story_map says, in map order."""
    parts = [part for part in story_map.written_parts if isinstance(part, (Epic, Story))]
    return [(part.name, part.read_path, getattr(part, "actors", None), getattr(part, "kind", None)) for part in parts]


def _held_at_no_line_of(part, file: str) -> None:
    """Have the graph hold part at no line of file, as a saved graph keeps a node at line 0 when its read placed it at
    none: each node at its path read from file at line 0, every other one written there no longer, and one of them
    headed there at line 0."""
    in_graph = part.persisted_on.practices.named("stories").reading.in_graph
    held = in_graph.nodes_at_path(part.read_path)
    for node in held:
        if node.source is not None and node.source.file == file:
            node.source.start_line, node.source.end_line = 0, 0
        else:
            node.not_written_in(file)
    held[0].set_fact(HEADED_IN_FACT, [(file, 0)])


def _refusal(edit) -> OwnLinesNotWritten | None:
    """What edit, a call, was refused with for a node at no line of its file; none when it was not refused."""
    try:
        edit()
    except OwnLinesNotWritten as refused:
        return refused
    return None


def _scenarios_of(project: _Project) -> list[tuple]:
    """The name and path of each scenario of Gift Order, in the order the session's graph holds them."""
    return [(scenario.name, scenario.read_path) for scenario in project.story(_SCENARIOS_FILE, "Gift Order").scenarios]


def _scenarios_read_again(project: _Project) -> list[tuple]:
    """The scenarios of Gift Order a fresh read of the project's scenarios file gives, in a session that has read
    nothing yet."""
    other = _Project()
    try:
        other.write(_SCENARIOS_FILE, project.text(_SCENARIOS_FILE))
        return _scenarios_of(other)
    finally:
        other.removed()


def _map_read_again(project: _Project) -> StoryMap:
    """The map a fresh read of the project's story map gives, in a session that has read nothing yet."""
    other = _Project()
    try:
        other.write(_MAP_FILE, project.text(_MAP_FILE))
        return other.map_held()
    finally:
        other.removed()


with description("a story map opened in a session, an edit of one of its nodes saved on the node's own lines"):
    with context("of a story, a sub-epic and an epic renamed in turn, the map then shown"):
        with before.all:
            self.project = _Project()
            edited = StoryMap.load(_MAP_FILE, call=self.project.call)
            self.same_map, self.said, self.held = [], [], []
            for find, named in (
                (lambda story_map: story_map.epics[0].epics[0].stories[0], "Wrap Order"),
                (lambda story_map: story_map.epics[0].epics[0], "Sell Orders"),
                (lambda story_map: story_map.epics[0], "Sell Novels"),
            ):
                saved = find(edited).rename(named)
                self.same_map.append(saved is edited)
                self.said.append(_said(saved))
                self.held.append(_said(self.project.map_held()))
                edited = StoryMap.load(_MAP_FILE, call=self.project.call)

        with after.all:
            self.project.removed()

        with it("should be the map each was made on, made again only where the rename moved a folder of story files"):
            expect(self.same_map).to(equal([True, False, False]))

        with it("should say each part, its path and its links as the graph holds them"):
            expect(self.said).to(equal(self.held))

    with context("of a story and a sub-epic added, moved among those beside them and removed, and a story given another actor and kind, each edit after the last"):
        with before.all:
            self.project = _Project()
            edits = (
                lambda story_map: story_map.epics[0].epics[0].new_story("Ship Order", actor="Clerk", kind="system"),
                lambda story_map: story_map.epics[0].new_epic("Return Orders"),
                lambda story_map: story_map.epics[0].epics[0].stories[0].change_actor("Friend"),
                lambda story_map: story_map.epics[0].epics[0].stories[0].change_kind("technical"),
                lambda story_map: story_map.epics[0].epics[0].stories[-1].move_before(story_map.epics[0].epics[0].stories[0]),
                lambda story_map: story_map.epics[0].epics[1].move_before(story_map.epics[0].epics[0]),
                lambda story_map: story_map.epics[0].epics[1].stories[0].remove(),
                lambda story_map: story_map.epics[0].epics[0].remove(),
            )
            self.same_map, self.said, self.held = [], [], []
            for edit in edits:
                edited = StoryMap.load(_MAP_FILE, call=self.project.call)
                saved = edit(edited)
                self.same_map.append(saved is edited)
                self.said.append(_said(saved))
                self.held.append(_said(self.project.map_held()))
            self.headed, self.read_again = _headed(saved), _headed(_map_read_again(self.project))

        with after.all:
            self.project.removed()

        with it("should be the map each was made on, not one made again"):
            expect(self.same_map).to(equal([True] * 8))

        with it("should say each part, its path, its number and its links as the graph holds them"):
            expect(self.said).to(equal(self.held))

        with it("should hold the parts a read of the story map gives"):
            expect(self.headed).to(equal(self.read_again))

    with context("of a story moved after the story beside it, and of a sub-epic moved after the last sub-epic of its epic (move_after, one edit where a page sent two)"):
        with before.all:
            self.project = _Project()
            self.project.write(_MAP_FILE, _STORY_MAP + "\n### (S) Customer --> Ship Order\n\n## (E) Return Orders\n")
            story_map = StoryMap.load(_MAP_FILE, call=self.project.call)
            stories = story_map.epics[0].epics[0].stories
            stories[0].move_after(stories[1])
            self.stories_moved = _headed(StoryMap.load(_MAP_FILE, call=self.project.call))
            story_map = StoryMap.load(_MAP_FILE, call=self.project.call)
            sub_epics = story_map.epics[0].epics
            self.answered = sub_epics[0].move_after(sub_epics[1])
            self.headed, self.read_again = _headed(self.answered), _headed(_map_read_again(self.project))

        with after.all:
            self.project.removed()

        with it("should put the story just after the one it was moved after, before the story that followed that one"):
            expect([name for name, *_ in self.stories_moved]).to(equal(["Sell Books", "Take Orders", "Pay Order", "Gift Order", "Ship Order", "Return Orders"]))

        with it("should put the sub-epic last among its epic's sub-epics, with every story under it"):
            expect([name for name, *_ in self.headed]).to(equal(["Sell Books", "Return Orders", "Take Orders", "Pay Order", "Gift Order", "Ship Order"]))

        with it("should hold the parts a read of the story map gives"):
            expect(self.headed).to(equal(self.read_again))

    # B7 of card 5257b958bc64: a page added a node last and then moved it to its place, two edits and two writes.
    with context("of a story added before the story beside it, and of a sub-epic added before the first sub-epic of its epic (before, one edit where a page sent two)"):
        with before.all:
            self.project = _Project()
            self.project.write(_MAP_FILE, _STORY_MAP + "\n## (E) Return Orders\n")
            story_map = StoryMap.load(_MAP_FILE, call=self.project.call)
            changes = story_map.persisted_on.changes
            logged = changes.last_position
            take_orders = story_map.epics[0].epics[0]
            take_orders.new_story("Ship Order", actor="Clerk", before=take_orders.stories[1].read_path)
            self.stories_added = _headed(StoryMap.load(_MAP_FILE, call=self.project.call))
            story_map = StoryMap.load(_MAP_FILE, call=self.project.call)
            sell_books = story_map.epics[0]
            self.answered = sell_books.new_epic("Ship Orders", before=sell_books.epics[0].read_path)
            self.logged = changes.last_position - logged
            self.headed, self.read_again = _headed(self.answered), _headed(_map_read_again(self.project))
            self.said, self.held = _said(self.answered), _said(self.project.map_held())

        with after.all:
            self.project.removed()

        with it("should put the story just before the one named, after the story that came before that one"):
            expect([name for name, *_ in self.stories_added]).to(equal(["Sell Books", "Take Orders", "Gift Order", "Ship Order", "Pay Order", "Return Orders"]))

        with it("should put the sub-epic first among its epic's sub-epics, before every story of the sub-epic it was added before"):
            expect([name for name, *_ in self.headed]).to(equal(["Sell Books", "Ship Orders", "Take Orders", "Gift Order", "Ship Order", "Pay Order", "Return Orders"]))

        with it("should keep each add as one edit in the change log"):
            expect(self.logged).to(equal(2))

        with it("should say each part, its path, its number and its links as the graph holds them"):
            expect(self.said).to(equal(self.held))

        with it("should hold the parts a read of the story map gives"):
            expect(self.headed).to(equal(self.read_again))

    with context("of a story added before a node its epic does not hold"):
        with before.all:
            self.project = _Project()
            story_map = StoryMap.load(_MAP_FILE, call=self.project.call)
            self.refused = None
            try:
                story_map.epics[0].epics[0].new_story("Ship Order", before="sell-books/ship-orders")
            except ValueError as refused:
                self.refused = refused

        with after.all:
            self.project.removed()

        with it("should be refused, naming the node it does not hold"):
            expect(str(self.refused)).to(contain("sell-books/ship-orders"))

        with it("should leave the story map as it was"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP))

    with context("of a story added by a change log written before an add took a place, its change naming no before"):
        with before.all:
            self.project = _Project()
            story_map = StoryMap.load(_MAP_FILE, call=self.project.call)
            take_orders = story_map.epics[0].epics[0]
            change = NodeChange(f"{Epic.__module__}.{Epic.__qualname__}", take_orders.read_path, _MAP_FILE, "new_story", {"name": "Ship Order", "actor": "Clerk"}, node_name=take_orders.name, practice="stories")
            Epic.replayed_at(change, self.project.call).replay(change)
            self.headed = _headed(StoryMap.load(_MAP_FILE, call=self.project.call))

        with after.all:
            self.project.removed()

        with it("should add the story last, as it was added when the change was made"):
            expect([name for name, *_ in self.headed]).to(equal(["Sell Books", "Take Orders", "Gift Order", "Pay Order", "Ship Order"]))

    # B7 of card 5257b958bc64, for scenarios: a page added a scenario last and then moved it to its place.
    with context("of a scenario added before the scenario beside it (before, one edit where a page sent two)"):
        with before.all:
            self.project = _Project()
            self.project.write(_SCENARIOS_FILE, _TWO_SCENARIOS)
            story = self.project.story(_SCENARIOS_FILE, "Gift Order")
            changes = story.persisted_on.changes
            logged = changes.last_position
            story.new_scenario("Wrap an order", before=story.scenarios[1].read_path)
            self.logged = changes.last_position - logged
            self.held = _scenarios_of(self.project)
            self.read_again = _scenarios_read_again(self.project)

        with after.all:
            self.project.removed()

        with it("should write the scenario's heading just before the one named"):
            expect(self.project.text(_SCENARIOS_FILE)).to(equal(_TWO_SCENARIOS.replace("#### Scenario: Pay an order", "#### Scenario: Wrap an order\n\n#### Scenario: Pay an order")))

        with it("should hold the scenario in the graph between the two it was added between"):
            expect([name for name, _ in self.held]).to(equal(["Gift an order", "Wrap an order", "Pay an order"]))

        with it("should keep the add as one edit in the change log"):
            expect(self.logged).to(equal(1))

        with it("should hold the scenarios a read of the file gives"):
            expect(self.held).to(equal(self.read_again))

    with context("of a scenario added before a scenario its story does not hold"):
        with before.all:
            self.project = _Project()
            story = self.project.story(_SCENARIOS_FILE, "Gift Order")
            self.refused = None
            try:
                story.new_scenario("Wrap an order", before=f"{story.read_path}/pay-an-order")
            except ValueError as refused:
                self.refused = refused

        with after.all:
            self.project.removed()

        with it("should be refused, naming the scenario it does not hold"):
            expect(str(self.refused)).to(contain("pay-an-order"))

        with it("should leave the scenarios file as it was"):
            expect(self.project.text(_SCENARIOS_FILE)).to(equal(_SCENARIOS))

    with context("of a scenario added by a change log written before an add took a place, its change naming no before"):
        with before.all:
            self.project = _Project()
            self.project.write(_SCENARIOS_FILE, _TWO_SCENARIOS)
            story = self.project.story(_SCENARIOS_FILE, "Gift Order")
            change = NodeChange(f"{Story.__module__}.{Story.__qualname__}", story.read_path, _SCENARIOS_FILE, "new_scenario", {"name": "Wrap an order"}, node_name=story.name, practice="stories")
            Story.replayed_at(change, self.project.call).replay(change)
            self.held = _scenarios_of(self.project)

        with after.all:
            self.project.removed()

        with it("should add the scenario last, as it was added when the change was made"):
            expect([name for name, _ in self.held]).to(equal(["Gift an order", "Pay an order", "Wrap an order"]))

    # Fault 8 of the second judge of card 5257b958bc64: the refused move_after was proven only on a made-up class.
    with context("of a story moved after a sub-epic, a node of another kind, which the story's move before refuses (move_after)"):
        with before.all:
            self.project = _Project()
            self.project.write(_MAP_FILE, _STORY_MAP)
            story_map = StoryMap.load(_MAP_FILE, call=self.project.call)
            sub_epic = story_map.epics[0].epics[0]
            story = sub_epic.stories[0]
            self.refused = None
            try:
                story.move_after(sub_epic)
            except StoryMapEditRefused as refused:
                self.refused = refused

        with after.all:
            self.project.removed()

        with it("should be refused as its move before is"):
            expect(str(self.refused)).to(contain("move_before"))

        with it("should leave the story map as it was"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP))

    with context("of a story renamed to the name of a sub-epic on its map"):
        with before.all:
            self.project = _Project()
            self.project.write(_MAP_FILE, _STORY_MAP + "\n## (E) Ship Orders\n\n### (S) Customer --> Track Order\n")
            self.said = _said(self.project.story(_MAP_FILE, "Gift Order").rename("Ship Orders"))
            self.held = _said(self.project.map_held())

        with after.all:
            self.project.removed()

        with it("should say the links to both headings by the anchors the file gives them now"):
            expect(self.said).to(equal(self.held))

    with context("of a story renamed"):
        with before.all:
            self.project = _Project()
            self.project.story(_MAP_FILE, "Gift Order").rename("Wrap Order")

        with after.all:
            self.project.removed()

        with it("should write only the story's heading on the story map"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP.replace("(S) Customer --> Gift Order", f"(S) Customer --> [Wrap Order](../{_SCENARIOS_FILE})")))

        with it("should write only the heading its scenarios file names it under"):
            expect(self.project.text(_SCENARIOS_FILE)).to(equal(_SCENARIOS.replace("## Story: Gift Order", "## Story: Wrap Order")))

    with context("of a story described anew"):
        with before.all:
            self.project = _Project()
            self.project.story(_MAP_FILE, "Gift Order").edit_description("A gift is wrapped in paper.")

        with after.all:
            self.project.removed()

        with it("should write only the description under its heading on the story map"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP.replace("A gift is wrapped.", "A gift is wrapped in paper.")))

    with context("of a story given another actor"):
        with before.all:
            self.project = _Project()
            self.project.story(_MAP_FILE, "Gift Order").change_actor("Friend")

        with after.all:
            self.project.removed()

        with it("should write only the story's heading, pointing from the new actor"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP.replace("(S) Customer --> Gift Order", f"(S) Friend --> [Gift Order](../{_SCENARIOS_FILE})")))

    with context("of a story made a system story"):
        with before.all:
            self.project = _Project()
            self.project.story(_MAP_FILE, "Gift Order").change_kind("system")

        with after.all:
            self.project.removed()

        with it("should write only the story's heading, marked with its kind"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP.replace("(S) Customer --> Gift Order", f"(S:system) Customer --> [Gift Order](../{_SCENARIOS_FILE})")))

        with it("should keep the kind on the story the graph then holds"):
            expect(self.project.story(_MAP_FILE, "Gift Order").kind).to(equal("system"))

    with context("of a system story made a user story again"):
        with before.all:
            self.project = _Project()
            self.project.story(_MAP_FILE, "Gift Order").change_kind("technical")
            self.project.story(_MAP_FILE, "Gift Order").change_kind("user")

        with after.all:
            self.project.removed()

        with it("should write its heading with the plain story mark, as a user story is written"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP.replace("--> Gift Order", f"--> [Gift Order](../{_SCENARIOS_FILE})")))

    with context("of a story given a kind no story has"):
        with before.all:
            self.project = _Project()
            self.story = self.project.story(_MAP_FILE, "Gift Order")

        with after.all:
            self.project.removed()

        with it("should be refused, naming the kinds a story has"):
            expect(lambda: self.story.change_kind("epic")).to(raise_error(StoryMapEditRefused, contain("user, system, technical")))

        with it("should leave the story map as it was"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP))

    with context("of a story added with a kind"):
        with before.all:
            self.project = _Project()
            self.project.story(_MAP_FILE, "Gift Order").parent.new_story("Total Order", actor="Cart", kind="technical")

        with after.all:
            self.project.removed()

        with it("should write the new story's heading marked with its kind"):
            expect(self.project.text(_MAP_FILE).splitlines()).to(contain("### (S:technical) Cart --> Total Order"))

    with context("of a sub-epic added under an epic that holds a sub-epic of that name (card 87fa1ecc2ab3)"):
        with before.all:
            self.project = _Project()
            self.epic = self.project.story(_MAP_FILE, "Gift Order").parent.parent

        with after.all:
            self.project.removed()

        with it("should be refused, saying the sub-epic is already there"):
            expect(lambda: self.epic.new_epic("Take Orders")).to(raise_error(StoryMapEditRefused, contain("Sell Books already holds a sub-epic called Take Orders")))

        with it("should be refused for a name written otherwise that names the same path"):
            expect(lambda: self.epic.new_epic("take orders")).to(raise_error(StoryMapEditRefused, contain("already holds a sub-epic called Take Orders")))

        with it("should keep only the sub-epic already there"):
            expect([sub_epic.name for sub_epic in self.epic.epics]).to(equal(["Take Orders"]))

        with it("should leave the story map as it was"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP))

    with context("of an epic added to a story map that holds an epic of that name"):
        with before.all:
            self.project = _Project()
            self.story_map = self.project.story(_MAP_FILE, "Gift Order").story_map

        with after.all:
            self.project.removed()

        with it("should be refused, saying the epic is already there"):
            expect(lambda: self.story_map.new_epic("Sell Books")).to(raise_error(StoryMapEditRefused, contain("already holds an epic called Sell Books")))

        with it("should leave the story map as it was"):
            expect(self.project.text(_MAP_FILE)).to(equal(_STORY_MAP))

    with context("of the first epic added to a story map that holds only its title"):
        with before.all:
            self.project = _Project()
            self.project.write(_MAP_FILE, _TITLE_ONLY)
            self.answered = StoryMap.load(_MAP_FILE, call=self.project.call).new_epic("Lay Patterns Over Practices")

        with after.all:
            self.project.removed()

        with it("should write the epic's heading on the map's own lines, after its title"):
            expect(self.project.text(_MAP_FILE)).to(equal(_TITLE_ONLY + "\n# (E) Lay Patterns Over Practices\n"))

        with it("should hold the epic in the graph at its path"):
            expect([(epic.name, epic.read_path) for epic in self.project.map_held().epics]).to(equal([("Lay Patterns Over Practices", "lay-patterns-over-practices")]))

        with it("should hold the parts a read of the story map gives"):
            expect(_headed(self.project.map_held())).to(equal(_headed(_map_read_again(self.project))))

    with context("of a step whose words are changed"):
        with before.all:
            self.project = _Project()
            self.project.story(_SCENARIOS_FILE, "Gift Order").scenarios[0].steps[1].rename("the Customer marks the order as a present")

        with after.all:
            self.project.removed()

        with it("should write only the step's line, its keyword kept"):
            expect(self.project.text(_SCENARIOS_FILE)).to(equal(_SCENARIOS.replace("*When* the Customer marks the order as a gift", "*When* the Customer marks the order as a present")))

    with context("of a step whose words are changed, written in the story test that writes it in Python"):
        with before.all:
            self.project = _Project()
            self.project.write(_STORY_TEST_FILE, _STORY_TEST)
            step = self.project.story(_SCENARIOS_FILE, "Gift Order").scenarios[0].steps[1]
            step.text = "the Customer marks the order as a present"
            self.project.wrote = step.code_edit_written("python", NodeChange(type(step).__name__, step.read_path, _SCENARIOS_FILE, "rename", {"name": step.text}))

        with after.all:
            self.project.removed()

        with it("should write only the step's opening line"):
            expect(self.project.text(_STORY_TEST_FILE)).to(equal(_STORY_TEST.replace('when("the Customer marks the order as a gift")', 'when("the Customer marks the order as a present")')))

    with context("of a story no story map lists, given an actor through its scenarios file"):
        with before.all:
            self.project = _Project()
            self.story = self.project.story(_UNMAPPED_FILE, "Ship Order")

        with after.all:
            self.project.removed()

        with it("should be refused"):
            expect(lambda: self.story.change_actor("Courier")).to(raise_error(StoryMapEditRefused))

        with it("should leave its scenarios file as it was"):
            expect(self.project.text(_UNMAPPED_FILE)).to(equal(_UNMAPPED))

    # A read of a node at no line reads nothing; only an edit of it is refused.
    with context("of a scenario the graph holds at no line of the story test that writes it in Python, its steps read there"):
        with before.all:
            self.project = _Project()
            self.project.write(_STORY_TEST_FILE, _STORY_TEST)
            self.scenario = self.project.story(_SCENARIOS_FILE, "Gift Order").scenarios[0]
            _held_at_no_line_of(self.scenario, _STORY_TEST_FILE)

        with after.all:
            self.project.removed()

        with it("should read no step there, refusing nothing"):
            expect(self.scenario.step_chains_written_in_code("python", _STORY_TEST_FILE)).to(equal([]))

        with it("should take no part of its block there out, refusing nothing"):
            expect(self.scenario.parts_taken_out_in_code("python", _STORY_TEST_FILE, (8, 9))).to(equal(False))

        with it("should move no part of its block there, refusing nothing"):
            expect(self.scenario.parts_moved_in_code("python", _STORY_TEST_FILE, (8, 9), 6)).to(equal(False))

    with context("of a story test in Python whose every story the graph holds at no line of it, asked for the first line a story's block starts at"):
        with before.all:
            self.project = _Project()
            self.project.write(_STORY_TEST_FILE, _STORY_TEST)
            story = self.project.story(_SCENARIOS_FILE, "Gift Order")
            _held_at_no_line_of(story, _STORY_TEST_FILE)
            self.opened = story.story_map.opened

        with after.all:
            self.project.removed()

        with it("should answer that no story is held at a line of the file, not fail on an empty list"):
            expect(lambda: self.opened._first_block_line(_STORY_TEST_FILE, "python")).to(raise_error(StoryMapEditRefused, contain("holds no story at a line")))

    with context("of a story whose block in a shared story test the format has no span for, moved out of it"):
        with before.all:
            self.project = _Project()
            self.project.write(_STORY_TEST_FILE, _STORY_TEST)
            story = self.project.story(_SCENARIOS_FILE, "Gift Order")
            self.opened = story.story_map.opened
            self.node, self.place = self.opened.code_places_of(story.read_path, "python")[0]
            self.story_node = story.persisted_on.practices.named("stories").reading.in_graph.nodes_at_path(story.read_path)[0]
            self.opened._block_written = lambda *held: type("NoSpan", (), {"span_lines_edited": lambda self, *args: None})()

        with after.all:
            self.project.removed()

        with it("should be refused, naming the story, not fail on a block that is not there"):
            expect(lambda: self.opened._story_block_moved(self.story_node, self.node, self.place, ("a", "b"))).to(raise_error(StoryMapEditRefused, contain("Gift Order")))

    # A step move or removal built the step's lines by hand, so a step held at no line was edited at the file's first
    # or last line.
    with context("of a step the graph holds at no line of its scenarios file, moved before the step above it"):
        with before.all:
            self.project = _Project()
            steps = self.project.story(_SCENARIOS_FILE, "Gift Order").scenarios[0].steps
            _held_at_no_line_of(steps[1], _SCENARIOS_FILE)
            self.refused = _refusal(lambda: steps[1].move_before(steps[0]))

        with after.all:
            self.project.removed()

        with it("should refuse the move, naming the line it is held at, no line"):
            expect(self.refused.line).to(equal(0))

        with it("should refuse it by the name of the step's own edit, move_before"):
            expect(str(self.refused)).to(contain("cannot write the move_before of"))

        with it("should leave its scenarios file as it was"):
            expect(self.project.text(_SCENARIOS_FILE)).to(equal(_SCENARIOS))

    with context("of a step moved before a step the graph holds at no line of its scenarios file"):
        with before.all:
            self.project = _Project()
            steps = self.project.story(_SCENARIOS_FILE, "Gift Order").scenarios[0].steps
            _held_at_no_line_of(steps[0], _SCENARIOS_FILE)
            self.refused = _refusal(lambda: steps[2].move_before(steps[0]))

        with after.all:
            self.project.removed()

        with it("should refuse the move, naming the line the step it goes before is held at, no line"):
            expect(self.refused.line).to(equal(0))

        with it("should leave its scenarios file as it was"):
            expect(self.project.text(_SCENARIOS_FILE)).to(equal(_SCENARIOS))

    with context("of a step the graph holds at no line of its scenarios file, removed"):
        with before.all:
            self.project = _Project()
            steps = self.project.story(_SCENARIOS_FILE, "Gift Order").scenarios[0].steps
            _held_at_no_line_of(steps[1], _SCENARIOS_FILE)
            self.refused = _refusal(lambda: steps[1].remove())

        with after.all:
            self.project.removed()

        with it("should refuse the removal, naming the line it is held at, no line"):
            expect(self.refused.line).to(equal(0))

        with it("should leave its scenarios file as it was"):
            expect(self.project.text(_SCENARIOS_FILE)).to(equal(_SCENARIOS))

    with context("of a story moved to another sub-epic, the scenarios file it shares heading it at no line"):
        with before.all:
            self.project = _Project()
            self.map_text = _STORY_MAP + "\n## (E) Ship Orders\n\n### (S) Customer --> Track Order\n"
            self.project.write(_MAP_FILE, self.map_text)
            story = self.project.story(_MAP_FILE, "Gift Order")
            _held_at_no_line_of(story, _SCENARIOS_FILE)
            other = self.project.story(_MAP_FILE, "Track Order")
            self.refused = _refusal(lambda: story.move_before(story.story_map.part_with(other.read_path)))

        with after.all:
            self.project.removed()

        with it("should refuse the move, naming the line its section is headed at, no line"):
            expect(self.refused.line).to(equal(0))

        with it("should leave the story map as it was"):
            expect(self.project.text(_MAP_FILE)).to(equal(self.map_text))

        with it("should leave its scenarios file as it was"):
            expect(self.project.text(_SCENARIOS_FILE)).to(equal(_SCENARIOS))



# Bolt's finding: OpenedStoryMap.shown made the graph current without the tool's call, so a story map's first load after
# a restart read the whole graph in the server's own process, never a worker, and its log line named no chat.
# A story's rename made the story map from the graph on its load and again after its save, and the next rename's load
# made again the map the save before had just made (card 2f5349326f11).
with description("a story map an edit saved, opened by the next call"):
    with context("while the graph has changed in nothing since"):
        with before.all:
            self.project = _Project()
            self.saved = self.project.story(_MAP_FILE, "Gift Order").rename("Wrap Order")
            self.opened = StoryMap.load(_MAP_FILE, call=self.project.call)

        with after.all:
            self.project.removed()

        with it("should be answered the map the edit saved"):
            expect(self.opened is self.saved).to(equal(True))

    with context("then changed by that call without being saved, as an edit refused part way"):
        with before.all:
            self.project = _Project()
            self.project.story(_MAP_FILE, "Gift Order").rename("Wrap Order")
            self.project.story(_MAP_FILE, "Wrap Order").name = "Never Saved"
            self.names = [story.name for epic in StoryMap.load(_MAP_FILE, call=self.project.call).epics for sub_epic in epic.epics for story in sub_epic.stories]

        with after.all:
            self.project.removed()

        with it("should be answered the map the graph holds to the call after it"):
            expect(self.names).to(equal(["Wrap Order", "Pay Order"]))


with description("a story map shown by its file, opened by the next call"):
    with context("while the graph has changed in nothing since"):
        with before.all:
            self.project = _Project()
            self.shown = StoryMap.load(_MAP_FILE, call=self.project.call).show(call=self.project.call)
            self.opened = StoryMap.load(_MAP_FILE, call=ToolCall({}, self.project.root))

        with after.all:
            self.project.removed()

        with it("should be answered the map shown, not one made again"):
            expect(self.opened is self.shown).to(equal(True))

    with context("once an edit changed the graph since"):
        with before.all:
            self.project = _Project()
            StoryMap.load(_MAP_FILE, call=self.project.call).show(call=self.project.call)
            self.project.story(_MAP_FILE, "Gift Order").rename("Wrap Order")
            self.names = [story.name for epic in StoryMap.load(_MAP_FILE, call=ToolCall({}, self.project.root)).show(call=self.project.call).epics for sub_epic in epic.epics for story in sub_epic.stories]

        with after.all:
            self.project.removed()

        with it("should be answered the map holding the edit"):
            expect(self.names).to(equal(["Wrap Order", "Pay Order"]))

    with context("then changed by that call without being saved, as an edit refused part way"):
        with before.all:
            self.project = _Project()
            StoryMap.load(_MAP_FILE, call=self.project.call).show(call=self.project.call)
            self.project.story(_MAP_FILE, "Gift Order").name = "Never Saved"
            self.names = [story.name for epic in StoryMap.load(_MAP_FILE, call=ToolCall({}, self.project.root)).epics for sub_epic in epic.epics for story in sub_epic.stories]

        with after.all:
            self.project.removed()

        with it("should be answered the map the graph holds to the call after it"):
            expect(self.names).to(equal(["Gift Order", "Pay Order"]))


with description("a story map two of whose stories one call names, as a move names the story and the story it goes before"):
    with context("while the call loads them"):
        with before.all:
            self.project = _Project()
            self.project.story(_MAP_FILE, "Gift Order").rename("Wrap Order")
            call = ToolCall({}, self.project.root)
            with call.loading_objects():
                self.moved = Story.load(_MAP_FILE, "sell-books/take-orders/pay-order", call=call)
                self.before = Story.load(_MAP_FILE, "sell-books/take-orders/wrap-order", call=call)

        with after.all:
            self.project.removed()

        with it("should load both from one map, made once"):
            expect(self.moved.story_map is self.before.story_map).to(equal(True))

