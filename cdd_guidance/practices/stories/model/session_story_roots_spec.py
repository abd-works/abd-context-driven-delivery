"""A session's Stories graph holds only the stories under the folders the session names for Stories."""

import tempfile
from pathlib import Path

from expects import be_empty, equal, expect
from mamba import after, before, description, it

from harness.graph.graph import Graph
from harness.graph.graph_build import BuildOrder, BuildStep, BuildTask
from harness.guidance.worked_session import NoSessionOutput

from cdd_guidance.practices.stories.stories import Stories

_TESTS_MAP = "# (E) Take Orders\n## (S) Customer --> Place Order\n"
_SYSTEMS_MAP = "# (E) Take Orders\n## (S) Clerk --> Reserve Stock\n# (E) Ship Orders\n## (S) Clerk --> Pack Order\n"


class _FidelityOutput(NoSessionOutput):
    """What a fidelity has in a session that names further folders for it."""

    def __init__(self, roots: list[Path]) -> None:
        self.roots = roots


class _StoriesOutput:
    """What Stories has in a session: the folder named for it, and a further folder each fidelity reads."""

    session = None

    def __init__(self, folder: Path, roots: list[Path]) -> None:
        self.folder = folder
        self._roots = roots

    def of_fidelity(self, fidelity) -> _FidelityOutput:
        return _FidelityOutput(self._roots)


def _project() -> tuple[tempfile.TemporaryDirectory, Path]:
    """A project with two sessions' story maps: tests' and systems'."""
    folder = tempfile.TemporaryDirectory()
    root = Path(folder.name).resolve()
    for relative, text in {"tests/.context/story-map.md": _TESTS_MAP, "systems/.context/story-map.md": _SYSTEMS_MAP}.items():
        (root / relative).parent.mkdir(parents=True, exist_ok=True)
        (root / relative).write_text(text, encoding="utf-8")
    return folder, root


with description("a session whose Stories folders are tests, in a project that also keeps another session's story map") as self:
    with before.all:
        self.folder, self.root = _project()
        self.graph = Graph()
        self.stories = self.graph.practices.of(Stories)
        self.stories.work_in(_StoriesOutput(self.root / "tests" / ".context", [self.root / "tests"]))
        self.graph.load_working_copy(str(self.root), {self.stories.key: str(self.root)}, force=True)
        self.nodes = self.stories.reading.in_graph.nodes()

    with after.all:
        self.folder.cleanup()

    with it("should hold the stories of its own story map"):
        expect([node.name for node in self.stories.reading.in_graph.nodes("Story")]).to(equal(["Place Order"]))

    with it("should hold no epic only the other session's map writes"):
        expect([node.name for node in self.stories.reading.in_graph.nodes("Epic")]).to(equal(["Take Orders"]))

    with it("should read no node from the other session's folder"):
        expect([node.source.file for node in self.nodes if node.source is not None and node.source.file.startswith("systems/")]).to(be_empty)

    with it("should read nothing from the other session's story map when a refresh names it"):
        self.graph.refresh(["systems/.context/story-map.md"])
        expect([node.name for node in self.stories.reading.in_graph.nodes("Story")]).to(equal(["Place Order"]))

    with it("should send the folders it reads to a graph worker with each build"):
        order = BuildOrder.from_graph(self.graph, BuildTask(BuildStep.READ), self.root / "graph.json")
        expect(order.reads_under).to(equal({"stories": [self.root / "tests" / ".context", self.root / "tests"]}))
