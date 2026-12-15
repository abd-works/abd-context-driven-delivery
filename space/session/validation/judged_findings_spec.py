"""The findings a judge fails a validation report's rules with, saved as violations on the nodes they judge: each finding
is put on the node whose lines hold it, in the graph validate saved beside the report, and read from there afterwards,
so the board, the explorer and the violation history all name the node a judged finding is on, as they name a graph
hit's."""

import shutil
from pathlib import Path
from unittest.mock import patch

from expects import be_false, be_true, equal, expect
from mamba import after, before, context, description, it

from harness.graph.location import Location
from harness.graph.saved_graph import SavedGraph, SavedNode, SavedPractice
from harness.graph.violation import FoundBy, FoundOn, Violation
from space.session.validation.judged_findings import JudgedFindings
from space.session.validation.validation_report import ValidationReport
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_GRAPH_SECTION = "# Graph rule validation\n\n### `limit-function-lines`\n\n- [X] **ERROR** **[graph rule]** - `src/shelf.py`: too long\n\n"
_JUDGMENT = (
    "## Judgment — `src/shelf.py`\n\n"
    "### `limit-comments` — Fail\n"
    "- shelf.py:5 the comment narrates the line below it\n"
    "- shelf.py:40 a comment after the class\n"
)
_EDITED_JUDGMENT = "## Judgment — `src/shelf.py`\n\n### `limit-comments` — Fail\n- shelf.py:2 the class comment narrates its name\n"


class _Fidelity:
    """The fidelity a report validated, as its report's name opens with its slug."""

    def __init__(self, slug: str) -> None:
        self.slug = slug


def _node(node_id: str, type: str, name: str, line: int, end_line: int) -> SavedNode:
    return SavedNode({"node_id": node_id, "name": name, "type": type, "practice": "clean_engineering", "file": "src/shelf.py", "line": line, "end_line": end_line, "stage": "", "facts": {}})


def _saved(folder: Path, *nodes: SavedNode) -> SavedGraph:
    """The graph validate saves beside a report: the class it hit, read from folder."""
    hit = Violation(FoundBy("limit-function-lines", "clean_engineering", FoundOn("cl-shelf", "OoadClass `Shelf`")), "too long", Location("src/shelf.py", 1, 8))
    return SavedGraph([], {"clean_engineering": SavedPractice.from_fields("clean_engineering", str(folder), {}, list(nodes), [], [hit])})


def _on_nodes(findings: list[Violation]) -> list[tuple[str, str, int | None]]:
    return [(finding.node_id, finding.subject, finding.line) for finding in findings]


with description("the findings of a judged validation report") as self:
    with before.each:
        self.top = Path(SPEC_FOLDERS.made(prefix="judged-findings-")).resolve()
        reports = self.top / ".sessions" / "alpha" / "validation-reports"
        reports.mkdir(parents=True)
        self.report = ValidationReport(reports / "clean-engineering-code-20261203T100000.md", _Fidelity("clean-engineering-code"))
        self.report.write(_GRAPH_SECTION + _JUDGMENT)
        self.findings = JudgedFindings(self.report, self.top, self.top)

    with after.each:
        shutil.rmtree(self.top, ignore_errors=True)

    with context("with a graph saved beside it that holds the node whose lines hold a finding"):
        with before.each:
            self.report.saved_graph.write_text(_saved(self.top, _node("cl-shelf", "OoadClass", "Shelf", 1, 8), _node("op-stock", "Operation", "stock", 4, 6)).text, encoding="utf-8")

        with it("should put the finding on the innermost node holding its line"):
            expect(_on_nodes(self.findings.violations)[0]).to(equal(("op-stock", "Operation `stock`", 5)))

        with it("should leave a finding no node holds on no node"):
            expect(_on_nodes(self.findings.violations)[1]).to(equal(("", "", 40)))

        with it("should name the practice of the node a finding is on"):
            expect(self.findings.violations[0].practice).to(equal("clean_engineering"))

        with it("should save the findings in the graph beside the report"):
            located = self.findings.violations
            expect(SavedGraph.from_file(self.report.saved_graph).judgment.violations).to(equal(located))

        with it("should keep the graph's own hits"):
            self.findings.violations
            expect([hit.rule for hit in SavedGraph.from_file(self.report.saved_graph).violations()]).to(equal(["limit-function-lines"]))

        with context("that the judge has changed since the findings were saved"):
            with before.each:
                self.findings.violations
                self.report.write(_GRAPH_SECTION + _EDITED_JUDGMENT)

            with it("should read the changed judgment"):
                expect(_on_nodes(JudgedFindings(self.report, self.top, self.top).violations)).to(equal([("cl-shelf", "OoadClass `Shelf`", 2)]))

    # Validate keeps beside its report only the nodes its hits were found on; the whole graph it built for the judge holds the rest.
    with context("with the whole graph validate built for its judge holding a node the graph beside the report does not"):
        with before.each:
            self.report.saved_graph.write_text(_saved(self.top, _node("cl-shelf", "OoadClass", "Shelf", 1, 8)).text, encoding="utf-8")
            self.report.checked_graph.parent.mkdir(parents=True)
            self.report.checked_graph.write_text(_saved(self.top, _node("cl-shelf", "OoadClass", "Shelf", 1, 8), _node("op-stock", "Operation", "stock", 4, 6)).text, encoding="utf-8")

        with it("should put the finding on that node"):
            expect(_on_nodes(self.findings.violations)[0]).to(equal(("op-stock", "Operation `stock`", 5)))

        with it("should save that node beside the report"):
            self.findings.violations
            saved = SavedGraph.from_file(self.report.saved_graph).practices["clean_engineering"]
            expect(sorted(node.node_id for node in saved.nodes)).to(equal(["cl-shelf", "op-stock"]))

    # A validate that checked no graph saves none beside its report, so a judgment of it is on no node.
    with context("with no graph saved beside it"):
        with it("should read each finding on no node"):
            expect(_on_nodes(self.findings.violations)).to(equal([("", "", 5), ("", "", 40)]))

        with it("should save no graph beside the report"):
            self.findings.violations
            expect(self.report.saved_graph.is_file()).to(be_false)

    with context("with no judgment yet"):
        with before.each:
            self.report.write(_GRAPH_SECTION)
            self.report.saved_graph.write_text(_saved(self.top, _node("cl-shelf", "OoadClass", "Shelf", 1, 8)).text, encoding="utf-8")

        with it("should find nothing"):
            expect(self.findings.violations).to(equal([]))

        with it("should leave the graph beside the report as it was"):
            before_text = self.report.saved_graph.read_text(encoding="utf-8")
            self.findings.violations
            expect(self.report.saved_graph.read_text(encoding="utf-8") == before_text).to(be_true)

    # Card d81405192281: every board call asked each ticket's latest report for its findings, and each ask parsed the
    # graph saved beside the report, holding the interpreter while every edit of the cdd server waited.
    with context("that the board asks for them again and again, the graph beside the report unchanged"):
        with before.each:
            self.report.saved_graph.write_text(_saved(self.top, _node("cl-shelf", "OoadClass", "Shelf", 1, 8), _node("op-stock", "Operation", "stock", 4, 6)).text, encoding="utf-8")
            self.first = JudgedFindings(self.report, self.top, self.top).violations
            read = SavedGraph.from_file
            self.reads = []
            with patch("space.session.validation.judged_findings.SavedGraph.from_file", side_effect=lambda path: (self.reads.append(path), read(path))[1]):
                self.asked = [JudgedFindings(self.report, self.top, self.top).violations for _call in range(3)]

        with it("should read the graph beside the report once"):
            expect(self.reads).to(equal([]))

        with it("should answer the same findings each time"):
            expect(self.asked).to(equal([self.first] * 3))

        with it("should read the judgment the judge changed since"):
            self.report.write(_GRAPH_SECTION + _EDITED_JUDGMENT)
            expect(_on_nodes(JudgedFindings(self.report, self.top, self.top).violations)).to(equal([("cl-shelf", "OoadClass `Shelf`", 2)]))
