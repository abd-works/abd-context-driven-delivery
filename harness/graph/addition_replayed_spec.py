"""An addition the graph replays from its change log whose node the node's own file already holds: a node at the path the
addition gives it, its name under the node the addition was made on, read from that file, as one written there by hand
while the addition's tool hung. It counts as written in that format, leaving no change waiting, nor telling a failure. A
node of that name under another parent is at another path, so the replay still makes the addition, and the edit's own
refusal of a second node of one name is told (issue #202: markdown could not write change 941, the new story Give Each
Task Its CDD Direction the story map already held under Build Queue In One Call, and every later change waited)."""

from types import SimpleNamespace

from expects import be_empty, equal, expect, have_len
from mamba import before, context, description, it

from harness.agent_tools.tool_call import ToolCall
from harness.graph.change_log import FidelityFormat, NodeChange
from harness.graph.graph import Graph
from harness.graph.persistent_node import PersistentNode
from harness.graph.write_failures import FailedWrite, HandEdit, WriteFailuresTold

_MAP_FILE = ".context/story-map.md"
_EPIC = "queue-prompts-for-later/build-queue-in-one-call"
_OTHER_EPIC = "queue-prompts-for-later/share-queue-among-robots"
_STORY = "Give Each Task Its CDD Direction"
_MARKDOWN = FidelityFormat("stories", "story_map", "markdown")


class _Stories:
    """The stories practice, which the epic's kind names as its own."""


class _NameTaken(Exception):
    """The edit's own refusal of a second node of one name, as a story map refuses a second story called alike."""


def _read_from_map(path: str, **facts: object) -> SimpleNamespace:
    """A node the graph read from the story map at path, which places it there and in no other file."""
    return SimpleNamespace(path=path, source=SimpleNamespace(file=_MAP_FILE), place_in=lambda file: _MAP_FILE if file == _MAP_FILE else None, **facts)


def _story_at(path: str) -> SimpleNamespace:
    """A story the graph read from the story map at path, its last level naming it."""
    return _read_from_map(path, local_name=path.rpartition("/")[2])


class _StoryMapRead:
    """The stories practice as the graph read the story map: each epic and the stories it holds, by path."""

    def __init__(self, stories_under: dict[str, list[SimpleNamespace]]) -> None:
        stories = {path: held for path, held in stories_under.items()}
        edges = SimpleNamespace(direct_children=lambda parent: stories.get(parent.path, []), direct_edge=lambda child: None)
        self._epics = {path: _read_from_map(path, graph=SimpleNamespace(edges=edges)) for path in stories_under}

    def nodes_at_path(self, path: str) -> list[SimpleNamespace]:
        return [self._epics[path]] if path in self._epics else []


class _Epic(PersistentNode):
    """An epic of the story map, which the edit refuses a story a story of the map is called already."""

    practice_class = _Stories

    def fidelity_formats_of(self, format: str) -> list[FidelityFormat]:
        return [FidelityFormat("stories", "story_map", format)]

    def replay(self, change: NodeChange) -> None:
        raise _NameTaken(f"another story on {_MAP_FILE} is called {change.arguments['name']}")


class _Told(WriteFailuresTold):
    """Who is told the graph's write failures, as a chat is: each kept to be read."""

    def __init__(self) -> None:
        self.told: list = []

    def failed(self, failure: FailedWrite) -> None:
        self.told.append(failure)

    def hand_edit(self, edit: HandEdit) -> None:
        self.told.append(edit)


class _GraphWithMarkdownChosen(Graph):
    """A graph whose one active format is markdown, chosen for the story map, and which finds each change's epic."""

    def __init__(self, epic: _Epic) -> None:
        super().__init__(practices=[])
        self._epic = epic
        self.failures_told = _Told()

    @property
    def active_fidelity_formats(self) -> list[FidelityFormat]:
        return [_MARKDOWN]

    def _found_for(self, change: NodeChange, call: ToolCall) -> tuple[PersistentNode, bool]:
        return self._epic, False


def _epic_of(read: _StoryMapRead) -> _Epic:
    """The epic Build Queue In One Call, read from the story map into the graph read."""
    practice = SimpleNamespace(key="stories", reading=SimpleNamespace(in_graph=read))
    practice.reading.graph = SimpleNamespace(practices=SimpleNamespace(of=lambda kind: practice if kind is _Stories else None))
    epic = _Epic.named("Build Queue In One Call").standing_on(_read_from_map(_EPIC, practice=practice))
    epic._loaded_from = _MAP_FILE
    return epic


def _story_added() -> NodeChange:
    """The new story Give Each Task Its CDD Direction, added to the epic on the story map."""
    return NodeChange(f"{_Epic.__module__}.{_Epic.__qualname__}", _EPIC, _MAP_FILE, "new_story", {"name": _STORY, "actor": "Agent"}, node_name="Build Queue In One Call", practice="stories")


def _synched(epic: _Epic) -> _GraphWithMarkdownChosen:
    graph = _GraphWithMarkdownChosen(epic)
    graph.changes.append(_story_added())
    graph.synch(ToolCall())
    return graph


with description("an addition replayed from the change log"):
    with context("whose node its own file holds under the node it was made on, at the path its name gives"):
        with before.all:
            self.epic = _epic_of(_StoryMapRead({_EPIC: [_story_at(f"{_EPIC}/give-each-task-its-cdd-direction")]}))

        with it("should count the addition as written there"):
            expect(self.epic.holds_addition(_story_added())).to(equal(True))

        with context("as the graph synchs its formats"):
            with before.all:
                self.graph = _synched(self.epic)

            with it("should leave no change waiting for the format"):
                expect(self.graph.changes.waiting_for(_MARKDOWN)).to(be_empty)

            with it("should tell no failed write"):
                expect(self.graph.failures_told.told).to(be_empty)

    with context("whose name a node under another parent has"):
        with before.all:
            self.epic = _epic_of(_StoryMapRead({_EPIC: [], _OTHER_EPIC: [_story_at(f"{_OTHER_EPIC}/give-each-task-its-cdd-direction")]}))

        with it("should not count the addition as written"):
            expect(self.epic.holds_addition(_story_added())).to(equal(False))

        with context("as the graph synchs its formats"):
            with before.all:
                self.graph = _synched(self.epic)

            with it("should tell the edit's refusal as a failed write"):
                expect(self.graph.failures_told.told).to(have_len(1))
