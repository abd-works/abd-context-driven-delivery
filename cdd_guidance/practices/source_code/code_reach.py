"""The ways a project reaches code other than by a call or an import, which the project names in its
``.context/config.json`` under ``code_reach``, and the operations and classes they reach in its graph. Every rule that
asks whether code is used reads this one list: a test coverage rule counts what a way reaches as reached, and an unused
code rule counts it as used. A project that names none reaches code only by calls and imports."""
from __future__ import annotations

import os
import re
import stat
import weakref
from collections import OrderedDict
from fnmatch import fnmatch
from pathlib import Path
from typing import TYPE_CHECKING, Any, Iterable

from harness.graph.file_lines import text_at
from harness.graph.graph import Graph, Node
from harness.graph.kept_scans import KeptScans
from harness.installation.context_config import ContextConfig
from harness.process.texts_waiting import mark_waiting

if TYPE_CHECKING:
    from harness.graph.graph import PracticeNodes

# The section of ``.context/config.json`` that names the ways the project reaches code.
CODE_REACH_SECTION = "code_reach"
_DECORATOR = re.compile(r"^\s*@([\w.]+)")
_NAME = re.compile(r"\b[A-Za-z_]\w*\b")
# The code files a registry call is looked for in.
_CODE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".mjs"}
# An entry point names an operation as ``file:operation``, the file a pattern such as ``*.py``.
_ENTRY_POINT_SEPARATOR = ":"
# How many code files the files kept for a graph hold at most: more than the code files of a large repository, so a
# refresh reads none again that did not change, with a bound for a graph that reads files without end.
KEPT_FILES = 1 << 15
# A call an instruction file names: ``receiver.operation(``, or ``Class.operation`` written without its arguments.
_INSTRUCTED_CALL = re.compile(r"\b([A-Za-z_]\w*)\.([A-Za-z_]\w*)\s*\(|\b([A-Z]\w*)\.([A-Za-z_]\w*)\b")
_WORD_START = re.compile(r"(?<!^)(?=[A-Z])")


def _base_and_members(entry: str) -> tuple[str, frozenset[str]]:
    """A scanned base as the config writes it, ``Base`` or ``Base: member, member``, as the base and its members."""
    base, _, members = entry.partition(":")
    return base.strip(), frozenset(member.strip() for member in members.split(",") if member.strip())


class WaysCodeIsReached:
    """The ways one project reaches code besides calls and imports, as its config names them:
    - publishing_decorators: a decorator or annotation that publishes the operation or class it marks for a framework
      to call by name, such as a tool, a command, or a route. One that joins the class it marks with a framework base
      at run time names after a colon the members the framework calls on that class (``agent_toolset: for_call``),
      which the class or a base of it may declare;
    - registries: a call that registers the classes it lists with a registry or plugin list, such as
      ``CATALOGUE.register``; the framework calls each override such a class makes of its bases;
    - scanned_bases: a base class a framework finds its subclasses by, scanning folders or by reflection, or calls them
      through; it calls each override a subclass makes of it. A base from outside the code read, such as a library's,
      names after a colon the members the framework calls on it (``Component: render, componentDidCatch``), since
      the read holds no members of its own for it;
    - entry_points: an operation the project's configuration or runtime starts, as ``file:operation``;
    - naming_conventions: a pattern of names a framework finds operations and classes by;
    - generated_adapters: the files whose public classes and operations generated code calls, as patterns;
    - instruction_files: the files, as patterns, that tell an agent which operations to call, such as a practice's
      recipes; an operation one of them names as a call (``version.publish_at(url)``, ``CanvasVersion.release``),
      on its class, an instance named after the class, or its module, is reached."""

    def __init__(self, section: dict[str, Any] | None = None) -> None:
        section = section or {}
        # The section as the config writes it, which two sets of ways are compared by.
        self.section = section
        self.decorator_members: dict[str, frozenset[str]] = dict(_base_and_members(str(entry)) for entry in section.get("publishing_decorators") or [])
        self.publishing_decorators = frozenset(self.decorator_members)
        self.registries = list(section.get("registries") or [])
        self.scanned_bases: dict[str, frozenset[str]] = dict(_base_and_members(str(entry)) for entry in section.get("scanned_bases") or [])
        self.entry_points = [str(entry).rsplit(_ENTRY_POINT_SEPARATOR, 1) for entry in section.get("entry_points") or [] if _ENTRY_POINT_SEPARATOR in str(entry)]
        self.naming_conventions = [re.compile(pattern) for pattern in section.get("naming_conventions") or []]
        self.generated_adapters = list(section.get("generated_adapters") or [])
        self.instruction_files = list(section.get("instruction_files") or [])
        # Whether each file's name, or each file with a member's name, matches a pattern, worked out once for each: a
        # check of the whole code asks it of each of tens of thousands of members (card 2f5349326f11).
        self._entry_points_of: dict[str, frozenset[str]] = {}
        self._generated: dict[str, bool] = {}

    @classmethod
    def from_project(cls, root: Path | str) -> WaysCodeIsReached:
        """The ways the project at root names in its config; none when it names none."""
        return cls(ContextConfig(root).load().get(CODE_REACH_SECTION))

    def is_entry_point(self, file: str, name: str) -> bool:
        names = self._entry_points_of.get(file)
        if names is None:
            names = self._entry_points_of[file] = frozenset(operation for pattern, operation in self.entry_points if fnmatch(file, pattern))
        return name in names

    def follows_a_naming_convention(self, name: str) -> bool:
        return any(pattern.search(name) for pattern in self.naming_conventions)

    def is_generated_adapter(self, file: str) -> bool:
        generated = self._generated.get(file)
        if generated is None:
            generated = self._generated[file] = any(fnmatch(file, pattern) for pattern in self.generated_adapters)
        return generated


class CodeReach:
    """What a project's ways reach in its graph (*WaysCodeIsReached*): the operations and the classes a framework, a
    registry, an entry point or generated code calls without a call the graph can follow. It reads the source files the
    graph read for the decorators written on them and for the registry calls in them."""

    # What the ways reach in each graph, with the count of the graph's nodes and edges and the config's ways it was
    # worked out for, which goes when the graph does.
    _KEPT: weakref.WeakKeyDictionary[Graph, tuple[int, Any, CodeReach]] = weakref.WeakKeyDictionary()
    # What the ways reached among each graph's members the last time it was worked out (*KeptAnswers*). Kept for each
    # practice whose members were asked about, by its key.
    _ANSWERS: weakref.WeakKeyDictionary[Graph, dict[str, KeptAnswers]] = weakref.WeakKeyDictionary()

    def __init__(self, graph: Graph, ways: WaysCodeIsReached) -> None:
        # The graph, held weakly: what the ways reach is kept by the graph as the key of ``_KEPT``, so a reach holding
        # it kept every graph a session let go of whole in the cdd server (card e7b35642083b).
        self._graph_held = weakref.ref(graph)
        self._ways = ways
        self._root = Path(graph.folder or ".")
        self._kept = KeptCodeFiles.of(graph)
        self._texts: dict[str, list[str]] = {}
        self._registered: set[str] | None = None
        self._instructed: set[tuple[str, str]] | None = None
        # The class of each property, by property, for each practice whose properties are asked about.
        self._property_owners: dict[int, dict[int, Node]] = {}
        # The classes that extend each class, by the class, for each practice whose classes are asked about.
        self._subclasses: dict[int, dict[int, list[Node]]] = {}
        # What each class's place among the classes answers, by the class, worked out once: a refresh asks it of the
        # class of each of tens of thousands of operations, a few thousand classes (#187).
        self._chains: dict[int, list[Node]] = {}
        self._extended_by: dict[int, list[Node]] = {}
        self._outside_bases: dict[int, list[frozenset[str]]] = {}
        self._registered_classes: dict[int, bool] = {}
        self._decorator_called: dict[int, set[str]] = {}
        self._decorators: dict[int, set[str]] = {}
        self._receivers_of: dict[tuple[str, int], frozenset[str]] = {}
        # The members each practice's graph holds that the ways reach, by their ids, by the practice's nodes.
        self._reached_in: dict[int, frozenset[int]] = {}
        # Each class with every class whose facts, members and decorators an answer about one of its members reads.
        self._read_around: dict[int, tuple[Node, ...]] = {}

    @classmethod
    def of(cls, graph: Graph) -> CodeReach:
        """The ways the project whose folder graph read names in its config, as they reach that graph; none for a graph
        that read no folder, which belongs to no project, whatever folder the process runs in. What they reach is kept
        while the graph holds the same nodes and edges (``GraphBuild.shape``) and the config names the same ways: the
        TDD overlay and the code-use checks both ask it on every refresh, and each worked it out again over tens of
        thousands of members, about half a second each on this repository (card 2f5349326f11)."""
        section = ContextConfig(graph.folder).load().get(CODE_REACH_SECTION) if graph.folder else None
        shape = graph.build.shape
        kept = cls._KEPT.get(graph)
        if kept is not None and kept[0] == shape and kept[1] == section:
            return kept[2]
        reach = cls(graph, WaysCodeIsReached(section))
        cls._KEPT[graph] = (shape, section, reach)
        return reach

    @property
    def ways(self) -> WaysCodeIsReached:
        return self._ways

    @property
    def _graph(self) -> Graph:
        """The graph the ways reach, which holds this reach for as long as it lives."""
        return self._graph_held()

    def reached_in(self, nodes: PracticeNodes) -> frozenset[int]:
        """The ids of the operations and properties of one practice's nodes that one of the project's ways reaches,
        worked out once for each practice, which the TDD overlay and each check of code use ask in turn."""
        reached = self._reached_in.get(id(nodes))
        if reached is None:
            reached = self._reached_in[id(nodes)] = frozenset(id(member) for member in self.operations([*nodes.nodes("Operation"), *nodes.nodes("Property")]))
        return reached

    def operations(self, operations: list[Node]) -> list[Node]:
        """The operations and properties among operations that one of the project's ways reaches. A member the graph
        held the last time this was worked out, at the same line, whose class and every class an answer about it reads
        are the same nodes (``_classes_read_around``), under the same ways, registered names and instructed calls, keeps
        that answer: a refresh reads only some files again, and every node of the rest is the node it was, while working
        each of tens of thousands of members out again took about half a second of each refresh (card 2f5349326f11).
        When the refresh under way moved every answer to the nodes it read again and joined no nodes in another way, each
        member keeps its answer without the classes around it being looked at again (*KeptAnswers*, ``answering``)."""
        guidance = operations[0].practice if operations else None
        practice = guidance.key if guidance is not None else ""
        answered = self._ANSWERS.setdefault(self._graph, {})
        under = self._answered_under()
        held = answered.get(practice)
        kept_answers = held if held is not None and held.under == under else KeptAnswers(under)
        change = None
        if guidance is not None:
            change = self._graph.build.change_so_far(guidance)
            carried = kept_answers.carried(change, self._decorators_of)
            if carried is not None:
                kept_answers = carried
                reached = carried.answering(operations) if change is not None and not change.types and change.joined_kinds == set() else None
                if reached is not None:
                    answered[practice] = carried
                    return reached
        before = kept_answers.answers
        names_by_class: dict[int, set[str]] = {}
        published_by_class: dict[int, set[str]] = {}
        owners: list[Node | None] = []
        published: list[bool] = []
        for operation in operations:
            owner = self._owner(operation)
            kept = before.get(id(operation))
            owners.append(owner)
            published.append(kept.published if kept is not None and kept.is_of(operation) else self._is_published(operation))
            if owner is not None:
                names_by_class.setdefault(id(owner), set()).add(operation.name)
                if published[-1]:
                    published_by_class.setdefault(id(owner), set()).add(operation.name)
        answers: dict[int, ReachedMember] = {}
        found: list[Node] = []
        for operation, owner, publishes in zip(operations, owners, published):
            around = self._classes_read_around(owner)
            kept = before.get(id(operation))
            if kept is not None and kept.is_of(operation) and kept.read_around(owner, around):
                reached = kept.reached
            else:
                reached = self._reaches_operation(operation, names_by_class) or self._overrides_a_published_member(operation, published_by_class)
            answers[id(operation)] = ReachedMember(operation, operation.source.start_line, publishes, owner, around, reached)
            if reached:
                found.append(operation)
        answered[practice] = KeptAnswers(under, answers, self._decorators_read(operations, kept_answers.decorators), _AnsweredFor.worked_out(change))
        return found

    def _decorators_read(self, operations: list[Node], kept: dict[int, tuple[Node, frozenset[str]]]) -> dict[int, tuple[Node, frozenset[str]]]:
        """The decorators each member of operations, and each class read around its class, was answered under: those
        read now, else those kept for the same node from an answer before, which it still answers."""
        read = self._decorators
        found: dict[int, tuple[Node, frozenset[str]]] = {}
        nodes = [*operations, *(each for around in self._read_around.values() for each in around)]
        for node in nodes:
            key = id(node)
            if key in found:
                continue
            if key in read:
                found[key] = (node, frozenset(read[key]))
            else:
                entry = kept.get(key)
                if entry is not None and entry[0] is node:
                    found[key] = entry
        return found

    def carries(self, nodes: PracticeNodes) -> bool:
        """Whether what the ways reached among the members of nodes' practice when last asked moves to the nodes the
        refresh under way read again (*KeptAnswers*), under the same ways, registered names and instructed calls, so it
        reaches what it reached; it moves them when it does. A reading that worked out a fact from what the ways reach,
        as the TDD overlay does whether a test reaches each operation, keeps what it found on each node read again."""
        practice = nodes.practice
        answered = self._ANSWERS.get(self._graph, {})
        held = answered.get(practice.key)
        if held is None or held.under != self._answered_under():
            return False
        carried = held.carried(self._graph.build.change_so_far(practice), self._decorators_of)
        if carried is None:
            return False
        answered[practice.key] = carried
        return True

    def reaches_as_before(self, nodes: PracticeNodes) -> bool:
        """Whether the ways reach what they reached among the members and classes of nodes' practice before the refresh
        under way: its answers moved to the nodes the refresh read again, each holding the decorators its predecessor
        held, under the same ways, registered names and instructed calls (*KeptAnswers*), whoever asked first this
        refresh. A check of how code is used then finds what it found, as far as the ways go (card 2f5349326f11). Never
        for a whole read, or for a practice whose members were never asked about."""
        practice = nodes.practice
        answered = self._ANSWERS.get(self._graph, {})
        held = answered.get(practice.key)
        change = self._graph.build.change_so_far(practice)
        if held is None or change is None or held.under != self._answered_under():
            return False
        if held.answered_for.is_for(change):
            return held.answered_for.as_before
        carried = held.carried(change, self._decorators_of)
        if carried is None:
            return False
        answered[practice.key] = carried
        return True

    def _answered_under(self) -> tuple:
        """What an answer about any member reads besides the member and the classes around it: the ways, the names the
        registry calls list, and the calls the instruction files name."""
        registered = frozenset(self._registered_names()) if self._ways.registries else frozenset()
        return (repr(self._ways.section), registered, frozenset(self._instructed_calls()))

    def _classes_read_around(self, owner: Node | None) -> tuple[Node, ...]:
        """The class owner, each class it extends, each class that extends it, and each class those extend: whose bases,
        members and decorators an answer about a member of owner reads."""
        if owner is None:
            return ()
        if id(owner) not in self._read_around:
            classes = [owner, *self._base_chain(owner)]
            for extending in self._extending(owner):
                classes += [extending, *self._base_chain(extending)]
            self._read_around[id(owner)] = tuple(classes)
        return self._read_around[id(owner)]

    def _overrides_a_published_member(self, operation: Node, published_by_class: dict[int, set[str]]) -> bool:
        """Whether operation overrides a member a base publishes, such as a property a base marks as data, which
        whatever reads that base's published members reads on every subclass."""
        owner = self._owner(operation)
        return owner is not None and any(operation.name in published_by_class.get(id(base), set()) for base in self._base_chain(owner))

    def classes(self, classes: list[Node]) -> list[Node]:
        """The classes among classes that one of the project's ways reaches."""
        return [declared for declared in classes if self._reaches_class(declared)]

    def _reaches_operation(self, operation: Node, names_by_class: dict[int, set[str]]) -> bool:
        file = self._file_of(operation)
        ways = self._ways
        if ways.is_entry_point(file, operation.name) or ways.follows_a_naming_convention(operation.name):
            return True
        if ways.is_generated_adapter(file) and not operation.name.startswith("_"):
            return True
        if self._is_published(operation) or self._overrides_for_a_framework(operation, names_by_class):
            return True
        if self._is_instructed(operation):
            return True
        return operation.name in self._members_decorators_call_on(self._owner(operation))

    def _is_instructed(self, operation: Node) -> bool:
        """Whether an instruction file names operation as a call on its class, an instance named after its class, or
        its module."""
        calls = self._instructed_calls()
        if not calls:
            return False
        return any((receiver, operation.name) in calls for receiver in self._receivers(self._file_of(operation), self._owner(operation)))

    def _receivers(self, file: str, owner: Node | None) -> frozenset[str]:
        """What an instruction file may call a member of owner, written in file, by: the file's module, the class, and an
        instance named after it; worked out once for each class and file, which every one of its members asks."""
        key = (file, id(owner))
        if key not in self._receivers_of:
            receivers = {Path(file).stem.lower()}
            if owner is not None and owner.type != "Module":
                words = _WORD_START.split(owner.name)
                receivers |= {owner.name.lower(), "_".join(words).lower(), words[-1].lower()}
            self._receivers_of[key] = frozenset(receivers)
        return self._receivers_of[key]

    def _instructed_calls(self) -> set[tuple[str, str]]:
        """Each call the project's instruction files name, as its receiver in lower case and its operation; read once,
        and only when the project names instruction files."""
        if self._instructed is None:
            files = {path for pattern in self._ways.instruction_files for path in self._root.glob(pattern) if path.is_file()}
            self._instructed = {call for path in files if (kept := self._kept.file(path)) is not None for call in kept.instructed_calls}
        return self._instructed

    def _members_decorators_call_on(self, declared: Node | None) -> set[str]:
        """The members the frameworks of the decorators on the class, or on a class that extends it, call on it."""
        if declared is None:
            return set()
        if id(declared) not in self._decorator_called:
            marked = [declared, *self._extending(declared)]
            names = {name for each in marked for name in self._decorators_of(each)}
            self._decorator_called[id(declared)] = {member for name in names for member in self._ways.decorator_members.get(name, frozenset())}
        return self._decorator_called[id(declared)]

    def _extending(self, declared: Node) -> list[Node]:
        """Every class the graph holds that extends declared, directly or through others."""
        if id(declared) not in self._extended_by:
            self._extended_by[id(declared)] = self._extending_found(declared)
        return self._extended_by[id(declared)]

    def _extending_found(self, declared: Node) -> list[Node]:
        subclasses = self._subclasses.get(id(declared.practice))
        if subclasses is None:
            subclasses = self._subclasses.setdefault(id(declared.practice), {})
            for edge in declared.practice.reading.in_graph.edge_index.of("baseClass"):
                subclasses.setdefault(id(edge.child), []).append(edge.parent)
        found: list[Node] = []
        seen: set[int] = set()
        waiting = [declared]
        while waiting:
            for child in subclasses.get(id(waiting.pop()), []):
                if id(child) not in seen:
                    seen.add(id(child))
                    found.append(child)
                    waiting.append(child)
        return found

    def _reaches_class(self, declared: Node) -> bool:
        ways = self._ways
        if ways.is_generated_adapter(self._file_of(declared)) or ways.follows_a_naming_convention(declared.name):
            return True
        return self._is_published(declared) or self._is_registered(declared)

    def _is_published(self, node: Node) -> bool:
        return bool(self._ways.publishing_decorators & self._decorators_of(node))

    def _is_registered(self, declared: Node) -> bool:
        """Whether a registry lists the class, or a framework finds it by a base it reaches, read or outside the code."""
        if id(declared) not in self._registered_classes:
            self._registered_classes[id(declared)] = self._is_registered_found(declared)
        return self._registered_classes[id(declared)]

    def _is_registered_found(self, declared: Node) -> bool:
        if declared.name in self._registered_names() or any(base.name in self._ways.scanned_bases for base in self._base_chain(declared)):
            return True
        return bool(self._outside_bases_named(declared))

    def _overrides_for_a_framework(self, operation: Node, names_by_class: dict[int, set[str]]) -> bool:
        """Whether operation overrides an operation of a base, on a class a framework calls through that base: one the
        base declares in the code read, or one the config names for a base from outside it."""
        owner = self._owner(operation)
        if owner is None:
            return False
        # A mixin's member is called through each class that mixes it in with a framework's base outside the code read.
        if any(operation.name in members for each in [owner, *self._extending(owner)] for members in self._outside_bases_named(each)):
            return True
        if not self._is_registered(owner):
            return False
        return any(operation.name in names_by_class.get(id(base), set()) for base in self._base_chain(owner))

    def _outside_bases_named(self, declared: Node) -> list[frozenset[str]]:
        """The members the config names for each base from outside the code read that the class or a base of it
        extends, by the base's name as the code writes it or its last part (``React.Component``, ``Component``)."""
        if id(declared) not in self._outside_bases:
            self._outside_bases[id(declared)] = self._outside_bases_found(declared)
        return self._outside_bases[id(declared)]

    def _outside_bases_found(self, declared: Node) -> list[frozenset[str]]:
        written = [str(base) for each in [declared, *self._base_chain(declared)] for base in each.get_fact("bases") or []]
        names = {name for base in written for name in (base, base.rsplit(".", 1)[-1])}
        return [members for base, members in self._ways.scanned_bases.items() if base in names and members]

    def _owner(self, member: Node) -> Node | None:
        """The class that declares member: an operation hangs under its class, and a property is grouped under it."""
        if member.type != "Property":
            return self._graph.edges.direct_parent(member)
        owners = self._property_owners.get(id(member.practice))
        if owners is None:
            # Made once for each practice: a refresh asks it of every property the code holds (#157).
            owners = {id(edge.child): edge.parent for edge in member.practice.reading.in_graph.edge_index.of("properties")}
            self._property_owners[id(member.practice)] = owners
        return owners.get(id(member))

    def _decorators_of(self, node: Node) -> set[str]:
        """The names of the decorators written just above the node's opening line, and on and after it when the reading
        opens the node at its first decorator; read once for each node, which every way of reaching it asks."""
        if id(node) not in self._decorators:
            lines = self._lines_of(self._file_of(node))
            line = (node.source.start_line or 0) - 1
            in_file = 0 <= line < len(lines)
            self._decorators[id(node)] = self._decorator_run(lines, line - 1, -1) | self._decorator_run(lines, line, 1) if in_file else set()
        return self._decorators[id(node)]

    def _decorator_run(self, lines: list[str], index: int, step: int) -> set[str]:
        """The decorators on consecutive lines from index, going up (step -1) or down (step 1)."""
        found = set()
        while 0 <= index < len(lines) and _DECORATOR.match(lines[index]):
            found.add(_DECORATOR.match(lines[index]).group(1).rsplit(".", 1)[-1])
            index += step
        return found

    def _base_chain(self, declared: Node) -> list[Node]:
        """Every base class of declared the graph holds, nearest first."""
        if id(declared) not in self._chains:
            self._chains[id(declared)] = self._base_chain_found(declared)
        return self._chains[id(declared)]

    def _base_chain_found(self, declared: Node) -> list[Node]:
        chain: list[Node] = []
        waiting = [declared]
        while waiting:
            for edge in self._graph.edges.from_parent("baseClass", waiting.pop()):
                if all(edge.child is not known for known in chain) and edge.child is not declared:
                    chain.append(edge.child)
                    waiting.append(edge.child)
        return chain

    def _registered_names(self) -> set[str]:
        """Each name a registry call lists, in the project's code files; read once, and only when the project names a
        registry."""
        if self._registered is None:
            registries = tuple(self._ways.registries)
            files = KeptScans.of(self._graph).files(self._graph.scope, self._root, _CODE_SUFFIXES) if registries else ()
            self._registered = _RegisteredNames.of(self._graph).among(files, registries, self._graph.scope.named, self._kept)
        return self._registered

    def _file_of(self, node: Node) -> str:
        return (node.source.file or "").replace("\\", "/")

    def _lines_of(self, file: str) -> list[str]:
        if file not in self._texts:
            kept = self._kept.file(self._root / file) if file else None
            self._texts[file] = kept.lines if kept is not None else []
        return self._texts[file]


class _RegisteredNames:
    """The names the registry calls of each code file list, kept for a graph from one refresh to the next while its
    scan lists the same files under the same registries: a refresh of named files reads again only the files it names,
    as no practice reads any other again either, where asking each of the repository's 3,500 code files whether it
    changed took a quarter of the TDD overlay's read in a one-file refresh (card 2f5349326f11)."""

    _BY_GRAPH: weakref.WeakKeyDictionary[Graph, _RegisteredNames] = weakref.WeakKeyDictionary()

    def __init__(self) -> None:
        self._files: tuple[Path, ...] | None = None
        self._registries: tuple[str, ...] = ()
        self._of_file: dict[str, frozenset[str]] = {}

    @classmethod
    def of(cls, graph: Graph) -> _RegisteredNames:
        kept = cls._BY_GRAPH.get(graph)
        if kept is None:
            kept = cls._BY_GRAPH[graph] = cls()
        return kept

    def among(self, files: tuple[Path, ...], registries: tuple[str, ...], named: list[Path] | None, kept: KeptCodeFiles) -> set[str]:
        """Each name a registry call of registries lists in files: those of the files named read again, each other file's
        as last read, when files and registries are those last read and a refresh names the files; else every file's."""
        if files is not self._files or registries != self._registries or named is None:
            self._files, self._registries = files, registries
            self._of_file = {_key(path): self._names_in(path, kept) for path in files}
        else:
            for path in named:
                key = _key(path)
                if key in self._of_file:
                    self._of_file[key] = self._names_in(path, kept)
        return {name for names in self._of_file.values() for name in names}

    def _names_in(self, path: Path, kept: KeptCodeFiles) -> frozenset[str]:
        read = kept.file(path)
        return read.registered_names(self._registries) if read is not None else frozenset()


def _moved_nodes(nodes: tuple[Node, ...], moved: dict[int, Node]) -> tuple[Node, ...]:
    """nodes, each a refresh read again in its place (moved, by the id of the node it replaces) taking it; nodes
    itself when none was."""
    if not any(id(node) in moved for node in nodes):
        return nodes
    return tuple(moved.get(id(node), node) for node in nodes)


class KeptAnswers:
    """What ``CodeReach.operations`` answered about one practice's members the last time it was asked: the ways,
    registered names and instructed calls it was answered under, what it answered of each member by the member's id
    (*ReachedMember*), and the decorators each member and each class read around a member's class held then, by the
    node's id, with the node, since a refresh reads the decorators from the file's text, which no fact of a node keeps."""

    def __init__(
        self,
        under: tuple,
        answers: dict[int, ReachedMember] | None = None,
        decorators: dict[int, tuple[Node, frozenset[str]]] | None = None,
        answered_for: _AnsweredFor | None = None,
    ) -> None:
        self.under = under
        self.answers = answers or {}
        self.decorators = decorators or {}
        # The refresh these answers stand for, and whether they are the ones before it moved (*_AnsweredFor*).
        self.answered_for = answered_for or _AnsweredFor()

    def carried(self, change, decorators_of) -> KeptAnswers | None:
        """These answers, each moved to the nodes a refresh read again under the identities of those it read (change, a
        *ChangeSoFar*): a refresh of one file reads each of its nodes again, and working out each member of that file,
        and of every class extending or extended by one of its classes, again took a tenth of a second and more of a
        refresh that added a comment (card 2f5349326f11). They move only when no node came or went, no class's bases
        changed, and each node read again holds the decorators (decorators_of) its predecessor held when it was asked;
        otherwise they stay as they are, so the members of the file read again are worked out again. An answer moved is
        kept still only when the classes around the member's class are those it read (``ReachedMember.read_around``).
        Themselves when there is nothing to move; none when they cannot move."""
        if change is None or not change.pairs or not self.answers or self.answered_for.is_for(change):
            return self
        if change.types or "bases" in change.facts:
            return None
        moved = {id(before): now for before, now in change.pairs}
        decorators = dict(self.decorators)
        for before, now in change.pairs:
            entry = decorators.pop(id(before), None)
            if entry is None or entry[0] is not before:
                continue
            if frozenset(decorators_of(now)) != entry[1]:
                return None
            decorators[id(now)] = (now, entry[1])
        # The classes around each class are one tuple for all its members, so each is moved once.
        arounds = {id(answer.around): answer.around for answer in self.answers.values()}
        arounds = {key: now for key, around in arounds.items() if (now := _moved_nodes(around, moved)) is not around}
        # Only the answers of a node read again, or of a class beside one, are made again, of some thirty thousand.
        answers = dict(self.answers)
        for key, answer in self.answers.items():
            if key in moved or id(answer.owner) in moved or id(answer.around) in arounds:
                del answers[key]
                moved_answer = answer.moved(moved, arounds.get(id(answer.around), answer.around))
                answers[id(moved_answer.member)] = moved_answer
        return KeptAnswers(self.under, answers, decorators, _AnsweredFor.moved(change))

    def answering(self, members: list[Node]) -> list[Node] | None:
        """The members among members a way reached, when each of them is answered here and no node they read changed
        since: a refresh that joined no nodes in another way and moved these answers to the nodes it read again leaves
        every member's class and the classes around it as they were. None when one of members is not answered here."""
        answers = self.answers
        found: list[Node] = []
        for member in members:
            answer = answers.get(id(member))
            if answer is None or answer.member is not member:
                return None
            if answer.reached:
                found.append(member)
        return found


class _AnsweredFor:
    """The refresh a practice's answers stand for (``ChangeSoFar.refresh``), with the nodes it had read again then, and
    whether they are the answers from before it, moved to those nodes, or worked out again: answers moved once for a
    refresh are not moved again by whoever asks next, which would find no decorators kept for the nodes it reads, so it
    could not tell whether they changed."""

    def __init__(self, refresh: int = 0, pairs: int = 0, as_before: bool = False) -> None:
        self.refresh = refresh
        self.pairs = pairs
        self.as_before = as_before

    @classmethod
    def moved(cls, change) -> _AnsweredFor:
        return cls(change.refresh, len(change.pairs), True)

    @classmethod
    def worked_out(cls, change) -> _AnsweredFor:
        return cls(change.refresh, len(change.pairs), False) if change is not None else cls()

    def is_for(self, change) -> bool:
        """Whether these answers stand for change: the same refresh, with the same nodes read again so far."""
        return bool(self.refresh) and change is not None and change.refresh == self.refresh and len(change.pairs) == self.pairs


class ReachedMember:
    """What the ways reached of one member, as ``CodeReach.operations`` last answered it: the member and the line it
    started at, whether a decorator on it publishes it, its class and the classes read around that class, and whether a
    way reaches it. The nodes are kept, not their ids, so a node made later under a freed id is never taken for one."""

    def __init__(self, member: Node, line: int | None, published: bool, owner: Node | None, around: tuple[Node, ...], reached: bool) -> None:
        self.member = member
        self.line = line
        self.published = published
        self.owner = owner
        self.around = around
        self.reached = reached

    def moved(self, moved: dict[int, Node], around: tuple[Node, ...]) -> ReachedMember:
        """This answer of the nodes a refresh read again in place of those it answered of, by the id of the node each
        replaces, around being the classes around its class so moved; itself when it answered of none of them. The
        member moved takes the line it starts at now."""
        member = moved.get(id(self.member), self.member)
        owner = moved.get(id(self.owner), self.owner) if self.owner is not None else None
        if member is self.member and owner is self.owner and around is self.around:
            return self
        line = member.source.start_line if member is not self.member else self.line
        return ReachedMember(member, line, self.published, owner, around, self.reached)

    def is_of(self, member: Node) -> bool:
        """Whether this answers member: the same node, at the same line."""
        return self.member is member and self.line == member.source.start_line

    def read_around(self, owner: Node | None, around: tuple[Node, ...]) -> bool:
        """Whether owner and the classes around it are the same nodes, in the same order, as when this was answered."""
        return owner is self.owner and len(around) == len(self.around) and all(now is then for now, then in zip(around, self.around))


class KeptFile:
    """One file's text as CodeReach last read it, with its modification time, its size and the text it
    waited to be written with then (``mark_waiting``), and what each way reads
    from it, worked out the first time a way asks."""

    def __init__(self, stamp: tuple[int, int, int], text: str) -> None:
        self.stamp = stamp
        self._text = text
        self._lines: list[str] | None = None
        self._registered: dict[tuple[str, ...], frozenset[str]] = {}
        self._instructed: frozenset[tuple[str, str]] | None = None

    @property
    def text(self) -> str:
        return self._text

    @property
    def lines(self) -> list[str]:
        if self._lines is None:
            self._lines = self._text.splitlines()
        return self._lines

    def registered_names(self, registries: tuple[str, ...]) -> frozenset[str]:
        """Each name a call of one of registries lists in the file."""
        if registries not in self._registered:
            # A registry the text does not write is not searched for: most files call none, and searching every code file
            # of this repository for each registry took a second of the first refresh after a start (card 2f5349326f11).
            written = [registry for registry in registries if registry in self._text]
            calls = [re.compile(rf"(?<![\w.]){re.escape(registry)}\(([^()]*)\)") for registry in written]
            self._registered[registries] = frozenset(name for call in calls for listed in call.findall(self._text) for name in _NAME.findall(listed))
        return self._registered[registries]

    @property
    def instructed_calls(self) -> frozenset[tuple[str, str]]:
        """Each call the file names, as its receiver in lower case and its operation, as an instruction file names one."""
        if self._instructed is None:
            self._instructed = frozenset(
                ((match.group(1) or match.group(3)).lower(), match.group(2) or match.group(4)) for match in _INSTRUCTED_CALL.finditer(self._text)
            )
        return self._instructed


class KeptCodeFiles:
    """The code files read for one graph, kept from one ask to the next, one set whichever reader asks: CodeReach for
    the decorators and registry calls, the Clean Engineering code index for each file's text, and the TDD overlay for the
    test files. A refresh of one file asks them again over the whole graph, and reading every code file of a large
    repository again took seconds of every refresh whatever file changed (#187). A file is read again only when its
    modification time or size changed since, so a refresh reads again only the files whose text changed. A file a
    refresh names gone, or the old path of a renamed one, is dropped (``forget_gone``), and past its size the file asked
    for longest ago goes."""

    # The files kept for each graph, which go when the graph does.
    _BY_GRAPH: weakref.WeakKeyDictionary[Graph, KeptCodeFiles] = weakref.WeakKeyDictionary()

    def __init__(self, size: int = KEPT_FILES) -> None:
        self._size = size
        # Each file kept, by its whole path as the operating system compares paths, the one asked for last at the end.
        self._files: OrderedDict[str, KeptFile] = OrderedDict()

    @classmethod
    def of(cls, graph: Graph) -> KeptCodeFiles:
        """The files kept for graph's reads."""
        kept = cls._BY_GRAPH.get(graph)
        if kept is None:
            kept = cls._BY_GRAPH[graph] = cls()
        return kept

    def __contains__(self, path: Path) -> bool:
        return _key(path) in self._files

    def file(self, path: Path) -> KeptFile | None:
        """The file at path as it is now, read again only when it changed since it was kept; none for a file that is not
        there, or that another hand deleted since it was listed."""
        key = _key(path)
        try:
            status = os.stat(path)
        except OSError:
            status = None
        if status is None or not stat.S_ISREG(status.st_mode):
            self._files.pop(key, None)
            return None
        stamp = (status.st_mtime_ns, status.st_size, mark_waiting(path))
        kept = self._files.get(key)
        if kept is not None and kept.stamp == stamp:
            self._files.move_to_end(key)
            return kept
        text = _text_still_there(path)
        if text is None:
            self._files.pop(key, None)
            return None
        return self._keep(key, KeptFile(stamp, text))

    def as_kept(self, path: Path) -> KeptFile | None:
        """The file at path as it was last kept, whether or not it changed since; none for a file not kept. A refresh asks
        it for the text a file was parsed from, which the file no longer holds (card a3160cd96bba)."""
        return self._files.get(_key(path))

    def forget_gone(self, named: Iterable[Path]) -> None:
        """Drop each file of named that is no longer there, as a refresh names a file deleted or the old path of one
        renamed, and every file kept under a folder of named that is gone."""
        for path in named:
            if os.path.lexists(path):
                continue
            key = _key(path)
            under = key.rstrip(os.sep) + os.sep
            for gone in [kept for kept in self._files if kept == key or kept.startswith(under)]:
                del self._files[gone]

    def _keep(self, key: str, kept: KeptFile) -> KeptFile:
        self._files[key] = kept
        self._files.move_to_end(key)
        if len(self._files) > self._size:
            self._files.popitem(last=False)
        return kept


def _key(path: Path | str) -> str:
    """The path kept files are kept by: whole, and spelled as the operating system compares paths, so two readers
    naming one file from different roots, or in different case on Windows, find one entry."""
    return os.path.normcase(os.path.abspath(path))


def _text_still_there(path: Path) -> str | None:
    """The text of a listed file, or None when another hand deleted it after it was listed, so the read goes on with
    the files that are still there."""
    try:
        return text_at(path, errors="replace")
    except FileNotFoundError:
        return None
