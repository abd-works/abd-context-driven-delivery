"""NamesInPlace and CodeNamesInPlace. A class's new name kept in place of its old one in each fact of the knowledge
graph's nodes that names it, as a read of the lines a rename wrote now gives them, so a rename answers without the
graph reading again the files it wrote: a read of a class's code file and of the specs naming it took 1.1 to 1.6 s of a
class's rename, where its budget is 1 s (card 70f94bcaf3b0)."""

from __future__ import annotations

import ast
import re
from typing import TYPE_CHECKING, Iterable

from cdd_guidance.practices.clean_engineering.model.source_facts import BodyFingerprint
from cdd_guidance.practices.clean_engineering.reading.folder_facts import folders_of
from cdd_guidance.practices.source_code.code_body import CodeBody

if TYPE_CHECKING:
    from pathlib import Path

    from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences
    from harness.graph.graph import Node

# The facts of a class or a member that write a class's name as its card does.
_NAMING_FACTS = ("bases", "value_type", "return_type", "type_hint", "callees", "card_line", "held_fields")
# The facts a read of code gives a node of a file by the classes the file's names lead to, wherever in the file a line
# names them: the calls of a class's operations, the classes its code reaches, the calls a spec or an operation makes
# that reach nothing, and a spec's imports.
_RESOLVED_FACTS = ("operation_shapes", "dependencies_to_own", "looked_up_unreached", "imported_classes")
# The facts a folder keeps of each file's imports, by the file.
_IMPORTS_BY_FILE = ("imported_folders_by_file",)
# The classes a module shows other modules, each by its file and its name, `shop/ledger.py:Ledger`.
_PUBLIC_CLASSES = "public_classes"
# The classes a file declares, which each class of the file keeps.
_PEER_NAMES = "peer_names"
_MEMBER_KINDS = ("Property", "Operation")
# The texts in quotes a parameter or a field is given by default, in `+ made(name: str = "Job"): None`; a type may be in
# quotes too.
_TEXT = r"""(?:"[^"]*"|'[^']*')"""
# Where a link leads, `(../shop/.context/shop-model.md#ledger)`.
_TARGET = re.compile(r"(?<=\])\([^)\s]*\)")
_GIVEN = re.compile(rf"=(?![=>])\s*[\w.]*[(\[{{]*\s*(?P<texts>{_TEXT}(?:\s*,\s*{_TEXT})*)")


def word(name: str) -> re.Pattern[str]:
    """name written as a word of its own."""
    return re.compile(rf"(?<![\w$]){re.escape(name)}(?![\w$])")


def renamed(text: str, old: str, new: str, kept: "Iterable[tuple[int, int]]" = ()) -> str:
    """text, a line of a card or a fact of one, with new in place of old wherever it names the class: not in a text a
    parameter or a field is given by default, `"Job"`, which is no class, nor in the file or heading a link leads to,
    nor between the starts and ends of kept. A type may be written in quotes."""
    if old not in text:
        # Most facts a rename looks through do not name the class: 5,900 of them in the rename of the class with the
        # most arrows (card 80a52d31028f).
        return text
    left = [*kept, *(found.span("texts") for found in _GIVEN.finditer(text)), *(found.span() for found in _TARGET.finditer(text))]
    return word(old).sub(lambda found: found.group() if any(start <= found.start() < end for start, end in left) else new, text)


class NamesInPlace:
    """The facts of the graph's nodes that name a class called old, kept naming it new, as a rename of the class leaves
    the lines they were read from."""

    def __init__(self, old: str, new: str) -> None:
        self.old = old
        self.new = new

    def node_taken(self, node: "Node", facts: tuple[str, ...] = _NAMING_FACTS) -> None:
        """Keep new in place of old in each of facts node holds. A fact its node works out from others, as an
        operation's line on its card from its parameters, follows them."""
        for fact in facts:
            worked_out = isinstance(declared := getattr(type(node), fact, None), property) and declared.fset is None
            if not worked_out and node.has_fact(fact) and (now := self.renamed_in(node.get_fact(fact))) != node.get_fact(fact):
                node.keep_fact(fact, now)
        self._written_type_taken(node)

    def _written_type_taken(self, node: "Node") -> None:
        """Keep new in place of old in the type a node writes after its name, which a property answers as its value's
        type and writes on its line, and which no fact of a property saves: a property no code declares, read from its
        card alone, would else be typed by the class's old name until its card is read again."""
        written = getattr(node, "type_hint", None)
        if "type_hint" in node.graph_facts or not isinstance(written, str) or (now := renamed(written, self.old, self.new)) == written:
            return
        node.graph.build.setting_fact(node, "value_type", written, now)
        node.practice.reading.in_graph.touched.note(node)
        node.type_hint = now

    def owner_taken(self, member: "Node") -> None:
        """Keep new as the class that declares member, a member of the class renamed that no class of the graph holds,
        such as one only the class's card lists."""
        if getattr(member, "owner", None) != self.old or not hasattr(member, "owner_renamed"):
            return
        member.graph.build.setting_fact(member, "owner", self.old, self.new)
        member.practice.reading.in_graph.touched.note(member)
        member.owner_renamed(self.old, self.new)

    def renamed_in(self, value: object) -> object:
        """value, the text a fact holds, or a list or a dict of them, with new in place of old."""
        if isinstance(value, str):
            return renamed(value, self.old, self.new)
        if isinstance(value, (list, tuple)):
            return type(value)(self.renamed_in(each) for each in value)
        return {key: self.renamed_in(each) for key, each in value.items()} if isinstance(value, dict) else value


class CodeNamesInPlace:
    """The nodes of each code file a class's rename wrote, of every practice, holding the class's new name where a read
    of the file now gives it: each node a line written is in, with its body as the file now writes it, and the imports
    the file's folder keeps; and the classes of the file that declares it, which keep the names of their file's classes.
    changed is each line written, by the file's path from the project and the line's number, as it was and as it is."""

    def __init__(self, references: "ClassReferences", names: NamesInPlace, changed: dict[str, dict[int, tuple[str, str]]]) -> None:
        self._references = references
        self._names = names
        self._changed = changed

    def taken(self, declared: "Node") -> None:
        """Have the graph hold the new name in each fact of the code that names declared, the class renamed."""
        for relative, lines in self._changed.items():
            for node in self._references.nodes_of(relative):
                self._names.node_taken(node, _RESOLVED_FACTS)
                written = self._written_in(node, lines)
                if written:
                    self._node_taken(node, relative, [lines[at] for at in written])
            self._references.imports_written(relative)
            self._imports_taken(relative)
        for place in self._references.code_places.values():
            for node in self._references.nodes_of(place.file):
                if node.has_fact(_PEER_NAMES):
                    self._names.node_taken(node, (_PEER_NAMES,))
            self._public_class_taken(place.file)
        for member in (edge.child for edge in self._references.edges_from(declared) if edge.child.type in _MEMBER_KINDS):
            self._names.owner_taken(member)
        self._own_card_taken(declared)

    def _own_card_taken(self, declared: "Node") -> None:
        """Keep the fingerprint of each operation of declared's own card that spans its heading, which a read of the
        card gives from the lines it spans, the heading now naming the class new."""
        card = declared.places.get("markdown")
        if card is None:
            return
        for node in self._references.nodes_of(card.file):
            if node.type == "Operation" and node.source.start_line <= card.line <= (node.source.end_line or node.source.start_line):
                self._fingerprint_taken(node, card.file, "")

    def _written_in(self, node: "Node", lines: dict[int, tuple[str, str]]) -> list[int]:
        """The lines written that node spans; for a property, those its class spans, since a field a constructor assigns
        is typed by the parameter it is assigned from."""
        spanning = node.practice.reading.in_graph.edge_index.direct_parent(node) if node.type == "Property" else node
        source = spanning.source if spanning is not None and spanning.source is not None else node.source
        return sorted(at for at in lines if source.start_line <= at <= (source.end_line or source.start_line))

    def _node_taken(self, node: "Node", relative: str, written: list[tuple[str, str]]) -> None:
        self._names.node_taken(node)
        if node.type == "Operation" and not getattr(node, "body", CodeBody()).is_empty:
            self._body_taken(node, relative, written)

    def _body_taken(self, operation: "Node", relative: str, written: list[tuple[str, str]]) -> None:
        """Keep the operation's body as the lines written now write it, and its fingerprint as a read of them gives it:
        of its statements, else of every line it spans (``OperationSourceFacts``)."""
        text = operation.body.text
        for was, now in written:
            text = text.replace(was.strip(), now.strip())
        operation.graph.build.setting_fact(operation, "body_text", operation.body.text, text)
        operation.body = CodeBody(text, operation.body.language)
        self._fingerprint_taken(operation, relative, text)

    def _fingerprint_taken(self, operation: "Node", relative: str, body: str) -> None:
        """Keep the operation's fingerprint as a read of the lines of relative it spans gives it: of its body's
        statements, else of every line it spans (``OperationSourceFacts``)."""
        lines = [line.rstrip("\r\n") for line in self._references.lines_now(self._references.file_at(relative))]
        start, end = operation.source.start_line, operation.source.end_line or operation.source.start_line
        span = lines[start - 1 : end]
        statements = _statements_of(span) if body and relative.endswith(".py") else body
        operation.keep_fact("body_fingerprint", BodyFingerprint(statements).of_body() or BodyFingerprint("\n".join(span)).of_span())

    def _imports_taken(self, relative: str) -> None:
        """Keep the new name in what each folder keeps of the file's imports."""
        for folder in self._folders:
            for fact in _IMPORTS_BY_FILE:
                kept = folder.get_fact(fact) if folder.has_fact(fact) else {}
                if relative in kept and (now := self._names.renamed_in(kept[relative])) != kept[relative]:
                    folder.set_fact(fact, {**kept, relative: now})

    def _public_class_taken(self, file: str) -> None:
        """Keep the class among those its module shows other modules by its new name."""
        was, now = f"{file}:{self._names.old}", f"{file}:{self._names.new}"
        for folder in self._folders:
            public = folder.get_fact(_PUBLIC_CLASSES) if folder.has_fact(_PUBLIC_CLASSES) else {}
            if was in public:
                folder.set_fact(_PUBLIC_CLASSES, dict(sorted((now if key == was else key, value) for key, value in public.items())))

    @property
    def _folders(self) -> "list[Node]":
        practice = self._references.clean_engineering
        return folders_of(practice.reading.in_graph) if practice is not None else []


def _statements_of(span: list[str]) -> str:
    """The statements of the body of the function span declares, as a read of Python gives them for its fingerprint."""
    source = "\n".join(span)
    indented = span[0][: len(span[0]) - len(span[0].lstrip())] if span else ""
    tree = ast.parse(f"if True:\n{source}" if indented else source)
    function = tree.body[0].body[0] if indented else tree.body[0]
    return "\n".join(ast.unparse(statement) for statement in function.body)
