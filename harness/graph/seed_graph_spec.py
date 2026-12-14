"""A graph with no saved file of its own, as a new ticket worktree's or a new session's is, started from the saved graph
another checkout of the repository keeps (CDR 0007): its practices, nodes and manifest moved under its own checkout, so
the next check reads again only the files that differ, never the whole repository (#224)."""

import shutil
from pathlib import Path

from expects import be_none, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.graph_manifest import GraphKey, GraphManifest
from harness.graph.saved_graph import GRAPH_FILE_NAME, SAVED_SHAPE_VERSION, SavedGraph, SavedNode, SavedPractice
from harness.graph.seed_graph import CheckoutMove, SeedGraph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_STORY = "stories:Story:.:Fill Cart"
_CART = "clean_engineering:OoadClass:src/shop.py:Cart"


def _node(node_id: str, node_type: str, practice: str) -> SavedNode:
    return SavedNode({"node_id": node_id, "name": node_id.rpartition(":")[2], "type": node_type, "practice": practice, "file": "src/shop.py", "line": 3, "end_line": 9, "stage": "", "facts": {}})


def _saved(checkout: Path, saved_by: Path | None = None) -> SavedGraph:
    """Every practice a graph holds read from checkout, a story and a class among them, with the manifest of a read of saved_by, checkout when not named."""
    held = {"stories": [_node(_STORY, "Story", "stories")], "clean_engineering": [_node(_CART, "OoadClass", "clean_engineering")]}
    practices = {name: SavedPractice.from_fields(name, str(checkout), {}, held.get(name, []), [], []) for name in Graph().practices.held}
    project = saved_by or checkout
    key = GraphKey.now(SAVED_SHAPE_VERSION, {name: project for name in practices}, [])
    return SavedGraph([], practices).with_manifest(GraphManifest.made(project, key, [project / "src" / "shop.py"]))


def _checkout(folder: Path) -> Path:
    (folder / "src").mkdir(parents=True)
    (folder / "src" / "shop.py").write_text("class Cart:\n    pass\n", encoding="utf-8")
    return folder


def _opened(reading: Path, seed: SeedGraph) -> Graph:
    graph = Graph()
    graph.kept_in = reading / ".sessions" / "ticket"
    graph.kept_in.mkdir(parents=True)
    graph.reads.open_saved(reading, seed)
    return graph


with description("a checkout's graph started from the repository's saved graph"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.main = _checkout(self.folder / "main")
        self.worktree = _checkout(self.folder / "worktree")
        self.seed = SeedGraph(self.main / ".sessions" / "main" / GRAPH_FILE_NAME, self.main)
        self.seed.path.parent.mkdir(parents=True)

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("that keeps no saved graph of its own"):
        with before.each:
            _saved(self.main).written_at(self.seed.path)
            self.graph = _opened(self.worktree, self.seed)

        with it("should hold every node the repository's saved graph keeps"):
            expect(sorted(node_id for node_id in (_STORY, _CART) if self.graph.node(node_id) is not None)).to(equal([_CART, _STORY]))

        with it("should read each practice from its own checkout"):
            expect(set(self.graph.practices.roots_by_key.values())).to(equal({self.worktree.resolve()}))

        with it("should hold a manifest naming its own checkout"):
            expect(self.graph.manifest.project).to(equal(self.worktree.resolve()))

        with it("should save the graph as its own file"):
            expect((self.graph.kept_in / GRAPH_FILE_NAME).is_file()).to(be_true)

        with it("should save its own file with each practice read from its own checkout"):
            saved = SavedGraph.from_file(self.graph.kept_in / GRAPH_FILE_NAME)
            expect({practice.source_root for practice in saved.practices.values()}).to(equal({str(self.worktree.resolve())}))

        with it("should find no file changed when its checkout holds what the repository's graph was read from"):
            expect(self.graph.reads.current(False)).to(be_none)

    with context("that keeps a saved graph of its own"):
        with before.each:
            _saved(self.main).written_at(self.seed.path)
            own = SavedGraph([], {"stories": SavedPractice.from_fields("stories", str(self.worktree), {}, [_node(_STORY, "Story", "stories")], [], [])})
            (self.worktree / ".sessions" / "ticket").mkdir(parents=True)
            own.written_at(self.worktree / ".sessions" / "ticket" / GRAPH_FILE_NAME)
            self.graph = Graph()
            self.graph.kept_in = self.worktree / ".sessions" / "ticket"
            self.graph.reads.open_saved(self.worktree, self.seed)

        with it("should hold its own graph, not the repository's"):
            expect(self.graph.node(_CART)).to(be_none)

    with context("whose repository's saved graph was saved by another checkout than it names"):
        with before.each:
            _saved(self.main, saved_by=self.folder / "elsewhere").written_at(self.seed.path)
            self.graph = _opened(self.worktree, self.seed)

        with it("should hold no node of it"):
            expect(self.graph.node(_STORY)).to(be_none)


with description("a saved graph moved from the checkout that saved it to the one reading it"):
    with before.each:
        self.move = CheckoutMove(Path("C:/dev/repo"), Path("C:/dev/repo-worktrees/ticket"))

    with it("should name a folder under the checkout that saved it at the same place under the one reading it"):
        expect(self.move.path("C:\\dev\\repo\\src")).to(equal(str(Path("C:/dev/repo-worktrees/ticket/src"))))

    with it("should write a path with forward slashes as it was written"):
        expect(self.move.path("C:/dev/repo/harness/.context/ux")).to(equal("C:/dev/repo-worktrees/ticket/harness/.context/ux"))

    with it("should keep a path outside the checkout that saved it"):
        expect(self.move.path("C:\\runtime\\cdd_guidance\\patterns\\lern")).to(equal("C:\\runtime\\cdd_guidance\\patterns\\lern"))

    with it("should move the root and every folder a graph key says a practice is read under"):
        expect(self.move.read_from("C:/dev/repo under C:/dev/repo/a, C:/dev/repo/b")).to(equal("C:/dev/repo-worktrees/ticket under C:/dev/repo-worktrees/ticket/a, C:/dev/repo-worktrees/ticket/b"))
