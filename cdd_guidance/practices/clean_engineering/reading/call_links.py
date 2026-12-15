"""The edges one read of the code draws between the members and classes it added: each call and read to the member its
receiver names, and each class to the class it extends or the protocol it satisfies. Each name is resolved by the file
it is written in (*CodeFile*), never to every node of that name."""

from __future__ import annotations

import keyword
import posixpath
import re
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING

from harness.graph.edge import NAMED_ON_FACT
from harness.graph.file_lines import text_at
from harness.graph.schema_conformance import EXEMPT_FACT
from harness.markdown.markdown import MarkdownText

from cdd_guidance.practices.clean_engineering.model.base_class_model import MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.reading.code_file import (
    CREATED_IN_THE_CONSTRUCTOR,
    CREATED_ON_EACH_CALL,
    HELD_AS_A_FIELD,
    LOOKED_UP_BY_NAME,
    REACHED_FACT,
    THROUGH_FACT,
)
from cdd_guidance.practices.clean_engineering.reading.receiver_causes import UNJOINED_CALLS_FACT, UNRESOLVED_CALLS_FACTS
from cdd_guidance.practices.clean_engineering.reading.relinked_files import keep_looked_up_unreached
from cdd_guidance.practices.clean_engineering.measures.read_facts import DESCRIBED_FACT

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

    from cdd_guidance.practices.clean_engineering.reading.code_file import SpanReach
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex, GraphReading

_ABSTRACT_MARK = re.compile(r"@abstractmethod|^\s*(?:public\s+|protected\s+)?abstract\s", re.MULTILINE)
_DOCSTRING = re.compile(r'(?s)\A\s*(?:"""|\'\'\').*?(?:"""|\'\'\')')
_NO_BODY = {"", "...", "pass", "raise NotImplementedError", "raise NotImplementedError()"}
# A call a model document writes under an operation on the caller's own class, `operation(...)`. A call on another
# class links to that class's heading (LINKED_MEMBER); one that names a class in plain words, `Class.operation(...)`,
# says by no link which class it means, and matches neither.
_OWN_CLASS_CALL = re.compile(r"^\s*(?P<member>[A-Za-z_$][\w$]*)\s*\(")
# A member on another class as a model document links it, its arguments written or not: `[Class](model.md#class).member`.
LINKED_MEMBER = re.compile(r"^\s*\[[^\]]*\]\((?P<file>[^)#\s]*)#(?P<anchor>[^)\s]+)\)\.(?P<member>[A-Za-z_$][\w$]*)")
# The files a model document is written in: their operations have no body, only the calls written under them.
_MODEL_DOCUMENT_SUFFIX = ".md"
# An attribute a class's body assigns at its top level: `written = _NoWrittenFiles()`, `foam: str = 'thin'`, `foam: str`.
_CLASS_ATTRIBUTE = re.compile(r"^\s*([A-Za-z_]\w*)\s*(?::[^=\n]*)?(?:=(?!=)|$)")
# The relationships a class has with the class a field of its holds, each its own kind of edge, as the schema names them.
FIELD_RELATIONSHIPS = ("composition", "aggregation", "association")


class ClassLinks:
    """The edges between the classes the graph holds: each class to the class it extends (``baseClass``), and each
    class to each protocol it satisfies (``realizes``). A class a model document describes and code declares is one
    node, so no edge joins a format to another."""

    def __init__(self, reading: "GraphReading") -> None:
        self._reading = reading
        self._graph = reading.graph
        self._in_graph = reading.in_graph
        self._index = reading.code_index

    def link(self) -> None:
        """Join each class to the class it extends, then to each protocol it satisfies. A refresh joins to the class it
        extends only each class of the files it links (``RelinkedFiles``): a class of any other extends what it did, and
        its edge leads to that class read again."""
        classes = list(self._in_graph.nodes("OoadClass"))
        for node in classes:
            if not self._reading.relinked_files.links(node.source.file):
                continue
            for base in node.get_fact("bases") or []:
                extended = self._index.file(node.source.file).class_named(str(base).split("[")[0].split("<")[0].strip())
                if extended is not None and extended is not node:
                    self._graph.edges.relate("baseClass", node, extended)
        self._realize([node for node in classes if not node.has_fact(DESCRIBED_FACT)])

    def _realize(self, coded: "list[Node]") -> None:
        """Join each class to each protocol whose members it declares, every one of two or more, which it satisfies
        without extending it (``realizes``): a call through the protocol reaches the class's operation. A protocol of
        one member is too common a shape to say which classes mean to satisfy it."""
        protocols = [node for node in coded if self._index.is_protocol(node)]
        if not protocols:
            return
        protocol_ids = {id(protocol) for protocol in protocols}
        coded = self._compared(coded, protocols, protocol_ids)
        # Each class's members and fields, its class attributes among them, by the class.
        attributes = self._attributes_of(coded)
        declared: dict[int, set[str]] = {id(node): {*(node.get_fact("held_fields") or {}), *attributes[id(node)][2], *self._member_names(node)} for node in coded}
        # The classes declaring each member a protocol asks for, so each protocol is compared only with those declaring
        # the one fewest declare, not with each of some four thousand classes (card 2f5349326f11).
        declaring: dict[str, list[Node]] = {name: [] for protocol in protocols for name in declared[id(protocol)]}
        asked = declaring.keys()
        for node in coded:
            if id(node) not in protocol_ids:
                for name in declared[id(node)] & asked:
                    declaring[name].append(node)
        for protocol in protocols:
            wanted = declared[id(protocol)]
            if len(wanted) < 2:
                continue
            for node in min((declaring[name] for name in wanted), key=len):
                if wanted <= declared[id(node)]:
                    self._graph.edges.relate("realizes", node, protocol)

    def _compared(self, coded: "list[Node]", protocols: "list[Node]", protocol_ids: set[int]) -> "list[Node]":
        """The classes of coded compared with the protocols: every one on a whole read, and on a refresh that links the
        file of a protocol again; else the protocols and the classes of the files the refresh links, since a class of any
        other file declares what it did and keeps its edges to the protocols, which declare what they did. Comparing
        every class took 0.14 s of the first body changed by hand after a start, for 98 files (card 5dcbb392c0a9)."""
        relinked = self._reading.relinked_files
        if relinked.declarations is None or any(relinked.links(protocol.source.file) for protocol in protocols):
            return coded
        return [node for node in coded if id(node) in protocol_ids or relinked.links(node.source.file)]

    def _member_names(self, node: "Node") -> set[str]:
        """The names of the operations and properties the class declares, the dunder members left out; none for the
        holder of a file's own functions, which no protocol is satisfied by."""
        if node.name == MODULE_FUNCTION_HOLDER:
            return set()
        edges = self._graph.edges
        return {edge.child.name for kind in ("owns", "properties") for edge in edges.from_parent(kind, node) if not edge.child.name.startswith("__")}

    def _attributes_of(self, coded: "list[Node]") -> "dict[int, tuple[Node, str, set[str]]]":
        """The attributes each of coded assigns in its own body (``_class_attributes``), with the class and the text they
        were read from, kept with the reading for the next refresh: a class the refresh did not read again, and no edit
        wrote, is the same node with the same text, so only the others are worked out (card 2f5349326f11); a class no
        longer held is let go of."""
        kept = self._reading.class_attributes
        attributes: dict[int, tuple[Node, str, set[str]]] = {}
        for node in coded:
            held = kept.get(id(node))
            text = node.source.text or ""
            fresh = held is not None and held[0] is node and (held[1] is text or held[1] == text)
            attributes[id(node)] = held if fresh else (node, text, _class_attributes(node))
        self._reading.class_attributes = attributes
        return attributes


def _class_attributes(node: "Node") -> set[str]:
    """The attributes a Python class's own body assigns, with a hint or without one (`written = _NoWrittenFiles()`):
    the names its body's top level assigns."""
    lines = (node.source.text or "").split("\n")[1:]
    indents = [len(line) - len(line.lstrip()) for line in lines if line.strip()]
    if not indents:
        return set()
    top = min(indents)
    found = (_CLASS_ATTRIBUTE.match(line) for line in lines if len(line) - len(line.lstrip()) == top)
    return {match.group(1) for match in found if match is not None and not keyword.iskeyword(match.group(1))}


class FieldLinks:
    """The relationship each class of the code has with the class each of its fields holds, private or public, typed by
    its hint or by what its constructor or initializer assigns it: a part the class builds itself is a composition
    (``composition``), many members it is handed an aggregation (``aggregation``), and one collaborator it is handed an
    association (``association``). The class depends on each, held as a field. A relationship a person wrote on a
    property stands, and a class a model document describes keeps only those. Made after the calls are linked, since
    whether a class builds a part is what its dependency on the part keeps."""

    def __init__(self, reading: "GraphReading") -> None:
        self._reading = reading
        self._graph = reading.graph
        self._in_graph = reading.in_graph
        self._answers = reading.code_index.answers

    def link(self) -> None:
        """Relate each class to the class each of its fields holds: every class on a whole read, and on a refresh the
        classes of the files it links (``RelinkedFiles``), since a class in no such file holds the same classes in its
        fields and its members reach what they reached, so its relationships stay as the graph holds them."""
        relinked = self._reading.relinked_files
        for holder in self._in_graph.nodes("OoadClass"):
            if not holder.has_fact(DESCRIBED_FACT) and relinked.links(holder.source.file):
                for name in holder.get_fact("held_fields") or {}:
                    self._link_field(holder, name)

    def _link_field(self, holder: "Node", name: str) -> None:
        held = self._answers.held_in(holder, name)
        part = held.class_held if held is not None else None
        if part is None or part is holder:
            return
        read = {REACHED_FACT: [HELD_AS_A_FIELD], THROUGH_FACT: [name]}
        self._graph.edges.relate("dependsOn", holder, part, read)
        if not any(self._related(kind, holder, part) for kind in FIELD_RELATIONSHIPS):
            # The relationship keeps that the read found it from the field, as a written one does not, so a refresh
            # makes again only what it read (``ClassNodes.link_types``).
            self._graph.edges.relate(self._kind_of(holder, part, held.is_many), holder, part, read)

    def _related(self, kind: str, holder: "Node", part: "Node") -> bool:
        return any(edge.child is part for edge in self._graph.edges.from_parent(kind, holder))

    def _kind_of(self, holder: "Node", part: "Node", many: bool) -> str:
        """Composition when the holder's own code builds the part, aggregation when it is handed many, else
        association."""
        dependency = next((edge for edge in self._graph.edges.from_parent("dependsOn", holder) if edge.child is part), None)
        reached = set(dependency.facts.get(REACHED_FACT, [])) if dependency is not None else set()
        if reached & {CREATED_ON_EACH_CALL, CREATED_IN_THE_CONSTRUCTOR}:
            return "composition"
        return "aggregation" if many else "association"


class CallLinks:
    """The ``invokes`` edges of the code read: each operation and property to the operations it calls and the
    properties it reads, each found on the class its receiver is: the caller's own class for `self` and `this`, the
    class it extends for `super()`, the type of a field, a parameter, or a local for any other object, and the class
    the file declares or imports for a class named outright. A call on a receiver whose class the code does not say is
    joined to nothing, whatever class declares a member of its name, and counted on its class by why (``unresolved_calls_on_outside_objects``,
    ``unresolved_calls_on_untyped_values``, ``unresolved_calls_otherwise``). Each class depends on each other class its
    members create, call, read, or name as a value (``dependsOn``), and the edge keeps how it reaches that class
    (``reached``) and the members that do (``through``). Each edge keeps the lines of the caller's file that name what
    it reaches (``named_on``). The file the member is written in reads its body (``CodeFile.reach_of``)."""

    def __init__(self, reading: "GraphReading") -> None:
        self._reading = reading
        self._graph = reading.graph
        self._index = reading.code_index

    def link(self) -> "list[Node] | None":
        """Record an ``invokes`` edge from each member to each member it calls, and a ``dependsOn`` edge from its class to
        each other class it reaches, and count on each class, by cause, the calls it could not join: for every member
        the graph holds on a whole read, and on a refresh for the members of the files it relinks (``RelinkedFiles``), every
        other member's edges and counts staying as the graph holds them. Answer, on a refresh, each member linked again
        that now calls other members than it did before, so what is driven through it is followed again; none on a
        whole read, where every member is new. A member read again is weighed against what the member of its identity
        called before the refresh dropped it (``calls_before_refresh``): taken as changed for being a new node, every
        member of a test helper file read again linked every spec that names one again, 1,151 of 1,153 specs for a
        refresh of 50 files (card f872a04f3ef5)."""
        in_graph = self._reading.in_graph
        relinked = self._reading.relinked_files
        classes = [node for node in in_graph.nodes("OoadClass") if relinked.links_calls_of(node)]
        unjoined: dict[int, dict[str, Counter]] = {id(node): {} for node in classes}
        members = [*in_graph.nodes("Operation"), *in_graph.nodes("Property")]
        callers = [member for member in members if relinked.links_calls_of(member)]
        called_before = self._forget_calls_of(callers) if relinked.is_partial else None
        for caller in callers:
            reach = self._index.file(caller.source.file).reach_of(self._index.span_of(caller))
            called = [member for member in dict.fromkeys(reach.members) if member is not caller]
            for member in called:
                self._graph.edges.relate("invokes", caller, member, reach.named_on(member, caller.source.start_line))
            keep_looked_up_unreached(caller, reach.looked_up_unreached(called))
            if not called and self._calls_nothing_by_design(caller):
                caller.set_fact(EXEMPT_FACT, ["invokes"])
            owner = self._index.class_declaring(caller)
            if owner is not None:
                self._depend(owner, caller, reach)
                kept = unjoined.setdefault(id(owner), {})
                for name, counted in reach.unjoined_calls.items():
                    kept.setdefault(name, Counter()).update(counted)
        self._link_model_calls()
        for node in classes:
            node.set_fact(UNJOINED_CALLS_FACT, {name: dict(counted) for name, counted in sorted(unjoined[id(node)].items())})
        self._count_unjoined(classes)
        if called_before is None:
            return None
        read_again = self._reading.calls_before_refresh()
        return [caller for caller in callers if self._called_by(caller) != called_before.get(id(caller), read_again.get(caller.node_id, set()))]

    def _count_unjoined(self, linked: "list[Node]") -> None:
        """Count on each of linked, the classes whose calls the read linked, by cause, the calls it joined to nothing
        that name an operation some class declares; and again on each other class that calls a name the read made the
        first class declare, or took from the last (``ChangedDeclarations.declared_first_or_last``), whose calls stay as
        they were: linking its file again for the count took the whole of opening a folder beside another (card
        300fb6bcbc31)."""
        declarations = self._reading.relinked_files.declarations
        flipped = declarations.declared_first_or_last if declarations is not None else set()
        counted_again = {id(node): node for node in linked}
        if flipped:
            counted_again.update((id(node), node) for node in self._reading.in_graph.nodes("OoadClass") if not flipped.isdisjoint(node.data.get(UNJOINED_CALLS_FACT) or ()))
        is_declared: dict[str, bool] = {}
        for node in counted_again.values():
            counted: Counter = Counter()
            for name, causes in (node.data.get(UNJOINED_CALLS_FACT) or {}).items():
                if name not in is_declared:
                    is_declared[name] = self._index.is_operation_of_a_class(name)
                if is_declared[name]:
                    counted.update(causes)
            for cause, fact in UNRESOLVED_CALLS_FACTS.items():
                node.set_fact(fact, counted[cause])

    def _forget_calls_of(self, callers: list["Node"]) -> dict[int, set[str]]:
        """Drop the ``invokes`` edges each of callers recorded, which only this linking records from a member, so a
        member a refresh links again calls only what it reaches now. Answer the node ids of what each called, by the
        caller's id."""
        index = self._reading.in_graph.edge_index
        # Found from each caller, not by reading every edge of the practice, which took a tenth of a second of a refresh
        # of one file (card 2f5349326f11).
        unique = {id(caller): caller for caller in callers}.values()
        dropped = index.drop_edges([edge for caller in unique for edge in index.from_parent("invokes", caller)])
        called: dict[int, set[str]] = {}
        for edge in dropped:
            called.setdefault(id(edge.parent), set()).add(edge.child.node_id)
        return called

    def _called_by(self, caller: "Node") -> set[str]:
        """The members caller calls, by their node ids, which a member read again keeps."""
        return {edge.child.node_id for edge in self._graph.edges.from_parent("invokes", caller)}

    def _link_model_calls(self) -> None:
        """Record an ``invokes`` edge from each operation a model document describes to each operation a call written
        under it names: on the class whose heading the call links to, else on the caller's own class; and a ``dependsOn``
        edge from the caller's class to each other class a call links to. A model with no code behind it has no body to
        read, so the calls it writes are the only way to tell which classes it uses."""
        headings = ModelHeadings(self._reading)
        for caller in self._reading.in_graph.nodes("Operation"):
            if caller.source.file.endswith(_MODEL_DOCUMENT_SUFFIX):
                for callee in getattr(caller, "callees", []):
                    self._link_model_call(caller, callee, headings)

    def _link_model_call(self, caller: "Node", callee: str, headings: "ModelHeadings") -> None:
        """Join one call written under caller, `[Class](model.md#class).operation`, with or without its arguments, or
        `operation(...)`, to the operation of that name its class owns."""
        written = LINKED_MEMBER.match(callee) or _OWN_CLASS_CALL.match(callee)
        own_class = self._graph.edges.direct_parent(caller)
        if written is None or own_class is None:
            return
        anchor = written.groupdict().get("anchor")
        owner = headings.class_at(caller.source.file, written.group("file"), anchor) if anchor else own_class
        if owner is None:
            return
        for edge in self._graph.edges.from_parent("owns", owner):
            if edge.child.type == "Operation" and edge.child.name == written.group("member") and edge.child is not caller:
                self._graph.edges.relate("invokes", caller, edge.child)
        if owner is not own_class:
            self._graph.edges.relate("dependsOn", own_class, owner, {REACHED_FACT: [LOOKED_UP_BY_NAME], THROUGH_FACT: [caller.name]})

    def _depend(self, owner: "Node", caller: "Node", reach: "SpanReach") -> None:
        """Record that owner depends on each other class caller reaches, with how it reaches it, through caller, and on
        the lines caller names it and the lines of its file's imports that bring it in."""
        file = self._index.file(caller.source.file)
        for other, how in reach.classes:
            if other is not owner:
                named = reach.class_named_on(other, caller.source.start_line).get(NAMED_ON_FACT, [])
                imported = file.import_named_on(other).get(NAMED_ON_FACT, [])
                lines = {NAMED_ON_FACT: [*imported, *named]} if imported or named else {}
                self._graph.edges.relate("dependsOn", owner, other, {REACHED_FACT: [how], THROUGH_FACT: [caller.name], **lines})

    def _calls_nothing_by_design(self, caller: "Node") -> bool:
        """Whether caller is a member that has nothing to call: an abstract one, whose subclasses do the work, or one
        that takes nothing and answers a value, which is a property in all but name."""
        return self._is_abstract(caller) or not self._graph.edges.from_parent("hasParameter", caller)

    def _is_abstract(self, caller: "Node") -> bool:
        """An abstract member: marked so (`@abstractmethod`, `abstract`), or with no body but `...`, `pass`, or a raise of
        NotImplementedError under its signature and docstring."""
        text = caller.source.text if caller.source.file else ""
        if _ABSTRACT_MARK.search(text) or self._declared_without_body(text):
            return True
        return _DOCSTRING.sub("", self._python_body(text)).strip() in _NO_BODY

    def _declared_without_body(self, text: str) -> bool:
        """A C-family member with no body: its signature ends in `;` and no brace opens a body (an interface's method,
        `draw(scale: number): void;`)."""
        code = text.strip()
        return bool(code) and "{" not in code and code.endswith(";")

    def _python_body(self, text: str) -> str:
        """What follows a Python member's signature, the line that ends its `def` with a colon; none for other code."""
        lines = text.splitlines()
        if not any(line.lstrip().startswith(("def ", "async def ")) for line in lines[:4]):
            return ""
        end = next((index for index, line in enumerate(lines) if line.rstrip().endswith(":")), len(lines))
        return "\n".join(lines[end + 1:])


class ModelHeadings:
    """The classes the model documents describe, found by the links a call writes to their headings: the document the
    link names, from the caller's own document, and the class whose card sits at the heading of the link's anchor."""

    def __init__(self, reading: "GraphReading") -> None:
        self._root = Path(reading.in_graph.source_root)
        self._classes = list(reading.in_graph.nodes("OoadClass"))
        self._texts: dict[str, MarkdownText | None] = {}
        self._written_at: dict[tuple[str, int], "Node"] | None = None

    def class_at(self, written_in: str, file: str, anchor: str) -> "Node | None":
        """The class whose card sits at the heading anchor names in file, a path from written_in, the document the link
        is written in, or in written_in when file is empty; none when no heading has the anchor or no class is written
        there."""
        document = posixpath.normpath(posixpath.join(posixpath.dirname(written_in), file)) if file else written_in
        text = self._text(document)
        lines = text.anchored_lines(anchor) if text is not None else None
        if lines is None:
            return None
        return self._classes_by_place().get((document, lines[0]))

    def _classes_by_place(self) -> dict[tuple[str, int], "Node"]:
        """Each class by each file and line it is written at, the first class of the graph's order for a place two
        name, worked out once for the check. Walking every class's places for each linked call took 1.2 s of a 4.4 s
        refresh of one file in a graph of 1,685 classes (#242), since each place asks the format of the class's file."""
        if self._written_at is None:
            self._written_at = {}
            for node in self._classes:
                for place in self._places_of(node):
                    self._written_at.setdefault(place, node)
        return self._written_at

    def _places_of(self, node: "Node") -> list[tuple[str, int]]:
        """Each file and line node is written at: its own file's first, then each other format's, as ``Node.places``
        lists them, without working out its own file's format, which a class written in one file alone never needs."""
        if node.source is None:
            return [(place.file, place.line) for place in node.places.values()]
        return [(node.source.file, node.source.start_line), *((place.file, place.line) for place in node.other_places)]

    def _text(self, document: str) -> "MarkdownText | None":
        """The model document at document, from the practice's root, read once; none when it is not there."""
        if document not in self._texts:
            path = self._root / document
            self._texts[document] = MarkdownText(text_at(path)) if path.is_file() else None
        return self._texts[document]
