"""BDD spec for harness/graph/violation: where a broken rule is marked in its file."""

import shutil
from pathlib import Path
from types import SimpleNamespace

from expects import equal, expect
from mamba import after, before, context, description, it

from harness.graph.file_lines import BuildReads, FileLines
from harness.graph.graph import Source
from harness.graph.location import Location
from harness.graph.violation import Finding, FoundBy, NodeViolation, Violation
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _rule_on_class_at(start_line: int, end_line: int) -> SimpleNamespace:
    """A rule of a class node in order.py, which a found violation is marked against."""
    node = SimpleNamespace(source=SimpleNamespace(file="src/order.py", start_line=start_line, end_line=end_line))
    return SimpleNamespace(node=node)


# A viewer highlights a violation's lines, so they must be where the rule found the problem.
with description("a broken rule found on a class"):
    with before.each:
        self.found_by = _rule_on_class_at(129, 149)

    with context("that names no lines of its own"):
        with it("should be marked on the class's lines"):
            violation = NodeViolation.at_node(self.found_by, Finding(self.found_by.node, "Class 'Order' has two jobs."))
            expect([violation.line, violation.end_line]).to(equal([129, 149]))

    # prefer-class-operations finds a module helper on the class that uses it; the helper is what moves.
    with context("that names the line of a module helper the class alone uses"):
        with it("should be marked on the helper's line"):
            violation = NodeViolation.at_node(self.found_by, Finding(self.found_by.node, "Module function '_total' (line 115) is only used from 'Order'.", (115, 115)))
            expect([violation.line, violation.end_line]).to(equal([115, 115]))


def _order_file(folder: Path, first_line: str) -> Path:
    """src/order.py under folder, ten numbered lines, the first of them first_line."""
    path = folder / "src" / "order.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join([first_line, *(f"line {number}" for number in range(2, 11))]) + "\n", encoding="utf-8")
    return path


# A board quotes the lines around a violation from the node's Source, so it shows what the graph read, not a second
# read of the file that may have changed since.
with description("a violation quoted from its node's source"):
    with before.each:
        self.folder = Path(SPEC_FOLDERS.made())
        self.violation = Violation(FoundBy("one-job"), "Class 'Order' has two jobs.", Location("src/order.py", 5, 5))

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with context("in a file the graph build read"):
        with it("should quote the lines the build read, though the file changed since"):
            path = _order_file(self.folder, "line 1")
            with BuildReads():
                FileLines(path).lines
                path.write_text("changed\n" * 10, encoding="utf-8")
                quoted = self.violation.quoted_from("src/order.py", Source.from_root(str(self.folder), Location("src/order.py", 5, 5)))
                lines = quoted.source
            expect([(line.number, line.text) for line in lines]).to(equal([(number, f"line {number}") for number in range(3, 10)]))

    # A board counts every ticket's violations on each read; quoting them all read each file they name, so the lines
    # are read only once a view asks for them, as a report shown to a person does (card aa732a1b70ec).
    with context("whose lines no view has asked for yet"):
        with it("should read no line of its file"):
            quoted = self.violation.quoted_from("src/order.py", Source.from_root(str(self.folder), Location("src/order.py", 5, 5)))
            _order_file(self.folder, "written after the quote")
            expect([line.text for line in quoted.source][:1]).to(equal(["line 3"]))

        with it("should keep the lines it read the first time a view asked"):
            path = _order_file(self.folder, "line 1")
            quoted = self.violation.quoted_from("src/order.py", Source.from_root(str(self.folder), Location("src/order.py", 5, 5)))
            quoted.source
            path.write_text("changed\n" * 10, encoding="utf-8")
            expect([line.text for line in quoted.source][:1]).to(equal(["line 3"]))

    with context("in a file not there"):
        with it("should quote no lines"):
            quoted = self.violation.quoted_from("src/order.py", Source.from_root(str(self.folder), Location("src/order.py", 5, 5)))
            expect(quoted.source).to(equal([]))
