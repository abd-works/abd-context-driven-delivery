"""The facts each operation keeps about the other operations and classes of the graph: the operation whose body it
copies, exactly or nearly, and whether the failure it raises without a message writes its own."""

from __future__ import annotations

import ast
import textwrap
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.reading.compared_reads import FactReads
from cdd_guidance.practices.clean_engineering.model.base_class_model import MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.reading.folder_facts import record_fact
from cdd_guidance.practices.clean_engineering.reading.kept_bodies import source_order
from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptReads
from cdd_guidance.practices.clean_engineering.reading.near_copies import MIN_LINES, NearCopies

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

    from cdd_guidance.practices.clean_engineering.reading.kept_bodies import Groups, KeptOperations, TakenOperations
    from cdd_guidance.practices.clean_engineering.reading.production_classes import ProductionClasses

# A share is kept as a whole percentage.
_PERCENT = 100


def qualified_name(operation: "Node") -> str:
    """How a fact across files names an operation: `Class.operation`, or the function's name alone for a function a
    file declares outside any class."""
    owner = str(operation.get_fact("owner") or "")
    return operation.name if not owner or owner == MODULE_FUNCTION_HOLDER else f"{owner}.{operation.name}"


def file_qualified_name(operation: "Node") -> str:
    """How a fact across files names an operation with its file, `shop/cart.py: Cart.total`, so two classes of one name
    in different files stay apart."""
    return f"{operation.source.file}: {qualified_name(operation)}"


class BodyCopies:
    """Production operations whose bodies are the same as one read before them (``duplicate_of``: that operation's
    name), or nearly the same (``near_copy_of``: its name, its file, and the percentage of their code they share). A copy
    with a renamed variable or one changed line is still a second place the same fix has to go. Each body is reported
    once: a near copy is looked for only among the operations no exact copy names. What it read is kept from one record to
    the next (*KeptOperations*), so a refresh compares again only the bodies it changed with the others."""

    # What it reads of the graph and writes there, so a refresh runs it again only when what it reads changed.
    reads = FactReads(("duplicate_of", "near_copy_of"), types=frozenset({"Operation"}), facts=frozenset({"body_fingerprint", "body_text", "line_count"}), for_rules=True)

    def __init__(self, in_graph: "PracticeNodes", kept: "KeptOperations", whole: bool) -> None:
        self._in_graph = in_graph
        self._kept = kept
        self._whole = whole

    def record(self) -> None:
        taken = self._kept.taken(self._in_graph, self._whole)
        exact = self._exact_copies(taken)
        for node, original in exact.copied:
            record_fact(node, "duplicate_of", original)
            record_fact(node, "near_copy_of", [])
        for node in [*taken.now, *exact.entering]:
            if not exact.holds(node):
                record_fact(node, "duplicate_of", "")
        near = NearCopies(self._kept)
        for node in near.changed(exact.leaving, exact.entering, taken.is_whole):
            found = near.original_of(node)
            record_fact(node, "near_copy_of", [found[0].name, found[0].source.file, round(_PERCENT * found[1])] if found else [])
        self._kept.settled()

    def _exact_copies(self, taken: "TakenOperations") -> "ExactCopies":
        """The exact copies among the operations that share a fingerprint with one taken. Whether a body only configures
        its class is asked only of a body whose fingerprint another long enough body shares: a body no other shares is no
        copy and is copied by none, and parsing every body to ask it took half a second of the first refresh after a
        start (card 2f5349326f11)."""
        by_fingerprint = self._kept.groups("fingerprints")
        exact = ExactCopies(self._kept.groups("exact copies"), taken)
        reached = {fingerprint: None for node in taken.gone for fingerprint in by_fingerprint.take_out(node)}
        for node in taken.now:
            if self._long_enough(node):
                reached.update(dict.fromkeys(by_fingerprint.put(node, [str(node.get_fact("body_fingerprint"))])))
        for fingerprint in reached:
            members = list(by_fingerprint.under(fingerprint).values())
            compared = sorted((node for node in members if not self._configures_only(node)), key=source_order) if len(members) > 1 else members
            exact.found(fingerprint, members, compared)
        return exact

    def _long_enough(self, operation: "Node") -> bool:
        """An operation whose body is long enough to copy."""
        return bool(operation.get_fact("body_fingerprint", "")) and operation.get_fact("line_count", 0) >= MIN_LINES

    def _configures_only(self, operation: "Node") -> bool:
        """True for a body that is one call given only literal values, such as a pattern's
        `super().__init__(format="typescript", default_workspace_folder="harness")`: each class's own configuration,
        not logic one function could hold."""
        return _KEPT_CONFIGURATIONS(str(operation.get_fact("body_text") or ""))


class ExactCopies:
    """The operations whose bodies are the same as one before them, as a record of *BodyCopies* finds them: each copy of
    a fingerprint it looked at again with the name of the operation it copies (``copied``), and the operations that leave
    and enter the comparison of near copies, which takes none an exact copy names."""

    def __init__(self, copies: "Groups", taken: "TakenOperations") -> None:
        self._copies = copies
        self._entering = {id(node): node for node in taken.now}
        self.copied: list[tuple["Node", str]] = []
        self.leaving = [node for node in taken.gone if not copies.take_out(node)]

    @property
    def entering(self) -> list["Node"]:
        return list(self._entering.values())

    def holds(self, node: "Node") -> bool:
        return bool(self._copies.keys_of(node))

    def found(self, fingerprint: str, members: list["Node"], compared: list["Node"]) -> None:
        """Keep that of members, the operations of one fingerprint, those compared, in source order, copy the first."""
        copying = {id(node) for node in compared[1:]}
        for node in members:
            was_copy = bool(self._copies.take_out(node))
            if id(node) not in copying:
                if was_copy:
                    self._entering[id(node)] = node
                continue
            self._copies.put(node, [fingerprint])
            self.copied.append((node, compared[0].name))
            if self._entering.pop(id(node), None) is None and not was_copy:
                self.leaving.append(node)


def _configures_only(body: str) -> bool:
    """True for a body that is one call given only literal values."""
    call = _sole_call(body)
    return call is not None and all(isinstance(value, ast.Constant) for value in [*call.args, *(keyword.value for keyword in call.keywords)])


def _sole_call(body: str) -> ast.Call | None:
    """The call a Python body makes as its one statement, its docstring aside; none for any other body."""
    try:
        statements = ast.parse(textwrap.dedent(body)).body
    except SyntaxError:
        return None
    code = [item for item in statements if not (isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant))]
    sole = code[0] if len(code) == 1 else None
    return sole.value if isinstance(sole, ast.Expr) and isinstance(sole.value, ast.Call) else None


# Whether each body only configures its class, kept by its text: a refresh compares every body again, and parsed each to
# tell (#187).
_KEPT_CONFIGURATIONS: KeptReads[bool] = KeptReads(_configures_only)


class FailureMessages:
    """Whether the failure each operation raises without a message writes its own (``exception_gives_own_message``): a
    failure the program declares whose constructor hands its base the message carries that context however it is
    raised."""

    # What it reads of the graph and writes there, so a refresh runs it again only when what it reads changed.
    reads = FactReads(("exception_gives_own_message",), types=frozenset({"Operation"}), facts=frozenset({"body_text", "exception_without_message"}), with_classes=True)

    def __init__(self, in_graph: "PracticeNodes", classes: "ProductionClasses") -> None:
        self._in_graph = in_graph
        self._classes = classes

    def record(self) -> None:
        for operation in self._in_graph.nodes("Operation"):
            exception = operation.get_fact("exception_without_message", "")
            record_fact(operation, "exception_gives_own_message", bool(exception) and self._classes.gives_own_message(exception))
