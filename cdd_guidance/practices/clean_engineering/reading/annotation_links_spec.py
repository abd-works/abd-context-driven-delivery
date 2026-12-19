"""The annotations Clean Engineering reads: one node for each definition a decorator names, joined by the dotted path of
the module that declares it and its name, and an ``annotatedWith`` edge from each class, operation and property to each
annotation its own decorators name, resolved through the imports of the file that uses it."""

from pathlib import Path

from expects import be, be_false, be_true, contain_exactly, contain_only, equal, expect
from mamba import after, before, description, it

from cdd_guidance.practices.clean_engineering.reading.annotation_links import AnnotationLinks
from cdd_guidance.practices.clean_engineering.rules.rule_examples import practice_from_files
from harness.graph.graph import Graph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS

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

# The same mark passed on by a star import of its package, as harness.agent_tools passes on agent_tool, and used both
# through the package and from the file that declares it.
_SHOP_PASSED_ON = {
    "shop/marks.py": "class Mark:\n    pass\n\n\nmark = Mark\n",
    "shop/__init__.py": "from .marks import *  # noqa: F403\n",
    "shop/car.py": "from shop import mark\n\n\n@mark\nclass Car:\n    pass\n",
    "shop/van.py": "from shop.marks import mark\n\n\n@mark\nclass Van:\n    pass\n",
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

    with description("declared for a class, used by no decorator"):
        with before.all:
            self.declaring = practice_from_files({
                "shop/marks.py": "class Mark:\n    pass\n\n\nclass Plain:\n    pass\n\n\nmark = Mark\nseal = Mark()\nplain = Plain\nlimit = 3\n",
            })
            in_graph = self.declaring.practice.reading.in_graph
            self.declared = AnnotationLinks(self.declaring.practice.reading).declared_as(in_graph.node("clean_engineering:OoadClass:shop/marks.py:Mark"))

        with it("should answer an annotation for each module-level name the file assigns the class, or an instance of it, in the file's order"):
            expect([node.get_fact("identity") for node in self.declared]).to(equal(["shop.marks.mark", "shop.marks.seal"]))

        with it("should hold each at the line that declares it"):
            expect([node.source.start_line for node in self.declared]).to(equal([9, 10]))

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

    with description("whose declaring file is in the project and not read yet, in a graph opened by names"):
        with before.all:
            self.made = SPEC_FOLDERS.temporary()
            root = Path(self.made.name).resolve()
            for path, text in _SHOP.items():
                (root / path).parent.mkdir(parents=True, exist_ok=True)
                (root / path).write_text(text, encoding="utf-8")
            self.graph = Graph(PRACTICE_CATALOGUE.create_all())
            self.graph.reads.open_names(root)
            self.graph.reads.open_files([root / "shop/car.py"])
            self.in_graph = self.graph.practices.named("clean_engineering").reading.in_graph
            self.named = self.in_graph.node(_MARK)
            self.root = root

        with after.all:
            self.made.cleanup()

        with it("should hold the annotation by its name alone, at the id the declaring file's read gives it"):
            expect(self.named.is_named_only).to(be_true)

        with it("should hold it at the declaring file"):
            expect(self.named.source.file).to(equal("shop/marks.py"))

        with it("should link the class that uses it to it"):
            car = self.in_graph.node("clean_engineering:OoadClass:shop/car.py:Car")
            expect([edge.child.node_id for edge in self.in_graph.edge_index.from_parent("annotatedWith", car)]).to(contain_exactly(_MARK))

        with description("then the declaring file opened"):
            with before.all:
                self.graph.reads.open_files([self.root / "shop/marks.py"])
                self.read = self.in_graph.node(_MARK)

            with it("should hold the annotation read, at the same id"):
                expect(self.read.is_named_only).to(be_false)

            with it("should keep the class linked to it"):
                car = self.in_graph.node("clean_engineering:OoadClass:shop/car.py:Car")
                expect([edge.child.node_id for edge in self.in_graph.edge_index.from_parent("annotatedWith", car)]).to(contain_exactly(_MARK))

    with description("passed on by a star import of its package and used both through the package and from its own file"):
        with before.all:
            self.practice = practice_from_files(_SHOP_PASSED_ON).practice

        with it("should hold one node for it, at the file that declares it"):
            expect(_annotations(self.practice)).to(contain_exactly("shop.marks.mark"))

        with it("should link the class that uses it through the package to it"):
            expect(_annotated(self.practice, "clean_engineering:OoadClass:shop/car.py:Car")).to(contain_exactly("shop.marks.mark"))

        with it("should link the class that uses it from its own file to it"):
            expect(_annotated(self.practice, "clean_engineering:OoadClass:shop/van.py:Van")).to(contain_exactly("shop.marks.mark"))
