"""Every edge a read of the practices' fixture projects makes between two nodes is a relationship the schema of its
parent's type declares, leading to a type that relationship names, and kept one of the four ways (*DeclaredLinks*), or
it places its child where a child list of the parent's type names it. A link a file writes that no schema declares is
then found here, rather than left behind by a removal at its other end, which takes out only the links the schemas say
it has (the person, 2026-12-15: "you remove a node, you remove its edges. FULL STOP")."""

from pathlib import Path

from expects import be_empty, expect
from mamba import _it, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from cdd_guidance.practices.stories.model.fixtures.bookshop_project import BookshopWorkingCopy
from cdd_guidance.practices.ux.model.json.every_node_tool_fixture import FILES as SHOP_FILES
from harness.graph.declared_links import DeclaredLinks
from harness.graph.graph import Graph
from space.session.spec_support.spec_folders import SPEC_FOLDERS

FIVE = ("stories", "ddd", "clean_engineering", "ux", "bdd")
# Clean Engineering's Bookshop: three modules of Python and the class model of each.
_CODE_BOOKSHOP = Path(__file__).resolve().parents[2] / "cdd_guidance" / "practices" / "clean_engineering" / "model" / "fixtures" / "bookshop"
_MODULES = ("catalogue", "ordering", "fulfilment")


def _shop_files() -> dict[str, str]:
    """UX's shop, a map whose screens show the scenarios and steps of its story map, beside Clean Engineering's
    Bookshop, its code under ``src/`` as its imports name it and each module's class model where the model fidelity
    writes it."""
    code = {f"src/{file.relative_to(_CODE_BOOKSHOP / 'code').as_posix()}": file.read_text(encoding="utf-8") for file in sorted((_CODE_BOOKSHOP / "code").rglob("*.py"))}
    models = {f"src/{module}/.context/{module}-model.md": (_CODE_BOOKSHOP / f"{module}-model.md").read_text(encoding="utf-8") for module in _MODULES}
    return {**SHOP_FILES, **code, **models}


def _read(files: dict[str, str]) -> Graph:
    """A graph that read files, written into a folder of their own, with every practice of the five."""
    root = Path(SPEC_FOLDERS.made())
    for name, text in files.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")
    graph = Graph()
    graph.load_files(str(root), list(FIVE), ["."])
    return graph


def _unkept(spec, practice: str) -> list[str]:
    """Each edge of the two reads whose parent is of practice and that no schema declares or keeps."""
    return [each for each in spec.unkept if each.startswith(f"{practice}: ")]


with description("an edge a read of the practices' fixture projects makes between two nodes") as self:
    with before.all:
        self.bookshop = BookshopWorkingCopy(practices=FIVE)
        self.graphs = (self.bookshop.graph, _read(_shop_files()))
        self.unkept = sorted({each for graph in self.graphs for each in DeclaredLinks(graph.practices.held.values()).unkept_edges(graph)})

    with it("should be declared and kept by the Stories schema when a story map's or scenario's node leads it"):
        expect(_unkept(self, "stories")).to(be_empty)

    with it("should be declared and kept by the DDD schema when a domain model's node leads it"):
        expect(_unkept(self, "ddd")).to(be_empty)

    # Pending on the lead's choice (card 5fada6e47cdf step 3): Clean Engineering's reading names several relationships
    # otherwise than its schema (hasParameter and parameters, returns and returnType, properties and participants, a
    # class's composition, aggregation, association and relative edges and its relationship nodes), records an example's
    # demonstrates and retrievedUsing back on the class and property under the same names, links a call to a class, and
    # leaves a package's dependsOn and a parameter's hasType undeclared.
    with _it("should be declared and kept by the Clean Engineering schema when a class, member or module leads it"):
        expect(_unkept(self, "clean_engineering")).to(be_empty)

    with it("should be declared and kept by the UX schema when a UX map's node leads it"):
        expect(_unkept(self, "ux")).to(be_empty)

    with it("should be declared and kept by the BDD schema when a spec's node leads it"):
        expect(_unkept(self, "bdd")).to(be_empty)

    with it("should hold an edge of each of the five practices, so the check reads them all"):
        practices = {key for graph in self.graphs for key, practice in graph.practices.opened.items() if next(iter(practice.reading.in_graph.edge_index.of()), None)}
        expect(set(FIVE) - practices).to(be_empty)
