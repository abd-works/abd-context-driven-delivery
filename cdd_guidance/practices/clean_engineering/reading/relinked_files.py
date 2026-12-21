"""RelinkedFiles. The code files whose links a refresh works out again: each file it read again; each file holding a
node the refresh kept that lost an edge to a node it dropped, since what it reached there is a new node now; each code
file whose text names a class or a module function the files read again declare a different number of times, where its
imports or its folder lead to one of those files; and each file whose code looks a member up on a class related to one that now declares a
member name a different number of times than before, related as the class itself, a class it extends or satisfies at
any depth, or a class extending or satisfying one of those, since a lookup there may find that member now, or another
one now that one is gone; and each file whose code calls a member read again that answers or holds another class than
before, as the code resolves it, since a call chained after it reaches another class's member now (cards f879a1cd4b1a,
155125af8de0).

A file's code joins a member it looks up and reaches by an edge (``invokes``), and keeps each lookup that reached no
member, as the class and the name it asked (``looked_up_unreached``), so the files a new member of a class can change
are those with an edge to a member of its name on a related class, or a lookup of its name on one that reached nothing.
A file that only writes the same word for a thing of its own, or calls a member of that name on an unrelated class, as
`document` on a class that has always declared it beside a new class declaring its own, is not linked again: a refresh
that added a class declaring `__init__` linked every file of this repository writing `__init__`, 905 files and 51,000
members, in about a minute (card 2f5349326f11). A whole read links every file. Every other file's edges stay as the
graph holds them, so a refresh of a few files in a graph of the whole repository links a handful of files, not every
member the graph holds (#124)."""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path
from typing import TYPE_CHECKING, Iterable

from cdd_guidance.practices.clean_engineering.model import MODULE_FUNCTION_HOLDER
from cdd_guidance.practices.clean_engineering.reading.folder_facts import folders_of
from cdd_guidance.practices.clean_engineering.reading.names_used import IMPORTED

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.clean_engineering.reading.code_file import Typed
    from cdd_guidance.practices.clean_engineering.reading.graph_reading import CodeIndex, GraphReading

# The node types whose names a call or a statement can reach a node of: a class named outright, or a member called or
# read.
_LINKED_TYPES = ("OoadClass", "Operation", "Property")
_CLASS_TYPE = "OoadClass"
_MEMBER_TYPES = ("Operation", "Property")
# A name as code writes one.
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# Each member a member's or a class's own code looked up on a class and reached no member by, as `Class.name`
# (``SpanReach.looked_up_unreached``), kept on the member or the class.
LOOKED_UP_UNREACHED_FACT = "looked_up_unreached"
# The same for each file's module statements, by the file, kept on the folder that makes them.
MODULE_LOOKED_UP_UNREACHED_FACT = "module_looked_up_unreached"
# How many reads of a graph a read keeps, itself among them, for a reader that did not read beside each (``since``):
# each keeps the nodes it read again and those they replaced, a few files' worth; past them a reader weighs every
# file again.
READS_KEPT = 32
# The edges a member's calls make: to each member it calls, and from its class to each class it reaches.
_INVOKES, _DEPENDS_ON = "invokes", "dependsOn"
_CALL_EDGES = frozenset((_INVOKES, _DEPENDS_ON))
# The edges by which one class extends or satisfies another.
_LINEAGE_EDGES = ("baseClass", "realizes")
# What working out the files a read links again reads of Clean Engineering's nodes and edges: a practice that links its
# own files again by it, as BDD's specs are (*RelinkedSpecs*), declares these among its reads of Clean Engineering
# (``PracticeReading.reads_of_earlier``), so a refresh that changed any of them reads that practice again.
# The facts that write the class a member answers or holds: a practice whose code calls a member on what another member
# answers declares them, so a refresh that changed one reads it again (``ChangedDeclarations.reaches_retyped``). A
# member that writes no type, or one whose type names another class through an import the file changed, changes none
# of them, so only code Clean Engineering reads itself is linked again for it. A property that writes no type holds what
# its class's constructor assigns it (``held_fields``, ``CodeAnswers.held_in``), so that fact writes it too.
ANSWERING_FACTS = frozenset({"return_type", "value_type", "held_fields"})
RELINKING_FACTS = frozenset({"owner", "bases", LOOKED_UP_UNREACHED_FACT, MODULE_LOOKED_UP_UNREACHED_FACT, *ANSWERING_FACTS})
RELINKING_EDGE_KINDS = frozenset({_INVOKES, *_LINEAGE_EDGES})
# What a member answered before a refresh, when the text its file was parsed from is not kept: no class it answers now
# is the same, so the code calling it is linked again (card a3160cd96bba).
ANSWER_NOT_KNOWN = "not known"


def own_fact(node: "Node", key: str) -> object:
    """The fact key node records itself, none when it records none: a fact read here is never one of the node above."""
    return node.get_fact(key) if node.has_fact(key) else None


def answered_class(index: "CodeIndex", member: "Node") -> str:
    """The class member, an operation or a property, answers or holds as the code resolves it, by the class's identity,
    with how it holds it (one object, a collection, a mapping, a tuple); empty when the code tells none. A type written
    as before may name another class now, through an import the file changed, and an operation that writes none may
    answer another class through what its `return` builds (card 155125af8de0)."""
    return _described(index.answers.value_of(member))


def _described(typed: "Typed | None") -> str:
    """typed, a value of the code, as text naming each class it is or holds by its identity."""
    if typed is None:
        return ""
    held = typed.of.node_id if typed.of is not None else ""
    items = ",".join(_described(item) for item in typed.items)
    return f"{held}({items})each({_described(typed.each)})by({_described(typed.by_key)})"


class RelinkedFiles:
    """The files a read links, worked out once for the read, and the reads of the same graph before it back to the
    last whole read (``since``), so a reader that did not read beside each refresh, as the TDD overlay reads only beside
    the rules, weighs every refresh since it last read rather than only the last: a refresh with no rules changed what
    a class declares, and the refresh with the rules after it read the same file as it was (card 2f5349326f11)."""

    def __init__(self, reading: "GraphReading", earlier: "RelinkedFiles | None" = None, added: "Iterable[Node]" = ()) -> None:
        in_graph = reading.in_graph
        read_now = in_graph.nodes_read_now()
        self._files: set[str] | None = None
        # The files the read links for more than being read again (``links_past_its_read``); none on a whole read.
        self._past_read: set[str] | None = None
        # The files the read links every member of: those it read again, and those naming or looking up what it changed;
        # a file linked again only for a node that lost an edge to a node the read dropped links less (``lost_leading``).
        self._whole_files: set[str] | None = None
        # The kinds of edge each node the read kept lost that it led to a node the read dropped, by the node's id.
        self.lost_leading: dict[int, set[str]] = {}
        self._reading = reading
        # The ids of the nodes the read added from files it did not read again: a member the code no longer declares is
        # its model document's alone from then on, added without the document being read again, and nothing linked it yet.
        self._added_past_read: set[int] = set()
        # The ids of the members and of the classes of files not linked whole whose calls the read links again.
        self._calls_apart: tuple[set[int], set[int]] | None = None
        # The names a file must use to be linked again for what it names, on a refresh.
        self.changed_names: set[str] = set()
        # What the refresh changed that code can reach by; none on a whole read.
        self.declarations: ChangedDeclarations | None = None
        # The read before this one, kept back to the last whole read and to at most READS_KEPT reads, each of which keeps
        # what it changed of nodes the graph no longer holds; whether reads before those were let go of.
        self.earlier: RelinkedFiles | None = None
        self._earlier_let_go = False
        if len(read_now) == len(in_graph.nodes()):
            return
        self._keep_earlier(earlier)
        files = {node.source.file for node in read_now if node.source.file}
        loading = in_graph.loading
        declared = self.declarations = ChangedDeclarations(reading, read_now)
        self.changed_names = declared.changed_names
        held = in_graph.files_read(*_LINKED_TYPES) - {"", None}
        naming = declared.files_naming(held - files)
        looking_up = (declared.files_looking_up() | declared.files_calling_retyped()) & held
        past_read = [node for node in added if node.source.file and node.source.file not in files]
        self._added_past_read = {id(node) for node in past_read}
        self._past_read = (loading.unlinked_files & held) | looking_up | naming | {node.source.file for node in past_read}
        self._files = files | self._past_read
        self._whole_files = files | looking_up | naming
        self.lost_leading = loading.lost_leading

    def links(self, file: str | None) -> bool:
        """Whether the read links what the code of file reaches: every file on a whole read."""
        return self._files is None or file in self._files

    def links_every_member_of(self, file: str | None) -> bool:
        """Whether the read links every member of file: it read file again, or file names or looks up what the read
        changed; every file on a whole read. A file linked only for a node that lost an edge to a node the read dropped
        is linked for those nodes alone (``lost_leading``): a spec read again drops the edge back to it from each member
        it calls, and taking each such member's whole file linked again 185 of the 320 files a refresh of 50 files
        linked on this repository (card f872a04f3ef5)."""
        return self._whole_files is None or file in self._whole_files

    def links_calls_of(self, node: "Node") -> bool:
        """Whether the read links again the calls node makes, a member, or every member of node, a class, and so the
        dependencies node, a class, has on other classes: each of a file it links whole; of any other file it links,
        each node the read added (``_added_past_read``), each member that lost a call it made to a node the read dropped,
        and each class that lost a call its own
        statements made or a dependency so, or holds such a member, every member of it with it, so the calls the class could not join are counted over all its
        members again. A member that only lost an edge into it, as the edge back to the observation of a spec the read
        dropped, calls what it called, and the spec's read makes that edge again."""
        file = node.source.file if node.source is not None else None
        if not self.links(file):
            return False
        if self.links_every_member_of(file):
            return True
        members, classes = self._linked_apart()
        return id(node) in self._added_past_read or id(node) in (classes if node.type == _CLASS_TYPE else members)

    def links_statements_of(self, file: str, folder: "Node") -> bool:
        """Whether the read links again what the module statements of file reach, made by folder, the folder that holds
        file: file is one it links whole, or one it links whose folder lost a call or a dependency it made to a node the
        read dropped (``links_calls_of``)."""
        if not self.links(file):
            return False
        return self.links_every_member_of(file) or not _CALL_EDGES.isdisjoint(self.lost_leading.get(id(folder), ()))

    def _linked_apart(self) -> tuple[set[int], set[int]]:
        """The ids of the members, and of the classes, of the files the read links but not whole, whose calls it links
        again (``links_calls_of``), worked out once."""
        if self._calls_apart is not None:
            return self._calls_apart
        in_graph, lost = self._reading.in_graph, self.lost_leading
        apart = [member for kind in _MEMBER_TYPES for member in in_graph.nodes(kind) if self.links(member.source.file) and not self.links_every_member_of(member.source.file)]
        owners = {id(member): self._reading.code_index.class_declaring(member) for member in apart}
        classes = {id(cls) for cls in in_graph.nodes(_CLASS_TYPE) if not _CALL_EDGES.isdisjoint(lost.get(id(cls), ()))}
        classes |= {id(owners[id(member)]) for member in apart if owners[id(member)] is not None and _INVOKES in lost.get(id(member), ())}
        members = {id(member) for member in apart if _INVOKES in lost.get(id(member), ()) or (owners[id(member)] is not None and id(owners[id(member)]) in classes)}
        self._calls_apart = (members, classes)
        return self._calls_apart

    def links_past_its_read(self, file: str | None) -> bool:
        """Whether the read links what the code of file reaches for more than reading file again: it lost an edge to a
        node the read dropped, or it looks up or names a name the read changed; every file on a whole read. A reader that
        knows file's text is as it was asks this, since the same text read again reaches what it reached: a step
        reworded in a scenarios file read its story tests again unchanged, and the TDD overlay walked each again and
        worked out what every test reaches, 1 s (card 3f1a7a65122c)."""
        return self._past_read is None or file in self._past_read

    @property
    def files(self) -> set[str]:
        """The files the read links; none on a whole read, which links every file."""
        return set(self._files or ())

    @property
    def is_partial(self) -> bool:
        """Whether the read links only some files, as a refresh does, so the nodes it links again keep the edges they
        had until it drops them."""
        return self._files is not None

    def since(self, seen: "RelinkedFiles | None") -> "list[RelinkedFiles] | None":
        """The reads after seen up to this one, the oldest first, or every read kept since the graph was opened when seen
        is none; none when one of them read the whole graph, or seen is not among the reads kept, so a reader weighs
        every file again."""
        reads: list[RelinkedFiles] = []
        current: RelinkedFiles | None = self
        while current is not seen:
            if current is None or not current.is_partial or current._earlier_let_go:
                return None if current is not None or seen is not None else reads[::-1]
            reads.append(current)
            current = current.earlier
        return reads[::-1]

    def _keep_earlier(self, earlier: "RelinkedFiles | None") -> None:
        """Keep earlier as the read before this one, letting go of the reads past READS_KEPT."""
        self.earlier = earlier
        current, kept = self, 1
        while current.earlier is not None:
            if kept == READS_KEPT:
                current.earlier = None
                current._earlier_let_go = True
                return
            current, kept = current.earlier, kept + 1


class ChangedDeclarations:
    """What a refresh changed that a file's code can reach by: the class and member names declared a different number
    of times, and, for each member name only classes declare, the classes declaring it now or before. A class name
    and a module function's name are found in a file's words, where the file's imports or its folder lead to a file the
    read read (``are_named_in``); every other member name is followed through the classes related to those declaring it
    (``files_looking_up``). A name of an operation no class declared before or declares now changes only how a call of it
    joined to nothing is counted (``declared_first_or_last``), which links no file again."""

    def __init__(self, reading: "GraphReading", read_now: "list[Node]") -> None:
        loading = reading.in_graph.loading
        forgotten = loading.forgotten_owners
        # Each class or member name declared a different number of times now (``names_declared_differently``).
        changed = self.changed_names = changed_names(read_now, loading.forgotten_names)
        self._reading = reading
        self._index = reading.code_index
        # The owners declaring each changed member name, now and before, by the name.
        self._owners: dict[str, set[str]] = {}
        self._related: "tuple[set[str], dict[int, Node]] | None" = None
        self.names_found_by_word: set[str] = set()
        # Each member the read read again that answers or holds another class than before, by its id, worked out now,
        # since what the members answered before is let go of as the refresh ends (``GraphReading.refresh_ends``), and
        # the TDD overlay asks after it (card 155125af8de0).
        self._retyped = self._retyped_in(read_now)
        self._retyped_lookups = {f"{member.get_fact('owner')}.{member.name}" for member in self._retyped.values()}
        now = [(node.type, node.name, node.get_fact("owner")) for node in read_now if node.type in _LINKED_TYPES and node.name in changed]
        before = [held for held in forgotten if held[0] in _LINKED_TYPES and held[1] in changed]
        for kind, name, owner in [*now, *before]:
            if kind == _CLASS_TYPE or not owner or owner == MODULE_FUNCTION_HOLDER:
                self.names_found_by_word.add(name)
            else:
                self._owners.setdefault(name, set()).add(str(owner))
        # The classes declared a different number of times now: code that looked any member up on one of them may reach
        # another, such as one it inherits.
        self._classes = {name for kind, name, _owner in [*now, *before] if kind == _CLASS_TYPE}
        self.declared_first_or_last = self._counted_differently(now, before)
        # Each class name the read left on one class where there were several, or on several where there was one: code
        # that writes it after a dot, on no module the file imports, means the one class of that name.
        self._told_apart = self._classes_told_apart(now, before)
        # The files the read read, those gone among them, whose names other files may mean.
        self._read_files = {node.source.file for node in read_now if node.source.file} | set(loading.from_root([Path(file) for file in reading.graph.scope.named or []]))
        for name in self.names_found_by_word:
            self._owners.pop(name, None)

    def _counted_differently(self, now: list, before: list) -> set[str]:
        """Each member name some class declared an operation of before and none does now, or the other way round: a call
        of it on a receiver of no known class is counted only while one does."""
        added = Counter(name for kind, name, owner in now if kind == "Operation" and owner and owner != MODULE_FUNCTION_HOLDER)
        gone = Counter(name for kind, name, owner in before if kind == "Operation" and owner and owner != MODULE_FUNCTION_HOLDER)
        flipped: set[str] = set()
        for name in added.keys() | gone.keys():
            held = sum(1 for member in self._index.members_named(name) if member.type == "Operation" and member.get_fact("owner") not in (None, "", MODULE_FUNCTION_HOLDER))
            if (held > 0) != (held - added[name] + gone[name] > 0):
                flipped.add(name)
        return flipped

    def _classes_told_apart(self, now: list, before: list) -> set[str]:
        added = Counter(name for kind, name, _owner in now if kind == _CLASS_TYPE)
        gone = Counter(name for kind, name, _owner in before if kind == _CLASS_TYPE)
        held = {name: len(self._index.classes_named(name)) for name in added.keys() | gone.keys()}
        return {name for name, count in held.items() if count and (earlier := count - added[name] + gone[name]) > 0 and (count == 1) != (earlier == 1)}

    def files_naming(self, files: "set[str]") -> set[str]:
        """Those of files, each named from the source root, whose code may mean another class or module function than
        before by a name the read declares a different number of times (``are_named_in``); none when it declares no such
        name. Only the files whose code uses one of those names, as the practice keeps the names each file uses
        (*NamesInText*), have their text asked: asking every code file the graph held read 5,346 texts, 2.2 s of a
        refresh adding a file of one function to this repository's graph, and asking every spec 1,561 texts of a
        refresh that changed no name (card bdf717056bba)."""
        if not self.names_found_by_word:
            return set()
        reading = self._reading
        root = Path(reading.in_graph.source_root)
        by_path = {root / file: file for file in files}
        names_in_text, text_of = reading.names_in_text, reading.code_index.answers.text_of
        # A file searched for no name yet is searched in the text the code index holds, as a refresh asked it before.
        for path, file in by_path.items():
            if not names_in_text.is_kept(path):
                names_in_text.search_held(path, text_of(file))
        asked = self.names_found_by_word
        using = names_in_text.files_using(*asked, *(f"{IMPORTED}{name}" for name in asked), f"{IMPORTED}*")
        return {file for file in (by_path[path] for path in using if path in by_path) if self.are_named_in(file, text_of(file))}

    def are_named_in(self, file: str, text: str) -> bool:
        """Whether the code of file, text, may mean another class or module function by a name it writes than before the
        read: one the read declares a different number of times now, in a file that file's imports or folder lead to. A
        word alone says nothing, since a file uses the names of other folders for things of its own."""
        names = names_in(text, self.names_found_by_word)
        if not names:
            return False
        if any(f".{name}" in text for name in names & self._told_apart):
            return True
        code_file = self._index.file(file)
        return any(code_file.may_mean_one_of(name, self._read_files) for name in names)

    def may_be_named_in(self, file: str, text: str) -> bool:
        """Whether the code of file, text, may name something the read declares a different number of times: a class or
        a module function only through its imports or its folder (``are_named_in``), and a member name written as a
        word, which a call on a receiver of any class may mean. Every shared story file names each of its step functions
        _, so taking the word alone weighed every step of every story test open each time one more was read (card
        d0a4d2f67de2)."""
        return self.are_named_in(file, text) or names_any(text, self.changed_names - self.names_found_by_word)

    def files_looking_up(self) -> set[str]:
        """The files whose code looks up a changed member name on a class related to one declaring it now or before:
        by an edge to a member of that name on such a class, or by a lookup of it there that reached nothing."""
        if not self._owners and not self._classes:
            return set()
        _wanted, related = self._followed()
        found: set[str] = set()
        edges = self._reading.in_graph.edge_index
        for member in related.values():
            found.update(edge.parent.source.file for edge in edges.reaching(member) if edge.kind == "invokes" and edge.parent.source.file)
        in_graph = self._reading.in_graph
        for node in [*in_graph.nodes("Operation"), *in_graph.nodes("Property"), *in_graph.nodes(_CLASS_TYPE)]:
            if self._may_reach_now(own_fact(node, LOOKED_UP_UNREACHED_FACT)):
                found.add(node.source.file)
        for folder in folders_of(in_graph):
            for file, unreached in (own_fact(folder, MODULE_LOOKED_UP_UNREACHED_FACT) or {}).items():
                if self._may_reach_now(unreached):
                    found.add(file)
        return found

    def _may_reach_now(self, unreached: "list[str] | None") -> bool:
        """Whether one of unreached, each a member looked up on a class and reached by nothing, may be reached now: its
        name changed on a class related to that class, or the read declares that class anew."""
        if not unreached:
            return False
        wanted, _related = self._followed()
        return not wanted.isdisjoint(unreached) or any(looked_up.rpartition(".")[0] in self._classes for looked_up in unreached)

    def changes_reach(self, unreached: "list[str] | None", reached: "list[Node]") -> bool:
        """Whether code that looked up each of unreached and reached none by it, and reached each of reached, may reach
        other members now: one of reached is a member of a changed name on a class related to one declaring it, or one
        of unreached was looked up on such a class. Code of a story or a spec keeps both as Clean Engineering's code
        does (``looked_up_unreached``), so it is linked again for what it looks up, not for every word it writes. Code
        that reached or looked up a member that answers or holds another class now may reach another member by a call
        chained after it (``_retyped``, card 155125af8de0)."""
        if self.reaches_retyped(unreached, reached):
            return True
        if not self._owners and not self._classes:
            return False
        _wanted, related = self._followed()
        return any(id(member) in related for member in reached) or self._may_reach_now(unreached)

    def _followed(self) -> "tuple[set[str], dict[int, Node]]":
        """Each changed member name looked up on a class related to one declaring it, as `Class.name`, and each member of
        a changed name such a class declares, by its id; worked out once."""
        if self._related is None:
            lineage = ClassLineage(self._reading)
            wanted: set[str] = set()
            related_members: dict[int, Node] = {}
            for name, owners in self._owners.items():
                related = lineage.related_to(owners | self._protocols_declaring(name))
                wanted.update(f"{holder}.{name}" for holder in related)
                related_members.update((id(member), member) for member in self._index.members_named(name) if member.get_fact("owner") in related)
            self._related = (wanted, related_members)
        return self._related

    def _protocols_declaring(self, name: str) -> set[str]:
        """The protocols that declare a member called name: a class satisfies one by declaring its members, which the
        read links after it works out the files it links (``ClassLinks``), so a class read now that satisfies one is
        related to it by the name alone."""
        found: set[str] = set()
        for member in self._index.members_named(name):
            holder = self._index.class_declaring(member)
            if holder is not None and self._index.is_protocol(holder):
                found.add(holder.name)
        return found

    def files_calling_retyped(self) -> set[str]:
        """The files whose code calls a member the read read again that answers or holds another class than before
        (``_retyped``): a call chained after it reaches the other class's member now, though the file names nothing the
        read declares a different number of times and keeps its edge to the member read again under its identity (cards
        f879a1cd4b1a, 155125af8de0)."""
        edges = self._reading.in_graph.edge_index
        found: set[str] = set()
        for member in self._retyped.values():
            found.update(edge.parent.source.file for edge in edges.reaching(member) if edge.kind == _INVOKES and edge.parent.source.file)
        return found

    def _retyped_in(self, read_now: "list[Node]") -> "dict[int, Node]":
        """Each member of read_now that answers or holds another class than it did before the refresh
        (``GraphReading.types_before_refresh``), by its id."""
        before = self._reading.types_before_refresh()
        if not before:
            return {}
        index = self._reading.code_index
        return {id(node): node for node in read_now if node.type in _MEMBER_TYPES and node.node_id in before and before[node.node_id] != answered_class(index, node)}

    @property
    def retypes_members(self) -> bool:
        """Whether the read read again a member that answers or holds another class than before (``_retyped``)."""
        return bool(self._retyped)

    def reaches_retyped(self, unreached: "list[str] | None", reached: "list[Node]") -> bool:
        """Whether code that reached each of reached, and looked up each of unreached and reached none by it, reached or
        looked up a member that answers or holds another class now (``_retyped``)."""
        if not self._retyped:
            return False
        return any(id(member) in self._retyped for member in reached) or not self._retyped_lookups.isdisjoint(unreached or ())


class ClassLineage:
    """The classes of the graph by name, each with the classes it extends or satisfies, as the edges the graph holds and
    the bases each class written names say, and the classes extending or satisfying it."""

    def __init__(self, reading: "GraphReading") -> None:
        self._up: dict[str, set[str]] = {}
        self._down: dict[str, set[str]] = {}
        in_graph = reading.in_graph
        for kind in _LINEAGE_EDGES:
            for edge in in_graph.edge_index.of(kind):
                self._relate(edge.parent.name, edge.child.name)
        classes = in_graph.nodes(_CLASS_TYPE)
        held = {node.name for node in classes}
        for node in classes:
            for base in node.get_fact("bases") or []:
                written = str(base).split("[")[0].split("<")[0].strip().rsplit(".", 1)[-1]
                if written in held:
                    self._relate(node.name, written)

    def _relate(self, extending: str, extended: str) -> None:
        self._up.setdefault(extending, set()).add(extended)
        self._down.setdefault(extended, set()).add(extending)

    def related_to(self, names: set[str]) -> set[str]:
        """names, each class they extend or satisfy at any depth, and each class extending or satisfying any of those."""
        above = self._closed(names, self._up)
        return self._closed(above, self._down)

    def _closed(self, names: set[str], step: dict[str, set[str]]) -> set[str]:
        found = set(names)
        waiting = list(names)
        while waiting:
            for name in step.get(waiting.pop(), ()):
                if name not in found:
                    found.add(name)
                    waiting.append(name)
        return found


def keep_looked_up_unreached(node: "Node", unreached: list[str]) -> None:
    """Keep on node, a member or a class, each member its own code looked up on a class and reached none by, sorted;
    none kept when every lookup reached a member."""
    if unreached:
        if node.data.get(LOOKED_UP_UNREACHED_FACT) != unreached:
            node.set_fact(LOOKED_UP_UNREACHED_FACT, unreached)
    elif LOOKED_UP_UNREACHED_FACT in node.data:
        node.forget_fact(LOOKED_UP_UNREACHED_FACT)


def keep_module_looked_up_unreached(folder: "Node", file: str, unreached: list[str]) -> None:
    """Keep on folder, under file, each member file's module statements looked up on a class and reached none by."""
    kept = folder.data.get(MODULE_LOOKED_UP_UNREACHED_FACT) or {}
    if kept.get(file, []) == unreached:
        return
    now = {held: names for held, names in kept.items() if held != file}
    if unreached:
        now[file] = unreached
    if now:
        folder.set_fact(MODULE_LOOKED_UP_UNREACHED_FACT, dict(sorted(now.items())))
    else:
        folder.forget_fact(MODULE_LOOKED_UP_UNREACHED_FACT)


def changed_names(read_now: list, forgotten: Counter) -> set[str]:
    """The names a refresh changed what a file's code can reach by: each class or member name declared a different
    number of times now (``names_declared_differently``). A class read again under its identity keeps every edge into
    it (``PracticeLoading.carry_edges``), so a file that imports or annotates it reaches it still; one whose identity is
    gone loses those edges, and its file links again for that."""
    return names_declared_differently(read_now, forgotten)


def names_declared_differently(read_now: list, forgotten: Counter) -> set[str]:
    """Each class or member name the nodes read now declare a different number of times than the nodes the refresh
    dropped did: a call there may reach a node of that name now, or another one now that one is gone. A name declared as
    often as before reaches the same nodes it did; a call that reached a node the refresh dropped is in a file that lost
    an edge, and linked again for that."""
    before = Counter({key: count for key, count in forgotten.items() if key[0] in _LINKED_TYPES})
    now = Counter((node.type, node.name) for node in read_now if node.type in _LINKED_TYPES)
    return {name for (kind, name) in before.keys() | now.keys() if before[(kind, name)] != now[(kind, name)]}


def names_in(text: str, names: set[str]) -> set[str]:
    """Those of names text, written as code, uses as a word. Its words are read only when it holds one of names at all,
    since every code file the graph holds is asked on each refresh and most hold none."""
    held = {name for name in names if name in text}
    return held.intersection(_WORD.findall(text)) if held else held


def names_any(text: str, names: set[str]) -> bool:
    """Whether text, written as code, uses one of names as a word (``names_in``)."""
    return bool(names_in(text, names))
