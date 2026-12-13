"""The warning a node keeps when a rename left another fidelity keeping it in a folder still named as it was: raised by
the practice from the path link that joins the node to that folder, shown beside the node's rules in the explorer, never
a violation, and cleared when generating that fidelity brings the folder in line or the folder is gone (card
e285a80e49b9)."""

import shutil
from pathlib import Path

from expects import be_empty, contain, equal, expect, have_key
from mamba import after, before, context, description, it

from harness.graph.fidelities_disagree import FIDELITIES_DISAGREE_FACT, FidelitiesDisagree
from harness.graph.graph import Graph
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
import cdd_guidance.patterns  # noqa: F401 - registers the patterns with the graph's overlays
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MODEL_FILE = "ledger/.context/ledger-model.md"
_MODEL = (
    "# Ledger Model\n"
    "\n"
    "## ChangeLog <<Repository>>\n"
    "\n"
    "The log of every change.\n"
    "\n"
    "+ append(change: NodeChange): NodeChange\n"
)
_KEPT_IN = "ledger/change_journal"


with description("a node whose name a rename changed at one fidelity"):
    with before.each:
        self.root = Path(SPEC_FOLDERS.made())
        (self.root / "ledger" / ".context").mkdir(parents=True)
        (self.root / _KEPT_IN).mkdir(parents=True)
        (self.root / _MODEL_FILE).write_text(_MODEL, encoding="utf-8")
        self.graph = Graph()
        self.graph.load_files(str(self.root), ["clean_engineering"], [_MODEL_FILE])
        self.node = next(node for node in self.graph.practices.named("clean_engineering").reading.in_graph.nodes() if node.name == "ChangeLog" and node.type == "OoadClass")

    with after.each:
        shutil.rmtree(self.root, ignore_errors=True)

    with context("with no fidelity keeping it under another name"):
        with it("should keep no warning"):
            expect(FidelitiesDisagree(self.node).warnings).to(be_empty)

    with context("that the code fidelity keeps in a folder of its old name"):
        with before.each:
            FidelitiesDisagree(self.node).raised("code", _KEPT_IN)

        with it("should warn which fidelity keeps it where"):
            expect([(each.fidelity, each.kept_in) for each in FidelitiesDisagree(self.node).warnings]).to(equal([("code", _KEPT_IN)]))

        with it("should say how to bring the fidelities in line"):
            expect(FidelitiesDisagree(self.node).warnings[0].message).to(contain("generate code"))

        with it("should show the warning on the node's entry in the explorer"):
            entry = self.graph.explorer_branch(self.node.node_id)
            expect([each.kept_in for each in entry.warnings]).to(equal([_KEPT_IN]))

        with it("should report no violation for it"):
            expect([violation.message for violation in self.node.rules.violations if _KEPT_IN in violation.message]).to(be_empty)

        with it("should keep the warning with the node's saved facts"):
            expect(self.node.facts[FIDELITIES_DISAGREE_FACT]).to(equal({"code": _KEPT_IN}))

        with context("that generating code brought in line"):
            with before.each:
                FidelitiesDisagree(self.node).cleared("code")

            with it("should keep no warning"):
                expect(FidelitiesDisagree(self.node).warnings).to(be_empty)

            with it("should save no warning with its facts"):
                expect(self.node.facts).not_to(have_key(FIDELITIES_DISAGREE_FACT))

        with context("whose folder is gone from the source root"):
            with before.each:
                shutil.rmtree(self.root / _KEPT_IN)

            with it("should keep no warning"):
                expect(FidelitiesDisagree(self.node).warnings).to(be_empty)
