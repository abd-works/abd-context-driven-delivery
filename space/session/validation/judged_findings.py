"""JudgedFindings: the findings a judge fails a validation report's rules with, saved as violations on the nodes they
judge, in the graph validate saved beside the report."""

from __future__ import annotations

import hashlib
from pathlib import Path

from harness.graph.location import Location
from harness.graph.saved_graph import SavedGraph, SavedGraphOutdated, SavedJudgment, SavedNode
from harness.graph.violation import UNKNOWN_LOCATION, FoundBy, FoundOn, Violation
from harness.process.file_swap import FileSwap
from space.session.validation.validation_judgment import JUDGMENT_SECTION, Judgment
from space.session.validation.validation_report import ValidationReport


class JudgedFindings:
    """The findings of one report's judgment, each a violation on the node whose lines hold it, as the graph saved beside
    the report keeps them. The judgment is read once: each finding is put on the innermost node of the report's
    practices whose lines hold its line, found in the whole graph validate built for the judge while it is kept, else in
    the graph beside the report, and saved there with the node; afterwards it is read from there, until the judge changes
    the judgment. A report validate saved no graph beside has its findings on no node, since its validation read none.

    Each node is named from the folder its practice was read from (the workpath, for a practice saved with none), and
    each finding from the project's top, as the judge names it."""

    def __init__(self, report: ValidationReport, top: Path, workpath: Path) -> None:
        self._report = report
        self._top = Path(top).resolve()
        self._workpath = Path(workpath).resolve()

    @property
    def violations(self) -> list[Violation]:
        """Each finding of the judgment, on its node when a node holds its line; none while the report has no judgment.
        What was found is kept for the graph beside the report as it stands and the judgment it was found for
        (*KeptJudgments*), so a board that asks every report on every call parses no saved graph again."""
        made_from = self._made_from
        if not made_from:
            return []
        kept = KEPT_JUDGMENTS.of(self._report.saved_graph, made_from)
        if kept is not None:
            return kept
        beside = self._beside()
        if beside is None:
            return KEPT_JUDGMENTS.keep(self._report.saved_graph, made_from, [self._on(finding, None) for finding in self._findings])
        if beside.judgment.made_from == made_from:
            return KEPT_JUDGMENTS.keep(self._report.saved_graph, made_from, list(beside.judgment.violations))
        nodes = self._nodes(beside)
        located = [(finding, self._holding(finding, nodes)) for finding in self._findings]
        violations = [self._on(finding, held) for finding, held in located]
        judged = [held[1] for _finding, held in located if held is not None]
        self._report.saved_graph.write_text(beside.with_judgment(SavedJudgment(made_from, violations), judged).text, encoding="utf-8")
        return KEPT_JUDGMENTS.keep(self._report.saved_graph, made_from, violations)

    @property
    def _made_from(self) -> str:
        """A digest of the judgment's text, from its first heading on; empty when the report has none."""
        text = self._report.text
        start = JUDGMENT_SECTION.search(text)
        return hashlib.sha256(text[start.start():].encode("utf-8")).hexdigest() if start else ""

    @property
    def _findings(self) -> list[Violation]:
        """Each finding of each rule the judgment fails, named from the project's top: a finding names the judged file by
        its name alone, or no file; one that names another file keeps that file's path."""
        return [self._in_judged_file(judgment.file, judgment.rule, finding) for judgment in Judgment.from_report(self._report.text) for finding in judgment.findings]

    def _in_judged_file(self, judged_file: str, rule: str, finding: Violation) -> Violation:
        named = finding.location
        location = judged_file if named in ("", UNKNOWN_LOCATION) or Path(named).name == Path(judged_file).name else named
        return Violation(FoundBy(rule), finding.message, Location(location.replace("\\", "/"), finding.line))

    def _beside(self) -> SavedGraph | None:
        """The graph saved beside the report; none when validate saved none, or saved it in a shape no longer read."""
        try:
            return SavedGraph.from_file(self._report.saved_graph) if self._report.saved_graph.is_file() else None
        except SavedGraphOutdated:
            return None

    def _nodes(self, beside: SavedGraph) -> list[tuple[str, SavedNode]]:
        """Every node of the report's practices, each with its file named from the project's top: from the whole graph
        built for the judge while it is kept, else from the graph beside the report."""
        whole = self._whole() or beside
        return [
            (self._from_top(practice.root_in(self._workpath), node.file), node)
            for name, practice in whole.practices.items()
            if name in beside.practices
            for node in practice.nodes
            if node.file
        ]

    def _whole(self) -> SavedGraph | None:
        checked = self._report.checked_graph
        try:
            return SavedGraph.from_file(checked) if checked.is_file() else None
        except SavedGraphOutdated:
            return None

    def _from_top(self, root: Path | None, file: str) -> str:
        path = (Path(root or self._workpath) / file).resolve()
        return path.relative_to(self._top).as_posix() if path.is_relative_to(self._top) else path.as_posix()

    def _holding(self, finding: Violation, nodes: list[tuple[str, SavedNode]]) -> tuple[str, SavedNode] | None:
        """The node whose lines hold finding's line, the innermost when several do; none for a finding on no line."""
        line = finding.line
        if line is None:
            return None
        holding = [(file, node) for file, node in nodes if file == finding.location and node.line <= line <= node.end_line]
        return min(holding, key=lambda held: held[1].end_line - held[1].line, default=None)

    def _on(self, finding: Violation, held: tuple[str, SavedNode] | None) -> Violation:
        """finding as a violation of its rule, on held's node when one holds it."""
        if held is None:
            return finding
        node = held[1]
        return Violation(FoundBy(finding.rule, node.practice, FoundOn(node.node_id, f"{node.type} `{node.name}`")), finding.message, Location(finding.location, finding.line))


class KeptJudgments:
    """The judged violations of each report, kept for the version of the graph saved beside it (*FileSwap.version*:
    its identity, last-written time and size) and the digest of the judgment they were found for. Every board call
    asks each ticket's latest report whether its judgment fails, and parsing the saved graph for each held the
    interpreter while every edit and check of the cdd server waited (card d81405192281); now the graph is parsed once
    for each change of it or of the judgment."""

    def __init__(self) -> None:
        # Each saved graph's violations by its path: the graph's version and the judgment's digest they were found for.
        self._kept: dict[Path, tuple[tuple[int, ...], str, list[Violation]]] = {}

    def of(self, saved_graph: Path, made_from: str) -> list[Violation] | None:
        """The violations kept for saved_graph as it stands and the judgment made_from; none when nothing is kept for
        them."""
        kept = self._kept.get(saved_graph)
        if kept is None or kept[1] != made_from or kept[0] != FileSwap(saved_graph).version:
            return None
        return list(kept[2])

    def keep(self, saved_graph: Path, made_from: str, violations: list[Violation]) -> list[Violation]:
        """Keep violations for saved_graph as it stands now and the judgment made_from, and answer them."""
        version = FileSwap(saved_graph).version
        if version is not None:
            self._kept[saved_graph] = (version, made_from, list(violations))
        return violations


# The one keeper of judged violations in this process.
KEPT_JUDGMENTS = KeptJudgments()
