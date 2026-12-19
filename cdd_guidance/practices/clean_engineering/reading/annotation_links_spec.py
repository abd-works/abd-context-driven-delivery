"""The annotations Clean Engineering reads: one node for each definition a decorator names, joined by the dotted path of
the module that declares it and its name, and an ``annotatedWith`` edge from each class, operation and property to each
annotation its own decorators name, resolved through the imports of the file that uses it."""

from expects import be, contain_exactly, contain_only, equal, expect
from mamba import before, description, it

from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files

# A shop's mark, declared in one file by a module-level assignment and re-exported by its package, and a car that uses
# it through the package, with a property, its setter and a cached property read from functools through the module.
_SHOP = {
    "shop/marks.py": "class Mark:\n    pass\n\n\nmark = Mark\n",
    "shop/__init__.py": "from shop.marks import mark\n",
    "shop/car.py": (
        "import functools\nfrom shop import mark\n\n\n@mark\nclass Car:\n"
        "    @property\n    def wheels(self) -> int:\n        return 4\n\n"
        "    @wheels.setter\n    def wheels(self, value: int) -> None:\n        pass\n\n"
        "    @functools.cached_property\n    def doors(self) -> int:\n        return 2\n"
    ),
}

_MARK = "clean_engineering:Annotation:shop.marks.mark"
_PROPERTY = "clean_engineering:Annotation:builtins.property"


def _annotations(practice) -> list[str]:
    """The identity of each annotation node the practice holds."""
    return [node.get_fact("identity") for node in practice.reading.in_graph.nodes("Annotation")]


def _annotated(practice, node_id: str) -> list[str]:
    """The identity of each annotation the node of node_id is annotated with."""
    in_graph = practice.reading.in_graph
    node = in_graph.node(node_id)
    return [edge.child.get_fact("identity") for edge in in_graph.edge_index.from_parent("annotatedWith", node)]


with description("the annotations Clean Engineering reads from the decorators of the code"):
    with before.all:
        self.fixture = practice_from_files(_SHOP)
        self.practice = self.fixture.practice

    with it("should hold one node for each definition the decorators name, by the declaring module's path and its name"):
        expect(_annotations(self.practice)).to(contain_only(
            "shop.marks.mark", "builtins.property", "builtins.property.setter", "functools.cached_property",
        ))

    with it("should hold a project's annotation at the file that declares it"):
        expect(self.practice.reading.in_graph.node(_MARK).source.file).to(equal("shop/marks.py"))

    with it("should hold an annotation of a module outside the project with no file"):
        expect(self.practice.reading.in_graph.node(_PROPERTY).source.file or "").to(equal(""))

    with it("should link a class to the annotation it uses through its package's re-export"):
        expect(_annotated(self.practice, "clean_engineering:OoadClass:shop/car.py:Car")).to(contain_exactly("shop.marks.mark"))

    with it("should link a property to the built-in property"):
        expect(_annotated(self.practice, "clean_engineering:Property:shop/car.py:wheels:Car")).to(contain_exactly("builtins.property"))

    with it("should link a setter to the built-in property's setter"):
        expect(_annotated(self.practice, "clean_engineering:Operation:shop/car.py:wheels:Car")).to(contain_exactly("builtins.property.setter"))

    with it("should link a cached property to functools' cached_property, through the module the file imports"):
        expect(_annotated(self.practice, "clean_engineering:Property:shop/car.py:doors:Car")).to(contain_exactly("functools.cached_property"))

    with it("should link a project's annotation to the class it is"):
        in_graph = self.practice.reading.in_graph
        edges = in_graph.edge_index.from_parent("hasType", in_graph.node(_MARK))
        expect([edge.child.node_id for edge in edges]).to(contain_exactly("clean_engineering:OoadClass:shop/marks.py:Mark"))

    with description("that a refresh of the using file reads again"):
        with before.all:
            self.fixture = practice_from_files(_SHOP)
            self.practice = self.fixture.practice
            self.mark = self.practice.reading.in_graph.node(_MARK)
            self.practice.reading.graph.refresh([str(self.fixture.root / "shop/car.py")])

        with it("should keep the annotation node of the declaring file"):
            expect(self.practice.reading.in_graph.node(_MARK)).to(be(self.mark))

        with it("should link the class read again to it"):
            expect(_annotated(self.practice, "clean_engineering:OoadClass:shop/car.py:Car")).to(contain_exactly("shop.marks.mark"))

    with description("that a refresh of the declaring file reads again"):
        with before.all:
            self.fixture = practice_from_files(_SHOP)
            self.practice = self.fixture.practice
            self.practice.reading.graph.refresh([str(self.fixture.root / "shop/marks.py")])

        with it("should link the class that uses it to the annotation read again"):
            expect(_annotated(self.practice, "clean_engineering:OoadClass:shop/car.py:Car")).to(contain_exactly("shop.marks.mark"))

        with it("should hold the annotation once"):
            expect(_annotations(self.practice).count("shop.marks.mark")).to(equal(1))
