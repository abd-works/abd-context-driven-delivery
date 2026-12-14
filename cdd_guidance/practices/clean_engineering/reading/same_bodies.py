"""Operations in different files that do the same work: bodies that are the same statements once the names each body
gives its own values are set aside. A copy whose author renamed every local is still the same behaviour written twice,
which an exact match of the text misses."""

from __future__ import annotations

import hashlib
import re
from typing import TYPE_CHECKING

from cdd_guidance.practices.clean_engineering.reading.compared_reads import FactReads
from cdd_guidance.practices.clean_engineering.reading.folder_facts import record_fact
from cdd_guidance.practices.clean_engineering.reading.kept_bodies import source_order
from cdd_guidance.practices.clean_engineering.reading.kept_reads import KeptReads
from cdd_guidance.practices.clean_engineering.reading.operation_facts import file_qualified_name
from cdd_guidance.practices.clean_engineering.measures.read_facts import parameters_of

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

    from cdd_guidance.practices.clean_engineering.reading.kept_bodies import KeptOperations

# The fact each operation of a group keeps: its statements, and every operation of the group, `file: Class.operation`.
SAME_BODY_ELSEWHERE = "same_body_elsewhere"
# A body of one statement is one expression, such as a getter, which reads alike everywhere; it is never compared.
_FEWEST_STATEMENTS_COMPARED = 2
_TOKEN = re.compile(r"[A-Za-z_$][\w$]*|\d+|\S")
_COMMENT_LINE = re.compile(r"^\s*(#|//).*$", re.M)
_DOCSTRING = re.compile(r'"""[\s\S]*?"""|' + r"'''[\s\S]*?'''")
# The names a body gives its own values: an assignment's targets, a loop's, a `with ... as`, an `except ... as`, and a
# script's `const`, `let`, or `var`.
_ASSIGNED = re.compile(r"^\s*([A-Za-z_]\w*(?:\s*,\s*[A-Za-z_]\w*)*)\s*(?::[^=\n]+)?(?:[-+*/%|&]|//)?=(?!=)", re.M)
_LOOPED = re.compile(r"\bfor\s+\(?\s*(?:const|let|var)?\s*([\w\s,]+?)\)?\s+(?:in|of)\b")
_NAMED_AS = re.compile(r"\bas\s+([A-Za-z_]\w*)")
_DECLARED = re.compile(r"\b(?:const|let|var)\s+([A-Za-z_$][\w$]*)")
# The names an object calls itself by, which every method shares.
_OWN_NAMES = frozenset({"self", "cls", "this"})


class SameBodies:
    """The production operations of the graph, grouped by their bodies with each body's own names set aside; each
    operation of a group whose operations sit in more than one file keeps the group (``same_body_elsewhere``). A group
    one of whose operations is already kept as a copy (``duplicate_of``, ``near_copy_of``) is left out, as that copy is
    reported already. The groups are kept from one record to the next (*KeptOperations*), so a refresh reads again only
    the operations it changed and the groups they were and are in."""

    # What it reads of the graph and writes there, so a refresh runs it again only when what it reads changed.
    reads = FactReads((SAME_BODY_ELSEWHERE,), types=frozenset({"Operation"}), facts=frozenset({"body_text", "owner", "duplicate_of", "near_copy_of"}), edges=frozenset({"hasParameter"}), for_rules=True)

    def __init__(self, in_graph: "PracticeNodes", kept: "KeptOperations", whole: bool) -> None:
        self._in_graph = in_graph
        self._kept = kept
        self._whole = whole

    def record(self) -> None:
        taken = self._kept.taken(self._in_graph, self._whole)
        by_shape, statements_of = self._kept.groups("shapes"), self._kept.of_each
        reached = {shape: None for node in taken.gone for shape in by_shape.take_out(node)}
        found: dict[int, tuple["Node", list]] = {id(node): (node, []) for node in taken.now}
        for node in taken.now:
            statements, shape = self._shape_of(node)
            statements_of[id(node)] = statements
            if statements >= _FEWEST_STATEMENTS_COMPARED:
                reached.update(dict.fromkeys(by_shape.put(node, [shape])))
        for shape in reached:
            members = sorted(by_shape.under(shape).values(), key=source_order)
            group = self._group(members, statements_of)
            found.update((id(node), (node, group)) for node in members)
        for node, group in found.values():
            record_fact(node, SAME_BODY_ELSEWHERE, group)
        self._kept.settled()

    def _shape_of(self, operation: "Node") -> tuple[int, str]:
        parameters = tuple(parameter.name for parameter in parameters_of(operation))
        return _KEPT_SHAPES(str(operation.get_fact("body_text") or ""), parameters)

    def _group(self, members: list["Node"], statements_of: dict[int, object]) -> list:
        """What each of members, the operations of one shape in source order, keeps: the statements of the first and the
        name of each; nothing when they are in one file, or one is a copy reported already."""
        if len({member.source.file for member in members}) < 2 or any(self._reported_copy(member) for member in members):
            return []
        return [statements_of[id(members[0])], sorted(file_qualified_name(member) for member in members)]

    def _reported_copy(self, operation: "Node") -> bool:
        """True for an operation already kept as a copy of another, exactly or nearly (``BodyCopies``), which the
        duplication rule reports on its own."""
        return bool(operation.get_fact("duplicate_of") or operation.get_fact("near_copy_of"))


def _shape_of(body: str, parameters: tuple[str, ...]) -> tuple[int, str]:
    """How many statements body holds, its doc comment and comment lines left out, and its shape: its tokens, each of
    its own names, its parameters' and its locals', as one placeholder; a member it reads off another object keeps its
    name, since that is what the body does."""
    code = _COMMENT_LINE.sub("", _DOCSTRING.sub("", body))
    statements = sum(1 for line in code.splitlines() if line.strip())
    own = _own_names(code, parameters)
    tokens = _TOKEN.findall(code)
    shaped = ["_" if token in own and (index == 0 or tokens[index - 1] != ".") else token for index, token in enumerate(tokens)]
    return statements, hashlib.sha1(" ".join(shaped).encode("utf-8")).hexdigest()


def _own_names(code: str, parameters: tuple[str, ...]) -> set[str]:
    """The names code gives its own values, its parameters among them, but the names an object calls itself by."""
    names = set(parameters)
    for pattern in (_ASSIGNED, _LOOPED, _NAMED_AS, _DECLARED):
        for found in pattern.finditer(code):
            names.update(name.strip() for name in found.group(1).split(",") if name.strip())
    return names - _OWN_NAMES


# The statements and shape of each body, kept by its text and its parameters: a refresh groups every body again (#187).
_KEPT_SHAPES: KeptReads[tuple[int, str]] = KeptReads(_shape_of)
