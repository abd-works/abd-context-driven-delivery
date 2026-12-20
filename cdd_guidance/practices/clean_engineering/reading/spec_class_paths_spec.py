"""Where Clean Engineering's reading puts a class of test code in its module's paths: under its file's name, so a spec's
classes never take the path of the module's own classes, nor those of another spec of the same folder (card
2d132380adab: a spec's private `_Fidelity` took the path of the production `Fidelity`, since the underscore is how
Python writes private and the path joins a card's `- tidy()` to the code's `_tidy`, so `FidelitySessionOutput` could
not be renamed `Fidelity`)."""

from expects import be_none, contain, equal, expect
from mamba import after, before, context, description, it

from harness.graph.graph import Graph
from harness.graph.rule_fixture import RuleFixture
from harness.graph.saved_graph import SavedGraph

from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering
from cdd_guidance.practices.clean_engineering.model.edited_project_spec_support import EditedProject, projects_closed

# A module's production class, and two specs beside it, each with a class of its own: a private one of the production
# class's name, and one name the two specs share.
_FILES = {
    "shop/.context/module-context.md": "# shop\n\nThe shop.\n",
    "shop/output.py": "class Fidelity:\n    def run(self) -> None:\n        pass\n",
    "shop/output_spec.py": "class _Fidelity:\n    def __init__(self) -> None:\n        self.name = 'story_map'\n\n\nclass Edited:\n    pass\n",
    "shop/standing_spec.py": "class Edited:\n    pass\n",
}


def _class(in_graph, name: str, file: str):
    return next(node for node in in_graph.nodes("OoadClass") if node.name == name and node.source.file == file)


with description("a class of test code, in its module's paths"):
    with before.all:
        self.in_graph = RuleFixture(CleanEngineering, _FILES).practice.reading.in_graph

    with it("should stand under its file's name in its module"):
        expect(_class(self.in_graph, "_Fidelity", "shop/output_spec.py").path).to(equal("shop/output-spec/fidelity"))

    with it("should leave the module's own class of that name at the module's path"):
        expect(self.in_graph.nodes_at_path("shop/fidelity")).to(equal([_class(self.in_graph, "Fidelity", "shop/output.py")]))

    with it("should keep apart two specs' classes of one name"):
        expect([_class(self.in_graph, "Edited", file).path for file in ("shop/output_spec.py", "shop/standing_spec.py")]).to(
            equal(["shop/output-spec/edited", "shop/standing-spec/edited"]))

    with it("should put its members under it"):
        expect(self.in_graph.node_at_path("shop/output-spec/fidelity/init").name).to(equal("__init__"))

    with context("on a graph saved and read back"):
        with before.all:
            graph = Graph()
            graph.practices.restore(SavedGraph.from_text(SavedGraph.from_graph(self.in_graph.graph).text))
            self.restored = graph.practices.named("clean_engineering").reading.in_graph

        with it("should stand under its file's name still"):
            expect(self.restored.node_at_path("shop/output-spec/fidelity")).not_to(be_none)

    with context("beside a production class renamed to its name"):
        with before.all:
            self.project = EditedProject({**_FILES, "shop/output.py": "class FidelitySessionOutput:\n    def run(self) -> None:\n        pass\n"}, formats=("python",))
            self.refusal = self.project.refusal("ooad-class.rename", file="shop/output.py", read_path="shop/fidelity-session-output", name="Fidelity")

        with after.all:
            projects_closed()

        with it("should let the rename through"):
            expect(self.refusal).to(equal(""))

        with it("should rename the production class in its file"):
            expect(self.project.texts["shop/output.py"]).to(contain("class Fidelity:"))
