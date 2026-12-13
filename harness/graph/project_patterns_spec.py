"""The patterns a graph overlays for a project: those CDD ships and those the project keeps in its own guidelines
folder that its .context/config.json lists, read for that project alone."""

import os
import shutil
import stat
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns CDD ships with the graph's overlays
from harness.graph.graph import AppliedOverlays, Graph
from harness.graph.graph_build import BuildOrder, BuildStep, BuildTask
from harness.graph.pattern_overlays import PatternOverlays
from harness.graph.saved_graph import SavedGraph
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.copied_tree import copy_tree

# A project that keeps acme_domain_driven in its guidelines folder and does not list lern_domain_driven.
_ACME = Path(__file__).resolve().parent / "_examples" / "project_guidelines"


def _copied_acme(target: Path) -> None:
    """Copy the project's guidelines to target, every folder and file of the copy writable: a checkout on Windows can
    mark its folders read-only, which a copy keeps, and the examples then could not delete the folder they copied."""
    copy_tree(_ACME, target)
    for path in [target, *target.rglob("*")]:
        os.chmod(path, stat.S_IWRITE | stat.S_IREAD | (stat.S_IEXEC if path.is_dir() else 0))
_REPLACED = "repository-is-collection-lifecycle"


def _ddd():
    return next(practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key == "ddd")


with description("the patterns a graph overlays for a project"):
    with before.all:
        self.folder = Path(SPEC_FOLDERS.made(prefix="project-patterns-"))
        self.acme = self.folder / "acme"
        _copied_acme(self.acme)
        self.other = self.folder / "other"
        self.other.mkdir()
        self.ddd = _ddd()

    with after.all:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("with a project that keeps its own pattern and leaves the LERN pattern out of its list"):
        with before.all:
            self.overlays = PatternOverlays.from_project(self.acme, ["acme_domain_driven", "lern_domain_driven"])

        with it("should list its own pattern"):
            expect(self.overlays.names).to(contain("acme_domain_driven"))

        with it("should not list the pattern it leaves out of its list"):
            expect("lern_domain_driven" in self.overlays.names).to(equal(False))

        with it("should apply its own pattern and leave out one it does not list"):
            expect([pattern.pattern for pattern in self.overlays.patterns]).to(equal(["acme_domain_driven"]))

        with it("should check a practice with its own pattern's graph rule in place of the practice's of that name"):
            expect(type(self.overlays.checks_of(self.ddd)[_REPLACED]).__module__).to(contain(".acme_domain_driven.practices.ddd.rules"))

        with it("should read its own pattern's written rules"):
            expect([rule.slug for rule in self.overlays.pattern_named("acme_domain_driven").rules]).to(equal(["repository-is-crud", "root-saves-itself"]))

    with context("with another project the same process serves"):
        with before.all:
            self.overlays = PatternOverlays.from_project(self.other, ["acme_domain_driven", "lern_domain_driven"])

        with it("should not list the first project's pattern"):
            expect("acme_domain_driven" in self.overlays.names).to(equal(False))

        with it("should apply the LERN pattern"):
            expect([pattern.pattern for pattern in self.overlays.patterns]).to(equal(["lern_domain_driven"]))

        with it("should check a practice with the practice's own rule"):
            expect(type(self.overlays.checks_of(self.ddd)[_REPLACED]).__module__).to(equal("cdd_guidance.practices.ddd.rules.tactical"))

    with context("with a project whose own pattern does not import"):
        with before.all:
            self.broken = self.folder / "broken"
            _copied_acme(self.broken)
            module = self.broken / "guidelines" / "acme_domain_driven" / "acme_domain_driven.py"
            module.write_text("def unfinished(:\n", encoding="utf-8")
            (self.broken / ".context" / "config.json").write_text(
                '{"guidelines_folder": "guidelines", "guidelines": ["ddd", "acme_domain_driven", "lern_domain_driven"]}', encoding="utf-8"
            )
            self.overlays = PatternOverlays.from_project(self.broken, ["acme_domain_driven", "lern_domain_driven"])

        with it("should apply the shipped pattern its list names"):
            expect([pattern.pattern for pattern in self.overlays.patterns]).to(equal(["lern_domain_driven"]))

        with it("should not list the pattern that does not import"):
            expect("acme_domain_driven" in self.overlays.names).to(equal(False))

    with context("with overlays asked for that are no pattern the project uses"):
        with before.all:
            self.asked = ["lern_domain_driven", "nonsense_pattern", str(self.other)]
            self.overlays = PatternOverlays.from_project(self.acme, self.asked)

        with it("should apply none of them"):
            expect((self.overlays.patterns, self.overlays.paths)).to(equal(([], [])))

        with it("should keep each as refused"):
            expect(self.overlays.refused).to(equal(self.asked))

    with context("with another project's own pattern folder asked for"):
        with it("should refuse it"):
            folder = str(self.acme / "guidelines" / "acme_domain_driven")
            expect(PatternOverlays.from_project(self.other, [folder]).refused).to(equal([folder]))

    with context("with its own pattern asked for by its folder"):
        with it("should apply it"):
            folder = str(self.acme / "guidelines" / "acme_domain_driven")
            expect([pattern.pattern for pattern in PatternOverlays.from_project(self.acme, [folder]).patterns]).to(equal(["acme_domain_driven"]))

    with context("with a graph told to apply a pattern its project does not list"):
        with before.all:
            self.graph = Graph([_ddd()])
            self.graph.use_patterns_of(self.acme)
            self.graph.overlays = ["mern_domain_driven"]
            self.message = AppliedOverlays(self.graph).message

        with it("should say none was applied"):
            expect(self.message).to(contain("Applied pattern overlays: none."))

        with it("should name the pattern it did not apply and the patterns the project can use"):
            expect(self.message).to(contain("Not applied: mern_domain_driven. The patterns this project can use: acme_domain_driven."))

    with context("with a graph that applied the project's own pattern, whose folder is then deleted, as a rename leaves it"):
        with before.all:
            self.renamed = self.folder / "renamed"
            _copied_acme(self.renamed)
            (self.renamed / "src").mkdir()
            (self.renamed / "src" / "cart.py").write_text("class Cart:\n    def add(self):\n        pass\n", encoding="utf-8")
            self.pattern_folder = self.renamed / "guidelines" / "acme_domain_driven"
            practices = [practice for practice in PRACTICE_CATALOGUE.create_all(fidelity=None) if practice.key == "clean_engineering"]
            self.graph = Graph(practices)
            self.graph.use_patterns_of(self.renamed)
            self.graph.load_working_copy(str(self.renamed), {"clean_engineering": "."}, overlays=["acme_domain_driven"])
            shutil.rmtree(self.pattern_folder)
            self.graph.refresh([str(self.renamed / "src" / "cart.py")])

        with it("should no longer list the deleted folder among the overlays the refreshed graph holds"):
            expect(self.graph.overlays).to(equal([]))

        with it("should no longer save the deleted folder among its overlays"):
            expect(SavedGraph.from_graph(self.graph).overlays).to(equal([]))

        with it("should drop the nodes read from the deleted folder"):
            held = {node.source.file for practice in self.graph.practices.opened.values() for node in practice.reading.in_graph.nodes()}
            expect(sorted(file for file in held if file.startswith("guidelines/"))).to(equal([]))

        with it("should keep the nodes of the files still there"):
            held = {node.source.file for practice in self.graph.practices.opened.values() for node in practice.reading.in_graph.nodes()}
            expect("src/cart.py" in held).to(equal(True))

    with context("with a graph that chooses its patterns among a project's"):
        with before.all:
            self.graph = Graph([_ddd()])
            self.graph.use_patterns_of(self.acme)
            self.graph.overlays = ["acme_domain_driven"]

        with it("should apply the project's own pattern"):
            expect([pattern.pattern for pattern in self.graph.applied_patterns.patterns]).to(equal(["acme_domain_driven"]))

        with it("should tell a worker that builds it which project its patterns are chosen among"):
            order = BuildOrder.from_graph(self.graph, BuildTask(BuildStep.READ), SavedGraph.from_graph(self.graph))
            expect(BuildOrder.from_text(order.text).patterns_project).to(equal(self.acme.resolve()))

        with it("should tell a worker that builds it which folder the graph is kept in"):
            self.graph.kept_in = self.acme / ".sessions" / "checkout-flow"
            order = BuildOrder.from_graph(self.graph, BuildTask(BuildStep.READ), SavedGraph.from_graph(self.graph))
            expect(BuildOrder.from_text(order.text).kept_in).to(equal(self.graph.kept_in))
