"""Canonical CleanEngineering class model - OoadNode base and typed nodes."""

from __future__ import annotations

import json
from contextlib import contextmanager
from dataclasses import replace
from pathlib import Path, PurePosixPath
from typing import Any, Iterable, Iterator, List, Mapping, Optional, Sequence

from harness.agent_tools import agent_tool, agent_toolset
from harness.agent_tools.agent_tools import tool_subject
from harness.agent_tools.tool_call import CALLS_BEING_ANSWERED, ToolCall
from harness.annotations.name import Name
from harness.graph.edit_write import EditWrite
from harness.graph.location import Location
from harness.markdown.format import Format
from harness.graph.persistent_node import DRAWN_FORMATS, OwnLinesNotWritten, PersistentNode, PersistentNodeNotFound, persisted
from harness.mcp.mcp_annotations import mcp
from harness.graph.model_node import ModelChildren
from harness.graph.change_log import NodeChange
from harness.graph.fidelities_disagree import FidelitiesDisagree
from harness.graph.moved_in_graph import MovedInGraph
from harness.graph.node_links import LINK_EDITS
from cdd_guidance.practices.clean_engineering.reading.annotation_links import AnnotationLinks
from cdd_guidance.practices.clean_engineering.reading.card_lines import CardLines
from harness.graph.rule_reach import ChangeSoFar
from harness.graph.same_places import SamePlaces, tree_places
from harness.graph.graph import Graph, Node
from harness.installation.data_class import data_field, language_adapter
from harness.guidance.link_target import LinkTarget
from harness.guidance.practice_formats import FormatAdapter

from cdd_guidance.practices.source_code import CodeBody
from cdd_guidance.practices.clean_engineering.model.base_imports import BaseImports
from cdd_guidance.practices.clean_engineering.model.card_calls import CardCalls
from cdd_guidance.practices.clean_engineering.model.card_references import CardReferences
from cdd_guidance.practices.clean_engineering.model.names_in_place import CodeNamesInPlace, NamesInPlace
from cdd_guidance.practices.clean_engineering.model.class_move import ClassMove
from cdd_guidance.practices.clean_engineering.model.class_references import ClassReferences, KeptCalls
from cdd_guidance.practices.clean_engineering.model.class_parts import CONCEPT_EDITS, INVARIANT_EDITS, PART_EDITS, RELATIONSHIP_EDITS, ClassPartNotEditable, ClassParts, DependencyLinks, is_private_member, members_called, members_named
from cdd_guidance.practices.clean_engineering.model.concept import Concept
from cdd_guidance.practices.clean_engineering.model.field_types import Relationship
from cdd_guidance.practices.clean_engineering.model.folder_node import FolderNode
from cdd_guidance.practices.clean_engineering.model.new_class import ClassNotAddable, NewClass
from cdd_guidance.practices.clean_engineering.model.module_card_files import ModuleRemoval
from cdd_guidance.practices.clean_engineering.model.module_context_files import CARD_NAME, ModuleContext, PublicSources
from cdd_guidance.practices.clean_engineering.model.member_overrides import with_overrides
from cdd_guidance.practices.clean_engineering.model.names_left import ImportsLeft, NamesLeft
from cdd_guidance.practices.clean_engineering.model.ooad_node import OoadNode
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.source_code import SCRIPT_SUFFIXES, ClassReference, ScriptImports
from cdd_guidance.practices.clean_engineering.model.source_facts import CONSTRUCTOR_NAMES, ClassSourceFacts
from cdd_guidance.practices.clean_engineering.model.type_refs import domain_type_names


_EXAMPLE_EXTENSION_PREFIXES = ("Fake", "Isolated", "Production")
# A class with one of these stereotypes owns the peers it builds, so building them is not a hidden dependency.
_PEER_COMPOSING_STEREOTYPES = frozenset({"entity", "aggregate root"})
_CLEAN_ENGINEERING = "clean_engineering"
# The kinds of node a class holds its members as.
_MEMBER_KINDS = ("Property", "Operation")
# The edit that adds a module in a module's folder.
_NEW_MODULE = "new_module"
# The edits of a module the modules drawing draws from the cards of the modules it shows: one added, and its card's facts.
_MODULES_DRAWN = (_NEW_MODULE, "edit_field", "edit_description", "set_dependencies")
# The edits of a class's members its code is read again for.
_MEMBER_EDITS = ("remove_member", "rename_member", "rename_override", "new_member", "edit_member", "move_member_before", "move_member_to")
# The edits that give a member another name, its own and that of a member it overrides, which is renamed with it.
_MEMBER_RENAMES = ("rename_member", "rename_override")
# The edits a class's card writes, which leave another card of the class as it was.
_CARD_EDITS = ("rename", "set_bases", "set_stereotypes", "new_member", "edit_member", "remove_member", "move_member_to", *_MEMBER_RENAMES)
# The edits that name, by its path, a member the class holds before the edit.
_HELD_MEMBER_EDITS = tuple(edit for edit in _MEMBER_EDITS if edit != "new_member")
# The arguments of an edit of a class that name a member of it by its path.
MEMBER_PATHS = ("member", "other")
# The edits that keep a member as it stands but for what they declare, made on a card as *MemberEdits* makes them.
_KEPT_MEMBER_EDITS = ("edit_member", "move_member_before", "move_member_to")
# The steps a member is handed to another class's card in: read off the one, written on the other, then taken off.
_HANDED_OVER = ("member_read", "member_taken_in", "member_handed_over")
# The edits a class writes by rendering its card and its declaration through each format's adapter.
# A class moved to another file, which writes every file it changes as it is made (*ClassMove*).
_MOVE_TO = "move_to"
_CLASS_EDITS_RENDERED = ("set_stereotypes", "set_bases", "edit_description", *_MEMBER_EDITS)


# The class a parser puts a file's module functions in, which no rule judges as a class of its own.
MODULE_FUNCTION_HOLDER = "_module"


class UnreadableSource(ValueError):
    """A source file its language cannot read, such as Python that does not parse. Reading it as an empty or partial
    model would drop its classes from every check without saying so."""


class MemberNotOnClass(LookupError):
    """A member edit named, by its path, a property or operation the class does not hold, or its card or declaration
    does not write; nothing is written. held names the path of each member the class holds, when the graph was asked,
    so a caller who gave a member's name, or a path it no longer holds, sees the path to give (card 9e5b5dbe06a5)."""

    def __init__(self, oclass: "OoadClass", member: str, held: Sequence[str] = ()) -> None:
        paths = f"; its properties and operations are at: {', '.join(held)}" if held else ""
        super().__init__(f"{oclass.name} holds no property or operation at {member!r}{paths}")
        self.oclass = oclass
        self.member = member
        self.held = list(held)


class CardListsNoMembers(ValueError):
    """A member edit was asked of a card that writes its members with no `------` above them, which is read as a card of
    no members; nothing is written. listed is the first such line, with its file and number."""

    def __init__(self, oclass: "OoadClass", listed: str) -> None:
        super().__init__(f"The card of {oclass.name} lists no members: {listed} has no `------` above it; write a `------` line above the card's members, then make the edit again")
        self.oclass = oclass
        self.listed = listed


class MemberAlreadyHeld(ValueError):
    """A member was added to a class that holds one of its name already, in the file that names the class; nothing is
    written. It names the line that declares the member, so the caller can read it, and declare it again."""

    def __init__(self, oclass: "OoadClass", member: str, at: str) -> None:
        super().__init__(f"{oclass.name} already holds {member}, at {at}, so nothing was written: declare it again with edit_member")
        self.member = member


class MemberInherited(ValueError):
    """A member was added to a class that inherits one of its name from a class it extends; nothing is written, since the
    member added, a declaration with no body, would hide the one it inherits as the program runs (issue 270). It names
    the class that declares the member and its line, where it is changed, or overridden with a body written by hand."""

    def __init__(self, oclass: "OoadClass", member: str, base: str, at: str) -> None:
        super().__init__(
            f"{oclass.name} inherits {member} from {base}, at {at}, so nothing was written: a member added to {oclass.name} would hide it; "
            f"change it on {base}, or write the override with its body by hand"
        )
        self.member = member
        self.base = base


class MemberNotRenamable(ValueError):
    """A member was renamed to the name another member of its class has already, or a class it extends or that extends
    it, holder, has, or one at the path name would take, `_check_in` for `check_in`; nothing is written. It names the
    member it clashes with and the line that declares it, so the caller renames one of them to a name of its own."""

    def __init__(self, oclass: "OoadClass", member: str, name: str, at: str, holder: str = "", clashing: str = "") -> None:
        """holder, when given, names the related class that holds name and how it is related, such as `Journal, which
        extends ChangeLog`; clashing, when given, the member it clashes with, whose name differs from name only by what
        a path drops, such as `_check_in` for `check_in`."""
        self.clashing = clashing or name
        held = f"{holder}, holds {self.clashing} already" if holder else f"it already holds {self.clashing}"
        super().__init__(f"cannot rename {member} of {oclass.name} to {name}: {held}, at {at}, and a name is held once among a class's members; rename one of them to a name of its own")
        self.member = member
        self.name = name


class MemberPathShared(ValueError):
    """A member edit named its member by a path more than one member of the class answers to, such as `_check_in` and
    `check_in` at `.../check-in`, since a path drops the leading underscore; nothing is written, since the edit would be
    made to whichever of them the graph happens to list first (issue 306). It names each member and the path that names
    it alone, its last part spelled as the code writes the member's name (`.../_check_in`, `.../check_in`)."""

    def __init__(self, oclass: "OoadClass", path: str, members: list[str]) -> None:
        under = path.rpartition("/")[0]
        each = ", ".join(f"{member} ({under}/{member})" for member in members)
        super().__init__(
            f"cannot edit {path} of {oclass.name}: {len(members)} of its members are at that path, {each}, since a path drops "
            "the leading underscore; name the one to edit by the path given for it"
        )
        self.path = path
        self.members = members


class MemberNotDeclaredInCode(ValueError):
    """A member of a class whose code names it on the class's own object, such as a field one of its operations assigns
    after the object is built, was renamed, though the code declares it nowhere a read finds a member: nothing is
    written, since only the card would be, and every line of code would keep the old name. It names the first such line,
    so the caller declares the field where the object is built, or with a type hint in the class's body, and renames it
    again."""

    def __init__(self, oclass: "OoadClass", member: str, at: str) -> None:
        super().__init__(
            f"cannot rename {member} of {oclass.name}: its code names it at {at}, but declares it nowhere a read finds a member "
            "(a field the constructor, or an operation the constructor calls, assigns, or one declared in the class's body), so "
            "only the card would be renamed and the code would keep the old name; declare it there and rename it again"
        )
        self.member = member


def _after_its_kind(members: list, member: "Property | Operation") -> list:
    """members with member put just after the last of them of its own kind, public or private; a public member with no
    public one before it goes before the first private one, and a private one with none goes last, so the public
    members stay before the private ones."""
    private = is_private_member(member)
    kind = [at for at, each in enumerate(members) if is_private_member(each) == private]
    if kind:
        at = kind[-1] + 1
    else:
        at = len(members) if private else next((at for at, each in enumerate(members) if is_private_member(each)), len(members))
    return [*members[:at], member, *members[at:]]


def path_parent(name: str) -> Optional[str]:
    """The path that holds a nested module path: `powers` for `powers/attack`; None at the top."""
    if "/" not in name:
        return None
    return name.rsplit("/", 1)[0]


def is_interface_name(name: str) -> bool:
    """True for I{Class} contract names (e.g. IShoppingCart)."""
    return len(name) > 1 and name[0] == "I" and name[1].isupper()


def interface_name_for(class_name: str) -> str:
    """Public seam name for a production type."""
    return class_name if is_interface_name(class_name) else f"I{class_name}"


def production_name_for(name: str) -> str:
    """Domain type name paired with an I{Class} contract."""
    return name[1:] if is_interface_name(name) else name


def example_extension_kind(name: str) -> str | None:
    """Return Fake|Isolated|Production when name is Fake{Type} / Isolated{Type} / Production{Type}."""
    for prefix in _EXAMPLE_EXTENSION_PREFIXES:
        rest = name[len(prefix) :]
        if name.startswith(prefix) and rest and rest[0].isupper():
            return prefix
    return None


def base_type_name_for(name: str) -> str:
    """Cart from FakeCart / IsolatedCart / ProductionCart / ICart / Cart."""
    kind = example_extension_kind(name)
    if kind:
        return name[len(kind) :]
    return production_name_for(name)


def companion_interface_name(class_name: str, known_names: Iterable[str]) -> str | None:
    """If class_name has a sibling I{Class} in known_names, return that name.

    Resolves production Class -> IClass and Fake|Isolated|Production{Type} -> I{Type}.
    """
    if is_interface_name(class_name):
        return None
    known = set(known_names)
    candidate = interface_name_for(class_name)
    if candidate in known:
        return candidate
    kind = example_extension_kind(class_name)
    if kind:
        iface = interface_name_for(base_type_name_for(class_name))
        if iface in known:
            return iface
    return None


@language_adapter(language="typescript")
@agent_toolset
class OoadClass(OoadNode):
    _semantic_type_name = "OoadClass"
    # A class card's paragraphs under its heading are its intent, which the graph keeps as its description.
    description_fact = "description"
    # Its moves of a member keep the class at its path: one orders its members, and the other's member is refused where
    # the class it goes to holds one of its name (*MemberNotMovable*).
    moves_keeping_paths = OoadNode.moves_keeping_paths | {"move_member_before", "move_member_to"}

    @mcp
    @agent_tool
    @persisted
    def move_before(self, other: OoadClass) -> OoadClass:
        """Move this class to just before other under the same parent in its markdown file, with every node headed
        under it, and answer it (``PersistentNode.moved_before``)."""
        return self.moved_before(other)

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> OoadClass:
        """Take this class and every node headed under it out of its markdown file and off the knowledge graph, and
        answer it (``PersistentNode.removed``)."""
        return self.removed()

    @mcp
    @agent_tool
    @persisted
    def edit_description(self, description: str) -> OoadClass:
        """Write description as the paragraphs under this class's heading in its markdown file, every other line as it
        was, and answer it (``PersistentNode.described``). Named by the code that declares it, its doc comment is
        written, by rendering its declaration through its language's adapter, and its card is left as it was: the card's
        paragraphs and the doc comment are two texts, and an edit of one never writes over the other
        (``writes_edit_in``)."""
        return self.described(description)

    @mcp
    @agent_tool
    @persisted
    def new_class_after(self, name: str, description: str = "") -> OoadClass:
        """Add a class called name, with description as its intent, just after this class's card in its markdown file,
        its card at the level of this one's as the markdown format writes a card (``MarkdownOoadClass.card_beside``),
        and answer it. A model document holds each class it adds where a read of the document holds a class no code
        declares (``ModelDocuments.holder_of``): under the folder the document describes, else the practice's root,
        whichever folder the code of this class is in. Under that folder, not under this class's parent, which is the
        folder of its code or another file's node, so an add beside any card of a module's model document is written
        (card 68ad8c8d44f3); where code declares the class already, it is held once, at the path the code gives it
        (``_joined_with_code``); where none does, it is declared in a file named for it in the folder of this class's
        code (``_declared_in_own_file``). Named by the code that declares it, the new class is declared just after it in
        that code, description its doc comment, and held beside it, at the path the code gives it (``_declared_after``)."""
        if Format(self.lines_format).is_code:
            return self._declared_after(name, description)
        markdown = type(self).kind_written_by(self._graph_node.practice.formats.adapter_class("markdown"))
        heading = self._own_heading_lines("add")
        lines = markdown(name, 1, intent=description.strip()).card_beside(heading.text[0])
        holder = self._graph_node.practice.reading.model_documents.holder_of(self.change_file)
        if not self._declared_in_code(name) and not self._declared_in_own_file(name, description):
            self._declared_in_code_too(name, description)
        return self._joined_with_code(self._taken_in(heading, lambda: heading.put_after(lines), holder))

    def _declared_in_code(self, name: str) -> bool:
        """Whether code the graph holds declares a class called name, the code under the folder the document describes
        that declares it read first, for a graph opened by names (*ClassReferences* ``declaring_files_read``)."""
        node = self._graph_node
        ClassReferences(node, self._source_root, self.persisted_on).declaring_files_read(PurePosixPath(self.change_file).parent.parent.as_posix(), name)
        in_graph = node.practice.reading.in_graph
        return any(each.name == name and Format.from_extension(Path(each.source.file).suffix).is_code for each in in_graph.nodes("OoadClass"))

    def _declared_in_code_too(self, name: str, description: str) -> None:
        """Declare a class called name just after this class in the code that declares it, in each active code format
        that does, as ``_declared_after`` declares one, and have the graph take it beside this class, so the card
        written next is joined to it (``_joined_with_code``): an add on a module's model card left its code without
        the class, which new_member writes in both (card 5ccdc8d8fc57)."""
        node = self._graph_node
        for format, place in node.places.items():
            writing = {fidelity.name for fidelity in self.fidelities_writing_in(format)} if Format(format).is_code else set()
            if not any(each.fidelity in writing for each in self.fidelity_formats_on(format)):
                continue
            written = self._written_by(format)
            lines = written.declaration_lines(self.persisted_on.file_texts, None if place.file == node.source.file else place)
            declared = written.declared_beside(name, description, self._formats_writing(format).adapter_class(format))
            parent = node.practice.reading.in_graph.edge_index.direct_parent(node)
            if MovedInGraph(node.practice.reading.in_graph, place.file).added_at(lines.put_after(declared), parent) is None:
                lines.taken_back()
                raise OwnLinesNotWritten(self, "add")

    def _joined_with_code(self, added: Node) -> Node:
        """The one node the graph holds added by, a class whose card was just written: where code it holds declares a
        class of that name already, the card is read again, which joins the two as any read of the file does
        (*DescribedClasses*), so the class is not held twice and is answered at the path its code gives it. A graph
        opened by names reads first the code under the folder the document describes that declares it."""
        in_graph = added.practice.reading.in_graph
        if not self._declared_in_code(added.name):
            return added
        self._read_from_files_again([self.change_file])
        self._added = next(
            node for node in in_graph.nodes("OoadClass") if node.name == added.name and any(place.file == self.change_file for place in node.places.values())
        )
        return self._added

    def _declared_after(self, name: str, description: str) -> OoadClass:
        """Declare a class called name, description its doc comment, just after this class in the code file its tools
        named it by, as its language's adapter writes a class (*CodeClass* ``declared_beside``), and have the graph
        take it under the node holding this class, the folder of its code, as a read of the code does (``_taken_in``);
        answer it (card 5f6847ca70a3)."""
        format = self.lines_format
        written = self._written_by(format)
        lines = written.declaration_lines(self.persisted_on.file_texts, self._own_place)
        declared = written.declared_beside(name, description, self._formats_writing(format).adapter_class(format))
        node = self._graph_node
        return self._taken_in(lines, lambda: lines.put_after(declared), node.practice.reading.in_graph.edge_index.direct_parent(node))

    @mcp
    @agent_tool
    @persisted
    def new_member(self, declaration: str) -> OoadClass:
        """Add a property or an operation declaration writes, such as `position: int` or `append(change: NodeChange):
        NodeChange`, to this class's card in its markdown file, of the kind it names in braces, `{property}` for one
        code shows by a getter, `{classmethod}` or `{static}`: the card rendered again with the member by the
        markdown format's adapter over its own lines, every other line as it was, and the knowledge graph taking the
        member as the card now reads (``PersistentNode.rendered``, ``span_taken``); answer the class. The code that
        declares the class declares the member too, its declaration rendered again by its language's adapter
        (``writes_edit_in``); a class its tools named by that code takes the member there, and the graph reads the
        class's members again from it. A class its tools named by a file that takes no member
        (``takes_new_member``), a declaration that writes no member, one that file already declares, and one a class it
        extends declares, which the member added would hide, and a constructor setting a read-only property whose
        getter answers no one field, are refused before any line is written (*OwnLinesNotWritten*, *NoMemberWritten*,
        *MemberAlreadyHeld*, *MemberInherited*, *FieldBehindPropertyUnknown*)."""
        if not self.takes_new_member:
            raise OwnLinesNotWritten(self, "add")
        self.member_edits.refused_if_inherited(self.member_of(declaration), declaration)
        self.member_edits.refused_if_field_unknown(self.member_of(declaration))
        self._refused_if_card_lists_none()
        return self.rendered("new_member", declaration=declaration)

    @property
    def takes_new_member(self) -> bool:
        """Whether the file its tools named it by takes a new member on its own lines: its card, or the code that
        declares it."""
        return self.span_is_card or Format(self.lines_format).is_code

    @classmethod
    @tool_subject
    def load(cls, file: str, read_path: str, *, call: ToolCall) -> PersistentNode:
        """The class at read_path, as ``PersistentNode.load`` finds it. A path that names none in a model document is
        refused once the graph has read the code that declares the classes the document cards: a class is held at the
        path its code gives it, so the refusal names that path, never the card's own, which an edit would write on the
        card alone. Only the code declaring a class of the path's last part that the document cards is read: a path the
        document cards no class of, as the old path of a class renamed since, which an edit's write in its other formats
        looks for first, read every code file of the document's cards, 0.7 s of a class's 5 s rename (card
        70f94bcaf3b0)."""
        try:
            return super().load(file, read_path, call=call)
        except PersistentNodeNotFound:
            graph = call.session.session_graph.graph
            if not graph.reads.opened_by_names or not file.endswith(MODEL_DOCUMENT_ENDING):
                raise
            reading, document = graph.practices.of(OoadClass.practice_class).reading, call.session.paths.path_named(file)
            named = Name(read_path.rsplit("/", 1)[-1]).kebab
            carded = {Name(found.name).kebab for found in reading.names_in_text.of(document)}
            unread = reading.code_of_cards(document.parent.parent, {named}) if named in carded else []
            if not unread:
                raise
            graph.reads.open_files(unread)
        return super().load(file, read_path, call=call)

    def member_of(self, declaration: str) -> "Property | Operation":
        """The member declaration writes, as this class's format writes a member; a format's class says how, and a
        class no format's class writes refuses the addition (*OwnLinesNotWritten*)."""
        raise OwnLinesNotWritten(self, "add")

    @mcp
    @agent_tool
    @persisted
    def set_stereotypes(self, stereotypes: list[str]) -> OoadClass:
        """Mark this class with stereotypes, such as Value Object, in place of the ones it has: its card and its
        declaration rendered again by each format's adapter, and answer it (``PersistentNode.rendered``)."""
        return self.rendered("set_stereotypes", stereotypes=list(stereotypes))

    @mcp
    @agent_tool
    @persisted
    def set_bases(self, bases: list[str]) -> OoadClass:
        """Give this class bases as the classes it extends, in place of the ones it has: its card and its declaration
        rendered again by each format's adapter, and answer it (``PersistentNode.rendered``)."""
        return self.rendered("set_bases", bases=list(bases))

    @mcp
    @agent_tool
    @persisted
    def remove_member(self, member: str) -> OoadClass:
        """Take the property or operation at member, its path as the knowledge graph holds it, off this class: its card
        and its declaration rendered again without it by each format's adapter, and answer the class
        (``PersistentNode.rendered``)."""
        return self._member_rendered("remove_member", member=member)

    @mcp
    @agent_tool
    @persisted
    def rename(self, name: str) -> OoadClass:
        """Call this class name, on its card, where its code declares it, and wherever other code and other cards name it;
        answer the class. Each line that still writes the old name, such as a comment, a string or the words of a page,
        stays as it is and is named in the answer (``mentions_left``): look at each. Refused before any line is written
        when a file that names the class means something else by name already, another import, a class or a local of its
        own (*ClassNotRenamable*), and when one cannot be read (*UnreadableSource*)."""
        self.refused_if_not_renamable(name)
        return super().rename(name)

    def refused_if_not_renamable(self, name: str) -> None:
        """Refuse to call this class name, before any line is written, when a code file that names it cannot be read
        (*UnreadableSource*) or means something else by name (*ClassNotRenamable*)."""
        references = self.references
        for format in references.code_formats:
            references.lines_renamed(format, self.name, name, self.code_references_in(format))

    @mcp
    @agent_tool
    @with_overrides
    @persisted
    def rename_member(self, member: str, name: str) -> OoadClass:
        """Call the property or operation at member, its path as the knowledge graph holds it, name: its card and its
        declaration rendered again with the member's new name by each format's adapter, and each place in code that calls
        or reads it on an object of this class, in its own class or any other file, as the graph's edges to it keep them
        (*ClassReferences* ``callers_of``), written with name; answer the class (``PersistentNode.rendered``). The
        member it overrides in a class this one extends, and every override of either, are renamed with it, with their
        callers, each on its own class's card and in its code, since an override of another name overrides nothing. A call
        on an object whose class the code does not say, such as a parameter with no type hint, is left as it is and
        named in the answer (``calls_left_alone``), so it is looked at before it fails; so is a member of
        the same name in a class whose base the code does not say. The name another member of the class, or of a class it
        extends or that extends it, has is refused (*MemberNotRenamable*), and so is the path another member has,
        `check_in` for `_check_in`; a path two members answer to, `.../check-in` for both, is refused naming each
        (*MemberPathShared*), since the rename would reach whichever the graph lists first (issue 306). A field is declared where the class's body
        declares it, where its constructor assigns it, or where an operation the constructor calls assigns it; one the
        class's code names on its own object but declares nowhere else, such as a field an operation assigns later, is
        refused before any line is written (*MemberNotDeclaredInCode*), since only its card would be renamed."""
        held = self._member_at(member)
        self.member_edits.refused_if_related_changed()
        self.member_edits.refused_if_name_taken(held, name)
        self.member_edits.refused_if_not_declared_in_code(held)
        references = self.references
        # Found before any line is written, by the members as the code still names them.
        callers, old = references.callers_of(self._in_code(held), name), held.name
        overrides = callers.overrides.members[1:] if callers is not None else []
        if callers is not None:
            self.member_edits.refused_if_overrides_taken(callers.overrides, name)
        cards = CardCalls(references, [held, *(each for each in (callers.overrides.members if callers is not None else []) if each is not held)])
        names_left = self._names_to_find(references, old, callers, cards)
        # By the class that declares each, since a file read again as the callers are written replaces the nodes.
        self._overrides_left = [(callers.overrides.declaring(each).node_id, each.path) for each in overrides]
        # The callers the code format writes once the card is (``_rendered_in``), found already, kept on the graph's node
        # that format writes too: searching the code for them again took 6 s of a 13 s rename of a common name (card 6016e7e26b03).
        writes_callers = Format(self.lines_format).is_code or overrides
        self._graph_node.__dict__["_callers_found"] = None if writes_callers else callers
        renamed = self._member_rendered("rename_member", member=member, name=name)
        if writes_callers:
            self._read_once_written(references.callers_renamed(callers, old, name))
        self._cards_left_naming = cards.renamed(name, self._writes_cards)
        self._read_once_written(cards.files_written)
        renamed._calls_left_alone = callers.left_alone if callers is not None else []
        renamed._names_left = names_left
        return renamed

    @persisted
    def rename_override(self, member: str, name: str) -> OoadClass:
        """Call the member at member, its path as the knowledge graph holds it, name, as the member it overrides, or that
        overrides it, was just renamed with the callers of both (``rename_member``); answer the class."""
        return self._member_rendered("rename_override", member=member, name=name)

    def names_left_found(self) -> None:
        """Find where the name a rename of this class or of a member took away is still written, once everything the
        rename writes is (``mentions_left``)."""
        left = self.__dict__.pop("_names_left", None)
        if left is not None:
            self._mentions_left = left.told([*self.calls_left_alone, *self.cards_left_alone])

    def overrides_renamed(self, name: str) -> None:
        """Rename the members just renamed here overrides or is overridden by, each an edit of its own class; then have
        the graph read again every file that declares, cards or calls one of them, since a call through the base is a call
        of each override too, which only a read once they all have the new name links."""
        overrides = self.__dict__.pop("_overrides_left", [])
        if not overrides:
            return
        files = [*self.renamed_files_taken(), *self._files_written_in]
        for declaring, path in overrides:
            node = self.persisted_on.node(declaring)
            overriding = OoadClass.from_graph_node(node, node.practice, node.source.file)
            # A field its constructor assigns is renamed already where the read of the callers written holds it anew.
            if not overriding._member_held(path):
                continue
            renamed = overriding.rename_override(path, name)
            self._cards_left_alone = [*self.cards_left_alone, *renamed.cards_left_alone]
            files += renamed._files_written_in
        self._read_from_files_again(list(dict.fromkeys(files)))

    @property
    def _files_written_in(self) -> list[str]:
        """The files the class is declared in and carded in, by their paths from the project."""
        return list(dict.fromkeys(place.file for place in self._graph_node.places.values()))

    @property
    @data_field
    def calls_left_alone(self) -> list[str]:
        """After a member is renamed, each line of code that names it on an object the code does not say the class of,
        left with the old name: `work/use.py line 6: job.run()`. Look at each, and write the new name where the object
        is of this class. Empty after any other edit."""
        return self.__dict__.get("_calls_left_alone", [])

    @property
    @data_field
    def cards_left_alone(self) -> list[str]:
        """After an edit its card writes, each line that a second card of the class, in the same document or another,
        writes as it was before: `work/.context/job-model.md line 8: + run(): None` for a member edited, renamed or
        taken off, the card's heading for any other. Every card of the class in its module's model documents is one of
        its places (``Node.all_places``), and an edit writes each of them, so a second card is named only when the
        graph did not read it as the class's. A card that writes the member with no
        `------` above it lists no members, so no edit writes it, and that line is named too: put a `------` line above
        it. After the class is renamed, each line of another class's card that names it by the old name and that the
        graph links to no class too, such as `desk/.context/desk-model.md line 6: + last: OrderLine`; after a member is,
        each call of it on a card whose class the card does not say. Empty when the edit left none."""
        return self.__dict__.get("_cards_left_alone", [])

    @property
    @data_field
    def mentions_left(self) -> list[str]:
        """After the class or a member is renamed, each code file, under any ending, and each markdown document that
        names the class or its module and still writes the old name, with its lines and the first of them, such as
        `desk/use.py lines 4, 9: getattr(line, "total")`, but for those ``calls_left_alone`` and ``cards_left_alone``
        tell and those that mean another class. Look at each and write the new name where it means this class; the files
        where the name is a word of a sentence alone come last, then, after a member is, those that never name the class and
        write the name as text, `"total" in files that never name Line: c/get.py line 2`, as one that asks for a fact or a
        tool by it does, or a field of a JSON file. A script project's config that could not be read is
        named first, since no import through its aliases was followed. After the class is moved to another file, each line
        that still takes it from the old one, `tools/use.py line 3: from ledger import Ledger`. Empty after any other edit."""
        return self.__dict__.get("_mentions_left", [])

    def persist(self, change: NodeChange, made: Any, replaying: bool = False) -> Any:
        """Keep change and make it as every node does, then say which other cards of the class it left as they were
        (``cards_left_alone``), and where a rename or a move of the class left its name (``mentions_left``)."""
        names_left = NamesLeft(self.references, change.node_name, [change.node_name], {}) if change.operation == "rename" and not replaying else None
        if change.operation in ("rename", "rename_member"):
            self._cards_linked()
        # The other card still lists a member the edit names by the name it has before the edit, and is the class's until
        # a rename is written, after which the graph reads it as a class of its own.
        index, path = self._graph_node.practice.reading.in_graph.edge_index, change.arguments.get("member", "")
        named = next((edge.child.name for edge in index.leaving(self._graph_node) if edge.child.type in _MEMBER_KINDS and edge.child.path == path), "") if path else ""
        is_told = change.operation in _CARD_EDITS and not replaying
        other_cards = self.references.other_cards(change.node_name, named) if is_told else []
        # A card that writes the member above its sections is left as it is, since it is read as listing none.
        if is_told and (named or change.operation == "new_member"):
            other_cards = [*self.references.listed_above_sections(named)[: None if named else 1], *other_cards]
        left = next((place.file for place in self.references.code_places.values()), "") if change.operation == _MOVE_TO and not replaying else ""
        imports_left = ImportsLeft(self.references, change.node_name, left) if left else None
        # What the code of each file names is kept for one edit alone, its writes put off until after it included: it is
        # worked out from the other files too.
        self._graph_node.__dict__.pop("_names_read", None)
        answer = super().persist(change, made, replaying)
        edited = self._edited
        if is_told and isinstance(edited, OoadClass):
            edited._cards_left_alone = [*other_cards, *(line for node in {id(self): self, id(edited): edited}.values() for line in node.__dict__.pop("_cards_left_naming", []))]
        if names_left is not None and isinstance(edited, OoadClass):
            for node in {id(self): self, id(edited): edited}.values():
                names_left.settle(node.__dict__.pop("_cards_of_others", {}))
            edited._names_left = names_left
            edited.names_left_found()
        elif imports_left is not None and edited is not self and isinstance(edited, OoadClass):
            edited._mentions_left = imports_left.told(next(place.file for place in edited.references.code_places.values()))
        elif change.operation == "edit_member" and not replaying and isinstance(edited, OoadClass):
            edited.names_left_found()
        return answer

    @property
    def told_with_answer(self) -> dict[str, list[str]]:
        """The lines of code a member rename left with the old name, those of other cards an edit left as they were, and
        every other mention of the old name, told for each edit of a batch too."""
        left = {"calls_left_alone": self.calls_left_alone, "cards_left_alone": self.cards_left_alone, "mentions_left": self.mentions_left}
        return {name: lines for name, lines in left.items() if lines}

    def _in_code(self, member: "Node") -> "Node":
        """The member as the class's code declares it; itself when no code does."""
        return next((each for each in self._code_members() if each.name == member.name), member)

    def _rendered_in(self, format: str, change: NodeChange) -> bool:
        """Write change in format, as the base node does; a member renamed on the class's card has its callers in
        format's code renamed with its declaration there, so no code calls a name before a class declares it. The callers
        are written first: one that cannot be leaves the member on the graph by the name its code has, which
        ``graph.synch`` finds the callers by when it writes the change again. A rename onto the name another member
        declared in format has is refused before anything is written (``refused_if_written_onto_another``)."""
        if change.operation == "rename_member":
            old = change.named_before.get("member") or self._member_at(change.arguments["member"]).name
            self.member_edits.refused_if_written_onto_another(format, old, change.arguments["name"])
        if change.operation != "rename_member" or not Format(format).is_code:
            return super()._rendered_in(format, change)
        old = change.named_before["member"]
        declared = next((each for each in self._code_members() if each.name == old), None)
        found = self._graph_node.__dict__.pop("_callers_found", None)
        if found is not None and declared is not None and found.is_of(declared):
            callers = found
        else:
            callers = self.references.callers_of(declared) if declared is not None else None
        files = self.references.callers_renamed(callers, old, change.arguments["name"])
        if not super()._rendered_in(format, change):
            return False
        self._read_once_written(files)
        return True

    def references_renamed(self, format: str, old: str, new: str) -> None:
        """Write new in place of old wherever format's code names the class: each import of it, in every file that
        imports it, and each use an import gives that name, so no file is left naming a class its module no longer
        declares; and on each other class's card that names it (*CardReferences*); then have the graph read each code
        file written again, the one that declares the class among them, once every format has written the rename
        (``written_everywhere``)."""
        # The cards are written as the rename is made, before the code: its imports, and the graph's links read from them,
        # say which class a card means, and they name the class new once they are written.
        references = self.references
        # A code format written after the edit's own finds the class called new already, and its cards written.
        if self._graph_node.name == old:
            named = {file: lines for each in references.code_formats for file, lines in self.code_references_in(each).items()}
            cards = CardReferences(references, old, named)
            self._cards_left_naming = cards.renamed(new, self._writes_cards)
            self._cards_of_others = cards.others
            # A domain block's own document is read again by its rename, which goes on with the nodes it then holds.
            self._read_once_written([file for file in cards.files_written if self._is_clean_engineering or file != self.change_file])
        # A code format that neither declares the class nor holds a line an edge says names it has nothing to rename: a
        # Python class's rename searched the Python files again for TypeScript and JavaScript, 0.1 s of 1.5 s for the
        # class with the most arrows (card 80a52d31028f).
        named = self.code_references_in(format) if Format(format).is_code else {}
        if Format(format).is_code and (format in references.code_places or named):
            self._read_once_written(references.renamed(format, old, new, named))
            self._lines_written_kept(references.lines_written)

    @property
    def _is_clean_engineering(self) -> bool:
        """Whether the graph of Clean Engineering's own reading holds the class, rather than a practice's built on it."""
        return self._graph_node.practice.reading.practice.key == _CLEAN_ENGINEERING

    def _read_once_written(self, files: list[str]) -> None:
        """Keep files, which a rename wrote in one code format, for the graph to read again once every format chosen has
        written it in turn (``written_everywhere``)."""
        self._renamed_files = [*self.__dict__.get("_renamed_files", []), *files]

    def _lines_written_kept(self, written: dict[str, dict[int, tuple[str, str]]]) -> None:
        """Keep each line of code a rename of the class wrote, as it was and as it is, for the graph to hold the new name
        in place once every format chosen has written it (``written_everywhere``)."""
        kept = self.__dict__.setdefault("_renamed_lines", {})
        for file, lines in written.items():
            held = kept.setdefault(file, {})
            for at, (was, now) in lines.items():
                held[at] = (held.get(at, (was, now))[0], now)

    def took_over_from(self, edited: PersistentNode) -> None:
        """Take the code files a rename wrote too, and the lines it wrote there, for the graph to take once every format
        has written it: those of the node the edit was made on, once a read of its file changed by hand replaced the one
        in hand."""
        super().took_over_from(edited)
        made_on = edited._made_on if edited._made_on is not None else edited
        self._renamed_files = [*made_on.__dict__.get("_renamed_files", [])]
        self._renamed_lines = dict(made_on.__dict__.get("_renamed_lines", {}))

    def renamed_files_taken(self) -> list[str]:
        return self.__dict__.pop("_renamed_files", [])

    def written_everywhere(self, change: NodeChange) -> None:
        """Finish a rename of the class, or of one of its members, so what a class, a member or a parameter written in
        each code file the rename wrote says of the class, such as the base of a class that extends it, is what its code
        says. A class of Clean Engineering's own graph renamed takes its new name in place on each node a line written is
        in (*CodeNamesInPlace*), as the other cards naming it did when they were written (*CardReferences*), so the rename
        answers without reading those files again, which took 1.1 to 1.6 s of a 1 s budget (card 70f94bcaf3b0); any other
        rename has the graph read them again. Read before the class's own card is written, the code and the card would
        be two classes."""
        super().written_everywhere(change)
        if self.__dict__.get("_overrides_left"):
            # The files are read once each override has the new name too (``overrides_renamed``).
            return
        lines = self.__dict__.pop("_renamed_lines", {})
        if change.operation == "rename" and self._is_clean_engineering:
            self.renamed_files_taken()
            CodeNamesInPlace(self.references, NamesInPlace(change.node_name, change.arguments["name"]), lines).taken(self._graph_node)
        elif files := self.renamed_files_taken():
            # Its card is read with them: a member the card alone lists would else be left on the class by its old name.
            card = self._graph_node.places.get("markdown")
            self._read_from_files_again(list(dict.fromkeys([*files, *([card.file] if card is not None else [])])))
        # What each file's code names was read for this edit alone: held on the class's node after it, the syntax of
        # every file it read, a hundred thousand objects, stayed until the class's next edit (card 80a52d31028f).
        self._graph_node.__dict__.pop("_names_read", None)
        # An edit takes the decorators of the class and its members from its code in place, so their annotations are
        # linked again here, as a read of the file would link them (*AnnotationLinks*). Only Clean Engineering's reading
        # reads annotations: a class of a practice built on it, such as a DDD domain class, gets its links when Clean
        # Engineering reads its files, and DDD's reading has no code index to resolve a decorator with.
        if self._is_clean_engineering:
            AnnotationLinks(self._graph_node.practice.reading).link_again(self._graph_node)

    @property
    def _writes_cards(self) -> bool:
        """Whether an edit of the class is written on cards: markdown is active for it, or no session chooses formats."""
        return self.lines_format == "markdown" or not self.formats_active or "markdown" in self.formats_active

    @property
    def _names_read(self) -> dict:
        """What each file's code names as this edit has read it, kept on the class's node, which every format's model of
        the class stands on: a rename reads each file that names the class once to check it can be made, from its card's
        model, and again to write it, from its code's (*ClassReferences*)."""
        return self._graph_node.__dict__.setdefault("_names_read", {})

    @property
    def references(self) -> ClassReferences:
        """The places in other code that name this class or its members (*ClassReferences*)."""
        return ClassReferences(self._graph_node, self._source_root, self.persisted_on, self._names_read)

    @mcp
    @agent_tool
    @persisted
    def edit_member(self, member: str, declaration: str, description: str = "") -> OoadClass:
        """Declare the property or operation at member, its path as the knowledge graph holds it, again as declaration
        writes it, such as `append(change: NodeChange, at: int = 0): NodeChange` or `position: int = 0`, its body, its
        notes and its decorators kept, on the class's card and in the code that declares it. What declaration leaves out
        stays as the member has it: its type, a parameter's type or default, its access (`+` or `-` before the name),
        and its kind, one of `{static}`, `{classmethod}`, `{property}`, `{setter}`, or `{instance}` for none of them; a
        parameter it leaves out is taken off, and so is a default written with nothing after its `=`. A parameter given
        another name is not renamed in the body. A member given another name leaves what calls it calling the old one,
        each line named in the answer (``mentions_left``): rename_member writes them too. description, when given, is written as its doc comment in code. Answer the class; a
        member the class does not hold (*MemberNotOnClass*), and a field declared as an operation or the other way
        (*MemberNotRedeclarable*), are refused before any line is written."""
        from cdd_guidance.practices.clean_engineering.model.member_declaration import MemberDeclaration

        held, declared = self._member_at(member), MemberDeclaration.read(declaration, description)
        if declared.name != held.name:
            # Only a new name is judged against other classes' members; a description or a signature decides nothing
            # from them, so their code is not read (card adbdfb982e64).
            self.member_edits.refused_if_related_changed()
        self.member_edits.redeclared(held, declared)
        old, names_left, callers = held.name, None, None
        if declared.name != old and not {old, declared.name} & {self.name, *CONSTRUCTOR_NAMES}:
            references = self.references
            callers = references.callers_of(self._in_code(held), declared.name)
            names_left = self._names_to_find(references, old, callers, CardCalls(references, [held]))
        edited = self._member_rendered("edit_member", member=member, declaration=declaration, description=description)
        edited._names_left = names_left
        if callers is not None:
            # Their calls name no member of the class any more, or one it inherits, as a read of them says.
            edited._renamed_files = [references.relative(file) for file in callers.places if references.has_read(file)]
        return edited

    def _names_to_find(self, references: ClassReferences, old: str, callers: "MemberCallers | None", cards: CardCalls) -> NamesLeft:
        """What finds where old, a member's name an edit is about to take away, is still written once it is made, the
        calls callers and cards say are of another class's left out."""
        settled = callers.settled if callers is not None else {}
        for document, lines in cards.others.items():
            settled.setdefault(document, set()).update(lines)
        return NamesLeft(references, old, [self.name, *(callers.owners if callers is not None else [])], settled, callers.code_index if callers is not None else None)

    @mcp
    @agent_tool
    @persisted
    def move_member_before(self, member: str, other: str) -> OoadClass:
        """Write the property or operation at member just before the one at other, each named by its path as the
        knowledge graph holds it, on the class's card, in the concept other serves, and in the code that declares it,
        its body and the comments above it as they stand; answer the class. A property is moved only before a property
        and an operation only before an operation (*MemberNotMovable*)."""
        self.member_edits.moved_before(self._member_at(member), self._member_at(other))
        return self._member_rendered("move_member_before", member=member, other=other)

    @mcp
    @agent_tool
    @persisted
    def move_member_to(self, member: str, to: str) -> OoadClass:
        """Move the property or operation at member to the class at the path to, as the knowledge graph holds it, after
        that class's last member of its kind: off this class's card and code and onto the other's, its body and the
        comments above it as they stand, and answer this class. What the body reads of this class through `self` or
        `this`, and the calls other code makes of it, are written by hand. A class that already holds a member of its
        name, or that no code of the member's language declares, is refused before any line is written
        (*MemberNotMovable*)."""
        self.member_edits.moved_to(self._member_at(member), to)
        return self._member_rendered("move_member_to", member=member, to=to)

    @mcp
    @agent_tool
    def new_parameter(self, member: str, declaration: str, before: str = "") -> OoadClass:
        """Add the parameter declaration writes, such as `at: int = 0`, to the operation at member, its path as the
        knowledge graph holds it, just before the parameter called before, else last, by declaring the operation again
        (``edit_member``), and answer the class."""
        return self.edit_member(member, self.member_edits.with_parameter(self._member_at(member), declaration, before))

    @mcp
    @agent_tool
    def remove_parameter(self, member: str, parameter: str) -> OoadClass:
        """Take the parameter called parameter off the operation at member, its path as the knowledge graph holds it, by
        declaring the operation again without it (``edit_member``), and answer the class. The body is written by hand."""
        return self.edit_member(member, self.member_edits.without_parameter(self._member_at(member), parameter))

    @mcp
    @agent_tool
    @persisted
    def new_relationship(self, member: str, kind: str, cardinality: str = "") -> OoadClass:
        """Mark the property at member, its path as the knowledge graph holds it, as the relationship kind,
        `composition`, `aggregation` or `association`, to the class its type names, with cardinality, such as `1..*`:
        `+ << composition >> lines: list[Line]` on the class's card, and a comment above the property in code; answer the
        class. To lead it to another class, declare the property's type again (``edit_member``). An operation, and a
        property already marked, are refused before any line is written (*ClassPartNotEditable*)."""
        return self._part_rendered("new_relationship", member=member, kind=kind, cardinality=cardinality)

    @mcp
    @agent_tool
    @persisted
    def edit_relationship(self, member: str, kind: str = "", cardinality: str = "") -> OoadClass:
        """Mark the property at member, one already marked a relationship, as kind and with cardinality in place of what
        it has, what is left empty staying as it is; answer the class (``new_relationship``)."""
        return self._part_rendered("edit_relationship", member=member, kind=kind, cardinality=cardinality)

    @mcp
    @agent_tool
    @persisted
    def remove_relationship(self, member: str) -> OoadClass:
        """Take the relationship mark and the cardinality off the property at member, which stays a property of its type;
        answer the class (``new_relationship``)."""
        return self._part_rendered("remove_relationship", member=member)

    @mcp
    @agent_tool
    @persisted
    def new_invariant(self, member: str, text: str) -> OoadClass:
        """Write text as a rule the property or operation at member, its path as the knowledge graph holds it, keeps,
        after those it has: a `//` line under it on the class's card, and a comment above a property in code. An
        operation's code is left as it is, since its body is to keep the rule, not to repeat it; answer the class. A rule
        it keeps already is refused before any line is written (*ClassPartNotEditable*)."""
        return self._part_rendered("new_invariant", member=member, text=text)

    @mcp
    @agent_tool
    @persisted
    def edit_invariant(self, member: str, invariant: str, text: str) -> OoadClass:
        """Write text in place of invariant, the words of a rule the property or operation at member keeps, on the
        class's card and in the code's comment that says it, when one does; answer the class (``new_invariant``)."""
        return self._part_rendered("edit_invariant", member=member, invariant=invariant, text=text)

    @mcp
    @agent_tool
    @persisted
    def remove_invariant(self, member: str, invariant: str) -> OoadClass:
        """Take invariant, the words of a rule the property or operation at member keeps, off it; answer the class
        (``new_invariant``)."""
        return self._part_rendered("remove_invariant", member=member, invariant=invariant)

    @mcp
    @agent_tool
    @persisted
    def new_concept(self, name: str, members: list[str], rest: str = "") -> OoadClass:
        """Gather members, the paths of properties and operations of this class, under a new concept called name, the
        part of its responsibility they serve: a `// Name` line above them on the card, and a `concept: Name` comment in
        code; answer the class. A class writes its concepts once its members serve two, so on one that has none yet,
        rest names the concept its other members serve; left out there, the edit is refused before any line is written
        (*ClassPartNotEditable*). Code that names none of the concepts its card has is left as it is."""
        return self._part_rendered("new_concept", name=name, members=members, rest=rest)

    @mcp
    @agent_tool
    @persisted
    def rename_concept(self, concept: str, name: str) -> OoadClass:
        """Call concept, a concept of this class by its path or its name, name, over the members it gathers and in the
        responsibility bullet of its description that opens with the old name; answer the class (``new_concept``)."""
        return self._part_rendered("rename_concept", concept=concept, name=name)

    @mcp
    @agent_tool
    @persisted
    def group_member(self, concept: str, member: str) -> OoadClass:
        """Move the property or operation at member under concept, a concept of this class by its path or its name, and
        off the one it serves; answer the class (``new_concept``)."""
        return self._part_rendered("group_member", concept=concept, member=member)

    @mcp
    @agent_tool
    @persisted
    def remove_concept(self, concept: str) -> OoadClass:
        """Take concept, a concept of this class by its path or its name, off it: the members it gathers stay, serving
        none. A class left with one concept writes none. Answer the class (``new_concept``)."""
        return self._part_rendered("remove_concept", concept=concept)

    def refused_before_logging(self, edit: str, arguments: Mapping[str, Any]) -> None:
        """Refuse edit, an edit of what the class says of its members (``PART_EDITS``), before it is kept in the change
        log, when the class its own file writes would not take it (``_part_checked``), such as a concept renamed to the
        name another of its concepts has; nothing for any other edit."""
        if edit in PART_EDITS:
            self._part_checked(edit, {**arguments, "named_before": self.names_before_edit(edit, dict(arguments))})

    def _part_rendered(self, operation: str, **arguments: Any) -> OoadClass:
        """Make operation, an edit of what the class says of its members (*ClassParts*), in each format, once the class
        its own file writes takes it."""
        arguments["named_before"] = self.names_before_edit(operation, arguments)
        self._part_checked(operation, arguments)
        return self.rendered(operation, **arguments)

    def _part_checked(self, operation: str, arguments: dict[str, Any]) -> None:
        """Refuse operation, an edit of what the class says of its members, its arguments naming each member as it was
        before the edit (``named_before``), when the class its own file writes, or its card where that keeps the part,
        does not take it (*ClassPartNotEditable*); no line is written."""
        read, card = self.as_written(), None if self.span_is_card else self.on_its_card()
        if operation in INVARIANT_EDITS:
            self._checked_where_kept(operation, arguments, read, card)
        elif operation in RELATIONSHIP_EDITS:
            # A property its code shows by a getter keeps its relationship on its card alone.
            kept = next((each for each in (read, card.as_written() if card is not None else None) if each is not None and not ClassParts(each).holds_relationship_edit(arguments)), read)
            ClassParts(kept).made(operation, arguments)
        else:
            ClassParts(card.as_written() if operation in CONCEPT_EDITS and not read.concepts and card is not None else read).made(operation, arguments)

    def _checked_where_kept(self, operation: str, arguments: dict[str, Any], read: OoadClass, card: OoadClass | None) -> None:
        """Refuse an edit of an invariant that neither read, the class as the file its tools named it by writes it, nor
        card, its class card when that is another file, writes: code writes a rule as a comment only where somebody
        wrote it as one (``ClassParts.holds_invariant_edit``), so the one that writes it is the one checked."""
        places = [ClassParts(each) for each in (read, card.as_written() if card is not None else None) if each is not None]
        taking = next((each for each in places if not each.holds_invariant_edit(operation, arguments)), None)
        # A rule the member keeps already, or one it does not keep, is refused by the class that says so.
        (taking or places[0]).made(operation, arguments)
        if taking is None:
            raise ClassPartNotEditable(self, operation, f"no class card lists {arguments['named_before']['member']}, and its code is to keep a rule in its body, not in a comment: add it to the card first")

    def on_its_card(self) -> OoadClass | None:
        """This class named by its card; none for a class only code declares."""
        return self.member_edits.class_at(self._graph_node.path, "markdown")

    def as_written(self) -> OoadClass:
        """This class as the file its tools named it by writes it, read from its lines there by its format's adapter."""
        lines = self.span_lines_edited(self.persisted_on.file_texts, self._own_place, "edit_member")
        read = self.span_read(lines.text, self._formats_writing(self.lines_format).adapter_class(self.lines_format)) if lines is not None else None
        if read is None:
            raise OwnLinesNotWritten(self, "read")
        return read

    def linked_by_name(self, arguments: dict[str, Any]) -> dict[str, Any]:
        """arguments of an edit of a dependency, each class it names by a path or a link named as the arrow names it;
        arguments as given for links of another relation, or written another way, which their paths name."""
        links = self.link_fields[arguments["relation"]]
        if not self._links_read_from_file(arguments):
            return arguments
        return {name: links.by_name(self, value) if name in ("target", "old", "new") else value for name, value in arguments.items()}

    def _links_read_from_file(self, arguments: dict[str, Any]) -> bool:
        """Whether the links of the relation an edit names are the arrows to the classes this class acts on
        (*DependencyLinks*), which the graph takes by reading the class's files again; links written another way are
        taken as every node's are (``PersistentNode.span_taken``)."""
        return isinstance(self.link_fields.get(arguments["relation"]), DependencyLinks)

    def _member_rendered(self, operation: str, **arguments: str) -> OoadClass:
        """Make operation, an edit of a member this class holds, in each format (``PersistentNode.rendered``), each
        member it names kept by the name it has before the edit."""
        arguments = self._paths_held(operation, arguments)
        self._refused_if_card_lists_none(self._member_at(arguments["member"]).name)
        return self.rendered(operation, named_before=self.names_before_edit(operation, arguments), **arguments)

    def _refused_if_card_lists_none(self, member: str = "") -> None:
        """Refuse an edit of member, or of one to be added, named by this class's card, when the card writes it, or any
        other, with no `------` above it (*CardListsNoMembers*)."""
        listed = self.references.listed_above_sections(member) if self.span_is_card else []
        if listed:
            raise CardListsNoMembers(self, listed[0])

    @property
    def member_edits(self) -> Any:
        """The edits of its members that keep the member (*MemberEdits*)."""
        from cdd_guidance.practices.clean_engineering.model.member_edits import MemberEdits

        return MemberEdits(self)

    def _span_rendered(self, format: str, place: Location | None, operation: str, arguments: dict[str, Any], logged: bool = False) -> bool:
        """Write operation's edit in format, as the base node does; an edit of a member is written in
        code on the member's own lines, every other line as a person wrote it, and a member moved to another class on
        both classes (*MemberEdits*); bases given in code are written with the import each needs (*BaseImports*)."""
        if operation == "set_bases" and Format(format).is_code:
            return self._bases_written_in_code(format, place, arguments, logged)
        if operation == "set_stereotypes" and Format(format).is_code:
            return self._stereotypes_written_in_code(format, place, arguments, logged)
        if operation == "move_member_to":
            return self.member_edits.handed_over(format, place, arguments, logged)
        if operation in _MEMBER_EDITS and Format(format).is_code:
            return self.member_edits.written_in_code(format, place, operation, arguments, logged)
        grouped = self.member_edits.grouped_in_code(format, place, arguments) if operation == "group_member" and Format(format).is_code else None
        if grouped is not None:
            return grouped
        return super()._span_rendered(format, place, operation, arguments, logged)

    def _bases_written_in_code(self, format: str, place: Location | None, arguments: dict[str, Any], logged: bool) -> bool:
        """Write the bases on the class's declaration in format's code, then import each base the code does not have
        from the one file of the project that declares it; a base declared in several files is refused before any line
        is written (*BaseNotImportable*)."""
        imports = BaseImports(self, format, place)
        modules = imports.modules_of(list(arguments["bases"]))
        return super()._span_rendered(format, place, "set_bases", arguments, logged) and imports.written(modules)

    def _stereotypes_written_in_code(self, format: str, place: Location | None, arguments: dict[str, Any], logged: bool) -> bool:
        """Write the stereotypes on the class's declaration in format's code, then import each decorator they are
        written as that the code does not have, from where the project imports it (*BaseImports*), as the class's bases
        are; a decorator the project neither declares nor imports is written without one (card 0a1680370efc:
        `@agent_toolset` was written with no import, so its package stopped importing)."""
        imports = BaseImports(self, format, place)
        modules = imports.modules_of(self._written_by(format).decorator_names(list(arguments["stereotypes"])))
        return super()._span_rendered(format, place, "set_stereotypes", arguments, logged) and imports.written(modules)

    def names_before_edit(self, operation: str, arguments: dict[str, str]) -> dict[str, str]:
        """The name of each member a member edit names by its path, as this class holds it before the edit; refused when
        the class holds no member at that path (*MemberNotOnClass*)."""
        if operation not in _HELD_MEMBER_EDITS and operation not in PART_EDITS:
            return {}
        named = {name: self._member_at(arguments[name]).name for name in ("member", "other") if name in arguments}
        if "members" in arguments:
            # A change keeps a list as JSON, and the edit itself is handed the list.
            members = json.loads(arguments["members"]) if isinstance(arguments["members"], str) else arguments["members"]
            named["members"] = members_named([self._member_at(path).name for path in members])
        return named

    @staticmethod
    def _renamed_to(arguments: dict[str, Any]) -> str:
        """The name a member edit gives the member it names: a rename's, or the one a declaration writes; empty for an
        edit that names it no other, which leaves it on the class under the name it has, or takes it off."""
        if "declaration" not in arguments or "member" not in arguments:
            return arguments.get("name", "")
        from cdd_guidance.practices.clean_engineering.model.member_declaration import MemberDeclaration

        return MemberDeclaration.read(arguments["declaration"]).name

    def _member_at(self, path: str) -> Any:
        """The graph's node of the property or operation of this class at path; refused when it holds none there
        (*MemberNotOnClass*), naming the path of each member it holds, and refused when more than one member answers to
        path, as `_check_in` and `check_in` do to `.../check-in` (*MemberPathShared*), naming each, since an edit would
        be made to whichever the graph lists first."""
        found = self._member_held(path)
        if found is None:
            raise MemberNotOnClass(self, path, [each.path for each in self._members_held()])
        # A field and the getter that shows it, or a member a card and its code each hold, are one name at one path.
        names = list(dict.fromkeys(each.name for each in sorted(self._members_held(), key=lambda each: each.source.start_line) if each.path == found.path))
        if len(names) > 1 and path.rpartition("/")[2] != found.name:
            raise MemberPathShared(self, path, names)
        return found

    def _member_held(self, path: str) -> Any:
        """The graph's node of the property or operation of this class at path, its last part spelled as the code writes
        the member's name or as the graph writes a path (`story_keys` or `story-keys`); none when it holds none there.
        Under this class's path, the member the code names by that last part comes first: `close` and `_close` are both
        at the path `.../close`, which tells them apart only by the name the code writes. Otherwise the path is matched
        as given, then with each `_` of its last part written `-`, never by a case conversion that drops a leading `_`
        or splits a camel case name, which would reach another member (card 60652a0c2601)."""
        under, _, last = path.rpartition("/")
        if not under:
            return None
        held = [each for each in self._members_held() if each.path.rpartition("/")[0] == under]
        spelled = f"{under}/{last.replace('_', '-')}"
        return next((each for each in held if each.name == last), None) or next((each for each in held if each.path in (path, spelled)), None)

    def change(self, operation: str, arguments: dict[str, Any]) -> NodeChange:
        """The change operation makes on this class, each member a member edit names by a path (``MEMBER_PATHS``) kept
        at the path the graph holds it by (``_paths_held``), so the change log and every replay of it name the member as
        the graph does, whichever way the call spelled its path."""
        return super().change(operation, self._paths_held(operation, arguments))

    def _paths_held(self, operation: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """arguments of a member edit (``_MEMBER_EDITS``, ``PART_EDITS``) with each member path it names
        (``MEMBER_PATHS``) the path the graph holds that member by; arguments of any other edit as given, since the
        `other` of a class's own move names another class. A path naming no member this class holds is left as given,
        for the edit to refuse naming it, and so is one naming a member that shares its path with another (`close` and
        `_close`), which only the name the call wrote tells apart."""
        if operation not in _MEMBER_EDITS and operation not in PART_EDITS:
            return arguments
        held = {name: self._member_held(arguments[name]) for name in MEMBER_PATHS if isinstance(arguments.get(name), str) and arguments[name]}
        return {**arguments, **{name: node.path for name, node in held.items() if node is not None and self._alone_at_its_path(node)}}

    def _alone_at_its_path(self, member: Any) -> bool:
        """Whether member is the only property or operation of this class at its path."""
        return sum(1 for each in self._members_held() if each.path == member.path) == 1

    def _members_held(self) -> list[Any]:
        """The graph's node of each property and operation of this class."""
        node = self._graph_node
        return [edge.child for edge in node.practice.reading.in_graph.edge_index.leaving(node) if edge.child.type in ("Property", "Operation")]

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a class: each edit its card and its declaration write is rendered through each
        format's adapter, a member added on its card declared in its code; a member taken off or renamed is rendered in
        the code that declares the class as the edit is made, the graph reading the class's members again from it
        (``_members_read_again``). Its description is written only in the file its tools named it by: its card's
        paragraphs and its code's doc comment are two texts, each written for its own reader, so an edit of one never
        writes over the other (card 9b7ac53f1672). A class added after it is written in the file its tools named it by
        alone, and drawn again: a class code declares needs no card, so a model markdown has nothing to write for it,
        and one left waiting there would hold back every later edit of markdown (card 1d714c1b67d9). Its move to another
        file is written in its code and on its card as it is made (*ClassMove*), so only the drawings take it after."""
        if edit == _MOVE_TO and format not in DRAWN_FORMATS:
            return EditWrite.NOTHING
        if edit in _MEMBER_EDITS and Format(format).is_code:
            return EditWrite.RENDERED
        if edit == "edit_description" and format != self.lines_format:
            return EditWrite.NOTHING
        if edit == "new_class_after" and format != self.lines_format and format not in DRAWN_FORMATS:
            return EditWrite.NOTHING
        if edit in _CLASS_EDITS_RENDERED or edit in PART_EDITS:
            return self._renders_in(format, edit)
        return super().writes_edit_in(format, edit)
    # Whether its own span in the file its tools named it by is its card, a heading and the lines under it, which the
    # graph reads it again from once an edit rendered it, and which a member is added on; a card's class says so.
    span_is_card: bool = False

    def span_edited(self, read: PersistentNode, operation: str, arguments: dict) -> None:
        """Make operation's edit on read, this class as a format's adapter read it from its card or its declaration:
        its stereotypes, bases or description given, or one of its members added, taken off or renamed."""
        if operation == "set_stereotypes":
            read.stereotypes = list(arguments["stereotypes"])
        elif operation == "edit_description":
            read.intent = arguments["description"].strip()
        elif operation == "rename":
            for constructor in [each for each in read.operations if each.name == read.name]:
                constructor.name = arguments["name"]
            read.name = arguments["name"]
        elif operation == "new_member":
            self.member_edits.refused_if_held(read, arguments["declaration"])
            read.member_put_on(read.member_of(arguments["declaration"]))
        elif operation == "set_bases":
            read.bases = list(arguments["bases"])
        elif operation in ("remove_member", *_MEMBER_RENAMES):
            self._member_edited(read, operation, arguments)
        elif operation in (*_KEPT_MEMBER_EDITS, *_HANDED_OVER):
            self.member_edits.made_on(read, operation, arguments)
        elif operation in PART_EDITS:
            ClassParts(read).made(operation, arguments)
        elif operation in LINK_EDITS and read.span_is_card:
            super().span_edited(read, operation, self.linked_by_name(arguments))
        elif operation in LINK_EDITS:
            return
        else:
            super().span_edited(read, operation, arguments)

    def span_holds_edit(self, read: PersistentNode, operation: str, arguments: dict) -> bool:
        """Whether read, this class as a format read it, is already as a member edit leaves it: it writes the member
        added by any name the graph reads as its own, the member taken off no longer, or the member renamed by its new
        name alone (``names_written``). A member is found by the
        local name the graph gives it, so one its format spells otherwise, `lastEntry` for `last_entry`, is still
        written. A rename whose old and new names read both lacks is held by a card, which lists no private member and so
        has nothing of it to write (``span_is_card``); code that writes neither is not held, but has nothing of it to write
        either, and is left as it is (*MemberEdits*). Code that names
        no concept has none to edit, as most code whose card gathers its members has not: only the first concepts of a
        class, which name the concept of every member (``new_concept`` with rest), are written there, and only when the
        code declares a member they name and another (``ClassParts.takes_first_concepts``): code that sets the
        properties named in its constructor alone declares none of them, and refused there, the edit held back every
        later edit of the file."""
        if operation in LINK_EDITS:
            return super().span_holds_edit(read, operation, self.linked_by_name(arguments))
        if operation in INVARIANT_EDITS:
            return ClassParts(read).holds_invariant_edit(operation, arguments)
        if operation in RELATIONSHIP_EDITS and ClassParts(read).holds_relationship_edit(arguments):
            return True
        if operation in CONCEPT_EDITS and not read.span_is_card and not read.concepts:
            return operation != "new_concept" or not ClassParts(read).takes_first_concepts(arguments)
        if operation == "new_member":
            return bool(self.member_edits.held_name(read, arguments["declaration"])) or bool(getattr(read, "members_above_divider", ()))
        if operation not in ("remove_member", *_MEMBER_RENAMES):
            return super().span_holds_edit(read, operation, arguments)
        named, renamed = arguments["named_before"]["member"], arguments.get("name")
        written = self.names_written(read)
        if Name(named).kebab in {Name(name).kebab for name in written if name != renamed}:
            return False
        return renamed is None or renamed in written or read.span_is_card

    def _own_span_holds(self, change: NodeChange) -> bool:
        """Whether its own lines are already as change leaves them, as the base node reads them; a replay of a member
        added, which names no part by its path, asks it too, so the replay of one already written refuses nothing."""
        if change.operation == "new_member":
            change = replace(change, named_before={"member": ""})
        return super()._own_span_holds(change)

    def names_written(self, read: PersistentNode) -> set[str]:
        """Each name read, this class as a format read it, writes a member by: its operations, the fields it declares or
        its constructor assigns (``held_fields``), and, once it writes a constructor, the class's name too, which a card
        calls the constructor by."""
        constructor = {self.name, *CONSTRUCTOR_NAMES} if any(read.is_constructor(each) for each in read.operations) else set()
        return {each.name for each in read.operations} | set(read.held_fields) | constructor

    def member_put_on(self, member: "Property | Operation") -> None:
        """Add member to this class, as a format reads it, unless it already declares a constructor, when member is one
        by any name, or a member at member's path
        under the class, as the code of a class declares an operation its card is only now given: then read is left as
        it was, so its format writes no line of it a second time. The member goes after the last member of its own kind,
        public before private (``_after_its_kind``), so a public operation is never written among the private ones, nor
        under a private operation's interaction lines (card 38c6fe1265d7). In a class whose members serve concepts, a
        member that serves none stands outside every group, last among its kind, where its code puts it too, never above
        the concepts with the class's identity (card 31664f1306fc)."""
        holds_constructor = self.is_constructor(member) and any(self.is_constructor(each) for each in self.operations)
        if holds_constructor or any(each.local_name == member.local_name for each in [*self.properties, *self.operations]):
            return
        if self.concepts and member.concept is None and not self.is_constructor(member):
            member.outside_groups = True
        if isinstance(member, Property):
            self.properties = _after_its_kind(self.properties, member)
        else:
            self.operations = _after_its_kind(self.operations, member)

    def _member_edited(self, read: PersistentNode, operation: str, arguments: dict) -> None:
        """Take off read, this class as a format read it, or rename the member the edit named by its path: the one read
        writes under the name the member had before the edit (``NodeChange.named_before``), the read members of one
        class each named once (``member_taken_off``, ``member_renamed``); refused when read writes none
        (*MemberNotOnClass*)."""
        named = arguments["named_before"]["member"]
        written = members_called(read, named)
        if not written:
            raise MemberNotOnClass(self, arguments["member"])
        for spelled in {each.name for each in written}:
            if operation == "remove_member":
                read.member_taken_off(spelled)
            else:
                read.member_renamed(spelled, self._as_spelled(spelled, named, arguments["name"]))

    @staticmethod
    def _as_spelled(spelled: str, named: str, renamed: str) -> str:
        """renamed as a format writes it that writes named, a private member such as `_words`, as spelled, without the
        underscore (`+ words(): int`): without it too; as it is in a format that writes named whole."""
        return renamed.lstrip("_") if named.startswith("_") and not spelled.startswith("_") else renamed

    def member_taken_off(self, name: str) -> None:
        """Take the property or operation called name off this class as a format reads it, and the constructor's
        parameter of a property's name with it, which sets it."""
        for constructor in self._constructors_setting(name):
            constructor.parameters = [each for each in constructor.parameters if each.name != name]
        self.properties = [each for each in self.properties if each.name != name]
        self.operations = [each for each in self.operations if each.name != name]

    def _constructors_setting(self, name: str) -> list["Operation"]:
        """The constructor, when a parameter of it sets the property called name; none for an operation's name."""
        is_property = any(each.name == name for each in self.properties)
        return [each for each in self.operations if is_property and self.is_constructor(each) and any(parameter.name == name for parameter in each.parameters)]

    def member_renamed(self, name: str, renamed: str) -> None:
        """Call the property or operation called name renamed, on this class as a format reads it, and the
        constructor's parameter that sets a property by that name too."""
        for parameter in [each for constructor in self._constructors_setting(name) for each in constructor.parameters]:
            parameter.name = renamed if parameter.name == name else parameter.name
        for each in [*self.properties, *self.operations]:
            if each.name == name:
                each.name = renamed

    def span_taken(self, moved: Any, operation: str, arguments: dict) -> None:
        """Have the knowledge graph take operation's edit: a member added, taken off or renamed on a class read from the
        card just rendered is read again with the class from the card (``MovedInGraph.read_again``), as a read of the
        file holds it; on a class code declares, named by its code, the members are read again from its code, just
        rendered (``_members_read_again``), and named by its card, a member added on the card is taken from the card
        (``_member_added``), while a member taken off or renamed is taken from the code once its format renders it there
        (``rendered_at``), or, with the code's format not active, from the card alone (``_card_member_edited``), the
        class warning that its code then differs (``_card_compared_with_code``); so is a member the code declares no
        longer, which no read of the code takes off the graph (issue #230). Any other edit gives its node the fact a read
        of the span gives it. The facts that compare the class with others are worked out again by the next read
        (``_compared_again``)."""
        with self._compared_again(operation, arguments):
            self._edit_taken(moved, operation, arguments)

    @contextmanager
    def _compared_again(self, operation: str, arguments: dict) -> Iterator[None]:
        """Have the next read work out again each fact that compares this class, or the one a member moves to, with the
        others, as operation changes them on the graph (*ComparedFacts* ``left_after``); a part or a link edit has the
        graph read its files itself."""
        if operation in PART_EDITS or operation in LINK_EDITS:
            yield
            return
        with self._compared_again_with(arguments["to"] if operation == "move_member_to" else ""):
            yield

    @contextmanager
    def _compared_again_with(self, other: str = "") -> Iterator[None]:
        """Have the next read work out again each fact that compares this class, and the one at other, a path, when
        named, with the others, when what changes within the block reaches what the fact is read from."""
        # The readings read this model, so they are imported once it is.
        from cdd_guidance.practices.clean_engineering.reading.compared_facts import ComparedFacts
        from cdd_guidance.practices.clean_engineering.reading.edited_classes import EditedClasses

        reading = self._graph_node.practice.reading
        if not isinstance(reading.in_graph.root, Node) or not self._is_clean_engineering:
            yield
            return
        edited = EditedClasses(reading.in_graph, [path for path in (self._graph_node.path, other) if path])
        yield
        change = edited.changed()
        if change is not None:
            ComparedFacts(reading).left_after(change)

    def _edit_taken(self, moved: Any, operation: str, arguments: dict) -> None:
        node = self._graph_node
        if operation in PART_EDITS or (operation in LINK_EDITS and self._links_read_from_file(arguments)):
            self._read_from_files_again([self.change_file])
        elif operation in LINK_EDITS:
            super().span_taken(moved, operation, arguments)
        elif operation not in _MEMBER_EDITS:
            super().span_taken(moved, operation, arguments)
        elif node.source.file == self.change_file and self.span_is_card:
            self._card_read_again(moved)
        elif not self.span_is_card:
            self._members_read_again(moved, arguments)
        elif operation == "new_member":
            self._member_added(self.member_of(arguments["declaration"]).name)
        elif not self._code_active or arguments["named_before"]["member"] not in {each.name for each in self._code_members()}:
            self._card_member_edited(operation, arguments)
        if operation == "move_member_to":
            self.member_edits.target_taken(arguments, self.lines_format)
        if self.span_is_card and node.source.file != self.change_file and operation in _MEMBER_EDITS and not self._code_active:
            self._card_compared_with_code(operation, arguments)

    @property
    def _code_active(self) -> bool:
        """Whether the format of the code that declares this class is active, so it writes each edit of the class's
        card; true for a class no code declares, which has no code to fall behind."""
        format = Format.from_extension(Path(self._graph_node.source.file).suffix)
        return not format.is_code or format.name in self.formats_active

    def _card_member_edited(self, operation: str, arguments: dict) -> None:
        """Have the graph take a member taken off or renamed on the card of a class code declares, the code's format
        not active or the code declaring no such member, as a read of both files holds them: a member the code declares keeps no line on the card, and one
        the card alone declared is taken off the graph; a member renamed to a name the code declares is given its line
        on the card (``_member_carded``), and to any other name is a member the card alone declares, at its line there
        (``_member_added``)."""
        node, named = self._graph_node, arguments["named_before"]["member"]
        if operation == "move_member_before":
            MovedInGraph(node.practice.reading.in_graph, self.change_file).made(arguments["member"], arguments["other"])
            return
        coded = {each.name: each for each in self._code_members()}
        if named in coded:
            coded[named].not_written_in(self.change_file)
        else:
            carded = [edge.child for edge in node.practice.reading.in_graph.edge_index.leaving(node) if edge.child.type in _MEMBER_KINDS and edge.child.name == named and edge.child.source.file == self.change_file]
            for member in carded:
                MovedInGraph(node.practice.reading.in_graph, self.change_file).removed(member.path)
        renamed = self._renamed_to(arguments)
        if renamed in coded:
            self._member_carded(self.change_file, renamed)
        elif renamed:
            self._member_added(renamed)

    def _card_compared_with_code(self, operation: str, arguments: dict) -> None:
        """Warn that the code that declares this class differs from its card in the member the edit named, the card
        declaring it and the code not, or the other way, until the code is generated again (*FidelitiesDisagree*
        ``code``); clear the warning once the two declare it alike."""
        names = {self.member_of(arguments["declaration"]).name} if operation == "new_member" else {arguments["named_before"]["member"], self._renamed_to(arguments)} - {""}
        node = self._graph_node
        members = [edge.child for edge in node.practice.reading.in_graph.edge_index.leaving(node) if edge.child.type in _MEMBER_KINDS]
        carded = {each.name for each in members if any(place.file == self.change_file for place in each.places.values())}
        coded = {each.name for each in self._code_members()}
        if any((name in carded) != (name in coded) for name in names):
            FidelitiesDisagree(node).raised("code", node.source.file)
        else:
            FidelitiesDisagree(node).cleared("code")

    def rendered_at(self, place: Location, operation: str, arguments: dict) -> None:
        """Have the graph take a member edit rendered at place once the graph took it: from the code that declares this
        class, the members read again from it after a member taken off or renamed on the class's card
        (``_members_read_again``), and a member added on the card taken from the code with its line on the card
        (``_card_member_coded``); from the class's card, the line of a member its code took or declares again, or
        one moved there (``_member_carded``); and from either, the class a member moved to (``MemberEdits.target_taken``)."""
        with self._compared_again(operation, arguments):
            self._render_taken(place, operation, arguments)

    def _render_taken(self, place: Location, operation: str, arguments: dict) -> None:
        node = self._graph_node
        is_code = place.file == node.source.file
        if operation in LINK_EDITS and not self._links_read_from_file(arguments):
            return
        if operation in PART_EDITS or operation in LINK_EDITS:
            # Read with the file the edit was named by, since a concept or an arrow is held by the two together.
            self._read_from_files_again([self.change_file, place.file])
            return
        if is_code and operation in _HELD_MEMBER_EDITS:
            self._members_read_again(MovedInGraph(node.practice.reading.in_graph, node.source.file), arguments)
        elif is_code and operation == "new_member" and self.change_file != node.source.file:
            self._card_member_coded(self.member_of(arguments["declaration"]).name, arguments)
        elif not is_code and operation in ("new_member", "edit_member"):
            # A member declared again as a property, or no longer one, stands among the card's members of that kind.
            self._member_carded(place.file, self.member_of(arguments["declaration"]).name)
        if operation == "move_member_before":
            self._member_carded(self.change_file if is_code else place.file, arguments["named_before"]["member"])
        elif operation == "move_member_to":
            for format in dict.fromkeys((Format.from_extension(Path(place.file).suffix).name, self.lines_format)):
                self.member_edits.target_taken(arguments, format)

    def _read_from_files_again(self, files: list[str]) -> None:
        """Have the graph read files, just written, again, and this class stand on the node it then holds."""
        node = self._graph_node
        node_id, graph = node.node_id, self.persisted_on
        graph.reads.refresh([str(self._source_root / file) for file in files], checks=False)
        held = graph.node(node_id)
        if held is not None and held is not self:
            self.standing_on(held)

    def _card_read_again(self, moved: Any) -> None:
        """Have the graph read again the document that cards this class, which no code declares: its members, and every
        link its card and the others make to a class, by a type, a call or a base, which a read of the class alone
        drops (card e8ba6f4fecb3). An edit of a batch with more to come reads the class alone, and the document once the
        batch is answered or an edit that follows the links needs them (``_cards_linked``)."""
        reading = self._graph_node.practice.reading
        if not self._is_clean_engineering:
            self.read_again_from_span(moved)
            return
        if not self.persisted_on.answers_put_off:
            self._read_from_files_again([self.change_file])
            return
        self.read_again_from_span(moved)
        if not reading.cards_unlinked:
            CALLS_BEING_ANSWERED.once_answered(self._cards_linked)
        reading.cards_unlinked.add(self.change_file)

    def _cards_linked(self) -> None:
        """Have the graph read again each document whose classes a batch edited and whose links are still to be made."""
        unlinked = getattr(self._graph_node.practice.reading, "cards_unlinked", set())
        files = sorted(unlinked)
        unlinked.clear()
        if files:
            self._read_from_files_again(files)

    def _card_member_coded(self, name: str, arguments: dict) -> None:
        """Have the graph take the member called name, added on this class's card and just rendered in the code that
        declares the class, as a read of both files holds it: read from the code (``_members_read_again``), with its
        line on the card (``_member_carded``), in place of the member the graph took from the card as it was added."""
        node = self._graph_node
        in_graph = node.practice.reading.in_graph
        carded = [edge.child for edge in in_graph.edge_index.leaving(node) if edge.child.type in _MEMBER_KINDS and edge.child.name == name and edge.child.source.file == self.change_file]
        for member in carded:
            MovedInGraph(in_graph, self.change_file).removed(member.path)
        self._members_read_again(MovedInGraph(in_graph, node.source.file), arguments)
        self._member_carded(self.change_file, name)

    def _member_carded(self, card_file: str, name: str) -> None:
        """Give the member called name, which this class's code declares and the graph read from it, its line on the
        class's card in card_file, as a read of the card places it (*CardLines* ``member_line``), when the card's file
        is a markdown model document that writes it; a card calls the constructor by the class's name."""
        line = CardLines("".join(self.persisted_on.file_texts.of(self._source_root / card_file))).member_line(self.name, name)
        constructor = CONSTRUCTOR_NAMES if name == self.name else ()
        member = next((each for each in self._code_members() if each.name == name or each.name in constructor), None)
        if line is not None and member is not None:
            member.written_at(Location(card_file, line))

    def _member_added(self, name: str) -> None:
        """Have the graph take the member called name, just written on this class's card, under the class code
        declares: the part the card now begins at the member's line (*CardLines* ``member_line``, *MovedInGraph*
        ``added_at``). The class code declares a block of another practice as, named by that practice's card, takes no
        member that card declares, since its code takes none either."""
        if not self.span_is_card:
            return
        node = self._graph_node
        line = CardLines("".join(self.persisted_on.file_texts.of(self._source_root / self.change_file))).member_line(self.name, name)
        if line is None or MovedInGraph(node.practice.reading.in_graph, self.change_file).added_at(line, node) is None:
            raise OwnLinesNotWritten(self, "add")

    def _members_read_again(self, moved: Any, arguments: dict) -> None:
        """Have the graph read this class's members again from the code that declares it, just rendered, as a read of
        the code holds them (``MovedInGraph.parts_read_again``): each member keeps the places other files give it, such
        as its line on the class's card, under the name the edit gives it (``NodeChange.named_before``), so the class
        code declares a block of another practice as takes the edit too, and the calls other code makes of it
        (*KeptCalls*). A block of another practice has its class read again so too, past ``span_taken``."""
        with self._compared_again_with():
            self._members_taken_from_code(moved, arguments)

    def _members_taken_from_code(self, moved: Any, arguments: dict) -> None:
        node = self._graph_node
        renamed = {arguments["named_before"]["member"]: self._renamed_to(arguments)} if self._renamed_to(arguments) else {}
        elsewhere = {renamed.get(member.name, member.name): member.other_places for member in self._code_members()}
        calls = KeptCalls(self.persisted_on, self._code_members())
        # A line that declares several members, as a script's constructor does the fields its parameters declare, is read
        # as one part; and a class a person moved since the edit wrote it begins elsewhere: the whole file is read.
        is_line_shared = self._is_clean_engineering and node.source.file.endswith(SCRIPT_SUFFIXES) and node.practice.reading.parts_as_read(node.source.file).shares_a_line(node.name)
        if is_line_shared or not moved.parts_read_again(node, _MEMBER_KINDS):
            self._read_from_files_again([node.source.file])
            return
        for member in self._code_members():
            for place in elsewhere.get(member.name, []):
                member.written_at(place)
        self._other_members_joined()
        calls.given_to(self._code_members(), renamed)
        self._members_taken()

    def _members_taken(self) -> None:
        """Have this class's node hold the members its code, just read again, declares, which the fields it holds are
        read from (``held_fields``), as the links from the calls other code makes find them."""
        node, members = self._graph_node, self._code_members()
        if isinstance(node, OoadClass):
            # The graph holds each already, by the edges the read of the code gave it, so the lists alone are filled.
            # A private field is none of its members, and stays as the read of the code found it.
            shown = {each.name for each in (*members, *node.public_properties)}
            unshown = [each for each in node.properties if each.name not in shown and (each.is_private or each.name.startswith("_"))]
            list.__setitem__(node.properties, slice(None), [*(each for each in members if isinstance(each, Property)), *unshown])
            list.__setitem__(node.operations, slice(None), [each for each in members if isinstance(each, Operation)])
        else:
            node.set_fact("held_fields", {each.name: each.get_fact("value_type") or "" for each in members if each.type == "Property"})

    def _other_members_joined(self) -> None:
        """Join each member another file alone gives this class to the member its code now declares in its place, as a
        read of both files joins them (*ClassJoins*): the member of that name, or the constructor, which a card names by
        the class's name (`+ ChangeLog(file: Path)`) and code does not; the code's member takes the other file's place,
        and the other file's node of it leaves the graph, such as the card's constructor once a property added in code
        made the code render one."""
        node = self._graph_node
        in_graph = node.practice.reading.in_graph
        coded = {member.name: member for member in self._code_members()}
        constructor = next((coded[name] for name in sorted(CONSTRUCTOR_NAMES) if name in coded), None)
        others = [edge.child for edge in in_graph.edge_index.leaving(node) if edge.child.type in _MEMBER_KINDS and edge.child.source.file != node.source.file]
        for member in others:
            held = coded.get(member.name) or (constructor if member.name == self.name else None)
            if held is not None:
                held.written_at(Location(member.source.file, member.source.start_line, member.source.end_line))
                MovedInGraph(in_graph, member.source.file).removed(member.path)

    def _code_members(self) -> list[Node]:
        """The properties and operations of this class's node that the code declaring it is read from."""
        node = self._graph_node
        index = node.practice.reading.in_graph.edge_index
        members = {id(edge.child): edge.child for edge in index.leaving(node) if edge.child.type in _MEMBER_KINDS and edge.child.source.file == node.source.file}
        return list(members.values())

    def read_again_from_span(self, moved: Any) -> None:
        """Have the knowledge graph read this class again from the span just rendered, under its parent, the practice's
        root when none, as a read of the file now holds it (``MovedInGraph.read_again``), and stand on the node it read;
        refused when the file begins no class where the class began."""
        node = self._graph_node
        in_graph = node.practice.reading.in_graph
        parent, line = in_graph.edge_index.direct_parent(node) or in_graph.root, node.source.start_line
        if not moved.read_again(node, parent):
            raise OwnLinesNotWritten(self, "read_again")
        # This class stands on the node the read put in the place of the one it dropped, whose path is its name alone.
        self._stands_on = next(each for each in in_graph.edge_index.direct_children(parent) if each.source is not None and (each.source.file, each.source.start_line) == (self.change_file, line))

    # The kinds of member this class holds; a format's class names its own, which spell their lines in that format.
    property_type: type = Property
    operation_type: type = Operation
    graph_facts = (
        "bases",
        "stereotypes",
        "annotations",
        "held_fields",
        "composes_peers",
        "peer_names",
        "module_helpers",
        "bold_interaction_lines",
        "bold_invariant_lines",
        "description",
    )
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``): the schema calls
    # it a class; it edits its operations', properties' and parameters' facts through its member tools; and the tool
    # each fact the naming convention does not give is edited by, or why no tool edits it.
    schema_types = ("class",)
    part_types = ("operation", "property", "parameter", "relationship", "concept", "invariant")
    tool_details = {
        "link": "It is an arrow to a class this one acts on as it runs, `---<<runs>>--> Git` on its card: the link's words are what the arrow says, `[runs](#space/repo/git)`, and a path alone says `uses`.",
    }
    fact_tools = {
        "belongsTo": "move_to", "baseClass": "set_bases", "participants": "new_member",
        "operation.name": "rename_member", "property.name": "rename_member",
        "operation.returnType": "edit_member", "property.type": "edit_member", "property.value": "edit_member",
        "relationships": "new_relationship", "relationship.kind": "edit_relationship", "relationship.cardinality": "edit_relationship",
        "relationship.target": "edit_member",
        "concepts": "new_concept", "concept.name": "rename_concept", "concept.groups": "group_member",
        "operation.invariants": "new_invariant", "property.invariants": "new_invariant", "invariant.text": "edit_invariant",
        "operation.parameters": "new_parameter", "parameter.name": "edit_member", "parameter.type": "edit_member",
        "parameter.default": "edit_member",
    }
    facts_not_edited = {
        "demonstratedThrough": "derived: read from the story tests and specs that link the class",
        "namedBy": "derived: read from the steps whose links name the class, each made by step.link",
        # Each link below is worked out from a name the class's declaration writes, which set_bases, new_relationship
        # and edit_member edit: a removal of the class named takes the link with it, and a read leads it there again
        # only when a class of that name is held again.
        "baseClass": "derived: read from the base its declaration names",
        "relationships": "derived: read from each member whose stereotype names a relationship, `<< composition >> lines: CartLine[]`",
        "relationship.target": "derived: read from the class its member's type names",
        "operation.returnType": "derived: read from the class its return type names",
        "operation.body": "a body is written by hand, by design (node-tools-first)",
        "operation.invokes": "derived: read from the calls its body makes",
        "operation.invokedBy": "derived: read from the calls other bodies make",
        "property.invokes": "derived: read from the calls its value makes",
        "property.hasType": "derived: read from the class its type names",
        "concept.belongsTo": "a concept is the part of one class's responsibility its members serve",
        "invariant.belongsTo": "a rule is kept by the one member whose state it is about",
        "parameter.belongsTo": "a parameter is one operation's alone: it is taken off that one and added to another",
    }

    def __init__(self, name: str, sequential_order: int, intent: str = "") -> None:
        super().__init__(name, sequential_order)
        self.intent = intent
        # The classes it works with, named on its card; its parser or a translation fills them.
        self.collaborators: List[str] = []
        # What this class does to another class at run time, each named by its interaction: `Repo ---<<runs>>--> Git`.
        self.dependencies: List[Relationship] = []
        self._start_declaration()
        self._properties = ModelChildren(self, "participants")
        self._operations = ModelChildren(self, "participants")
        self._concepts = ModelChildren(self, "concepts")
        # The names member_names last answered, with the names of its operations and of its properties it joined.
        self._member_names: tuple[frozenset[str], frozenset[str], frozenset[str]] | None = None

    @classmethod
    def kind_written_by(cls, adapter: "type[CleanEngineeringModel]") -> type:
        """The class a format's model writes its classes as, such as a markdown card's."""
        return adapter.module_type.class_type

    def _start_declaration(self) -> None:
        """What the class's declaration says, empty until its parser or a translation fills it."""
        self.line: int | None = None
        self.end_line: int | None = None
        # Each stereotype as its words, such as `Aggregate Root`, whatever decorator or comment spelled it.
        self.stereotypes: List[str] = []
        # Each annotation its declaration is written with, with its arguments, in the order written, as code that is
        # annotated writes them (Python's decorators): `{"name": "identity", "arguments": ["session_file"], "keywords": {}}`.
        # A bare one is a stereotype too; one with arguments, such as `@language_adapter(language="typescript")`, is
        # kept here alone.
        self.annotations: List[dict] = []
        # The modules the class says it is kept in, outermost first, when its source names them apart from where the
        # class sits, as a code file does in a class's doc comment: `Sales | custom`, `ShoppingCart`.
        self.module_path: List[str] = []
        self.bases: List[str] = []
        # The rules the class keeps that no single property or operation governs; a member's own are on the member.
        self.invariants: List[str] = []
        self.peer_names: List[str] = []
        self.module_helpers: List[list] = []
        # What its source says, as its parser reads it: the lines it spans and the facts they give.
        self.source_facts = self._source_facts()
        # The lines, counted in the lines it spans, of each bold Interaction and Invariant bullet its markdown card
        # writes; none until its source facts load.
        self.bold_interaction_lines: List[int] = []
        self.bold_invariant_lines: List[int] = []
        # Where each relationship drawn from it lands: on the properties it types, or among its dependencies.
        self.arrows = ClassArrows(self)
        # The classes drawn inside this class's card, as a root's card holds the repository that keeps it, and the
        # class whose card draws this one when it is folded into another.
        self.folded: List["OoadClass"] = []
        self.folded_into = ""
        # Where its node in the knowledge graph places it, which a drawing links its card to: its heading in the model
        # document that describes it, else the code that declares it (*GraphClassModel*); none for a class no node made.
        self.node_place: Optional[LinkTarget] = None
        # Its node's path on the knowledge graph, which a drawing says each of its cells draws (*DrawnPaths*); empty for
        # a class no node made.
        self.node_path = ""

    def _source_facts(self) -> ClassSourceFacts:
        """The facts its source gives, which a class read from code extends with the measures of its code."""
        return ClassSourceFacts(self)

    def fold(self, other: "OoadClass") -> None:
        """Draw other inside this class's card, under its own heading, in place of a card of its own."""
        other.folded_into = self.name
        self.folded.append(other)

    @property
    def properties(self) -> List["Property"]:
        return self._properties

    @properties.setter
    def properties(self, properties: List["Property"]) -> None:
        self._properties.refill(properties)

    @property
    def operations(self) -> List["Operation"]:
        return self._operations

    @operations.setter
    def operations(self, operations: List["Operation"]) -> None:
        self._operations.refill(operations)

    @property
    def concepts(self) -> List[Concept]:
        """The concepts its members serve, in the order each first came; none when its card names none."""
        return self._concepts

    def concept_named(self, name: str) -> Concept:
        """The class's concept of that name, whatever its case, made the first time a format's reader names it, so every
        format's reader makes the same concepts and `// stock` under `// Stock` is one concept, named as first written."""
        held = next((concept for concept in self._concepts if concept.names(name)), None)
        if held is None:
            held = Concept(name, len(self._concepts) + 1)
            self._concepts.append(held)
        held.written_as(name)
        return held

    def _gather_as(self, source: "OoadClass") -> None:
        """Hold source's concepts, each grouping the members of this class that sit where the members it groups sit in
        source: this class's members were just made from source's, in source's order."""
        self._concepts.reconcile(source.concepts, Concept.clone)
        for mine, theirs in zip([*self.properties, *self.operations], [*source.properties, *source.operations]):
            if theirs.concept is not None:
                self.concept_named(theirs.concept.name).group(mine)
            elif mine.concept is not None:
                mine.concept.release(mine)
            mine.outside_groups = theirs.outside_groups

    @property
    def description(self) -> str:
        """The class's language, its definition and the terms it owns, as its card writes it under its heading: its
        intent. It saves with the graph, so a view that shows the class, such as the story explorer's class box, reads it
        from the graph rather than from the file."""
        return self.intent

    @description.setter
    def description(self, text: str) -> None:
        self.intent = text

    @property
    def composes_peers(self) -> bool:
        """An Entity or Aggregate Root owns the peers it builds, so building them is not a hidden dependency."""
        return bool(_PEER_COMPOSING_STEREOTYPES & {item.lower() for item in self.stereotypes})

    @property
    def held_fields(self) -> dict[str, str]:
        """Each field the class holds, with its type hint. It saves with the graph, so a rule that compares the
        classes' fields reads them from a class read back from a saved graph too."""
        return self.source_facts.held_fields()

    def declared_bases(self, known_names: Iterable[str]) -> List[str]:
        """The bases its declaration names: its own, then the I{Class} contract it implements when one is known."""
        bases = list(self.bases)
        contract = companion_interface_name(self.name, known_names)
        if contract and contract not in bases:
            bases.append(contract)
        return bases

    def update_self(self, source: "OoadNode") -> None:
        """Copy what the class itself says; its properties and operations are reconciled as children."""
        assert isinstance(source, OoadClass)
        self.name = source.name
        self.intent = source.intent
        self.stereotypes = list(source.stereotypes)
        self.annotations = list(getattr(source, "annotations", []))
        self.module_path = list(source.module_path)
        self.bases = list(source.bases)
        self.invariants = list(getattr(source, "invariants", []))
        self.collaborators = list(source.collaborators)
        self.dependencies = [item.clone() for item in getattr(source, "dependencies", [])]
        self.node_place = source.node_place
        self.node_path = getattr(source, "node_path", "")

    def take_words_from(self, earlier: "OoadClass") -> None:
        """Keep the intent, the invariants no single member governs, and the member words it has, and take earlier's
        where it has none, member by member. Each member is found in earlier by its place in the class (``SamePlaces``),
        never by its name, so a member renamed in one format keeps its words; a
        constructor stands at one place whatever its format calls it."""
        self.intent = self.intent or earlier.intent
        self.invariants = self.invariants or list(earlier.invariants)
        for members, earlier_members in ((self.operations, earlier.operations), (self.properties, earlier.properties)):
            same = SamePlaces(earlier_members, earlier.member_places(earlier_members))
            for member, place in zip(members, self.member_places(members)):
                kept = same.of(member, place)
                if kept is not None:
                    member.take_words_from(kept)

    def is_constructor(self, member: "Operation | Property") -> bool:
        """Whether member is the class's constructor, whatever its format calls it."""
        return member.name in {self.name, *CONSTRUCTOR_NAMES}

    def member_places(self, members: "list[Operation] | list[Property]") -> list[tuple]:
        """The place of each of members in the class: the constructor's own, else its index among the others."""
        others = iter(range(len(members)))
        return [("constructor",) if self.is_constructor(member) else ("member", next(others)) for member in members]

    def clone(self) -> "OoadClass":
        cloned = type(self)(self.name, self.sequential_order)
        cloned.update_self(self)
        cloned.line = self.line
        cloned.properties = [item.clone() for item in self.properties]
        cloned.operations = [item.clone() for item in self.operations]
        cloned._gather_as(self)
        for folded in self.folded:
            cloned.fold(folded.clone())
        return cloned

    def as_record(self) -> dict:
        return {
            "name": self.name,
            "sequential_order": self.sequential_order,
            "intent": self.intent,
            "stereotypes": list(self.stereotypes),
            "module_path": list(self.module_path),
            "bases": list(self.bases),
            "invariants": list(self.invariants),
            "collaborators": list(self.collaborators),
            "dependencies": [item.as_record() for item in self.dependencies],
            "properties": [item.as_record() for item in self.properties],
            "operations": [item.as_record() for item in self.operations],
            "place": self.node_place.record() if self.node_place is not None else None,
            **({"path": self.node_path} if self.node_path else {}),
        }

    def load_property(self, source: Property) -> Property:
        """A new property of this class's own kind, filled from source."""
        loaded = self.property_type(source.name, source.sequential_order)
        loaded.update_self(source)
        return loaded

    def load_operation(self, source: Operation) -> Operation:
        """A new operation of this class's own kind, filled from source."""
        loaded = self.operation_type(source.name, source.sequential_order)
        loaded.update_self(source)
        return loaded

    def reconcile_children(self, source: "OoadNode") -> None:
        assert isinstance(source, OoadClass)
        self._properties.reconcile(source.properties, self.load_property)
        self._operations.reconcile(source.operations, self.load_operation)
        self._gather_as(source)
        self._reconcile_folded(source)

    def _reconcile_folded(self, source: "OoadClass") -> None:
        """Hold, as this class's own kind, each class source draws inside its card, so a format that draws the card
        draws them too."""
        self.folded = []
        for item in source.folded:
            made = type(self)(item.name, item.sequential_order)
            made.translate_from(item)
            self.fold(made)

    def declares(self, member: OoadNode) -> bool:
        """True when member is one of this class's own operations or properties."""
        return self._operations.holds(member) or self._properties.holds(member)

    def member_names(self) -> frozenset[str]:
        """The name of each operation and property it declares, joined again only after either list changes, so each
        of a big module's functions asking it does not read every other function."""
        operations, properties = self._operations.names(), self._properties.names()
        kept = self._member_names
        if kept is None or kept[1] is not operations or kept[2] is not properties:
            kept = self._member_names = (operations | properties, operations, properties)
        return kept[0]

    @property
    def public_properties(self) -> List[Operation | Property]:
        """What its instances show as properties, each once, in line order: the fields it declares, then its getters,
        each an operation read as a property. A static field belongs to the class, not to its instances, and a name
        starting with `_` is private."""
        found: List[Operation | Property] = []
        seen: set = set()
        fields = [prop for prop in self.properties if not prop.is_static]
        getters = [operation for operation in self.operations if operation.is_property]
        for member in [*fields, *getters]:
            if str(member.name).startswith("_") or member.name in seen:
                continue
            seen.add(member.name)
            found.append(member)
        return sorted(found, key=lambda member: (member.line or 1, member.name))

    @property
    def relationships(self) -> List[Relationship]:
        """Relationships that live on properties whose type is a domain class."""
        return [
            prop.relationship
            for prop in self.properties
            if getattr(prop, "relationship", None) is not None
        ]

    @mcp
    @agent_tool
    @persisted
    def move_to(self, to: str) -> OoadClass:
        """Move this class to to, a code file of the project by its path from the project, new or already there, or a
        module's folder, where it goes in a file named for it, `ledger.py` for `Ledger`, and answer it there
        (*ClassMove*): its declaration, decorators and body as they stand, at the end of that file, after the imports its
        lines read; each file that imported it from its old module imports it from the new one, as do the lines left
        where it was, and a file left declaring nothing is removed; its card goes to the model document that describes
        the new folder, when its own does not; and the knowledge graph reads every file written again. An
        import of it under ``if TYPE_CHECKING:`` or in a function is changed too, in specs as in other code. What it reads of its old file is imported, as are that file's own names it reads. A move to the file
        it is in changes nothing, as a replay of the move finds it. Refused before any line is written: a class no code
        declares, code whose language writes no import yet, a file of another language, a folder not there, a file
        declaring a class of its name, a card no model document above the new file would hold, a file that names its
        module in front of it, `ledger.Ledger`, and files that would each load the other first (*ClassNotMovable*).
        Each drawing is drawn again once the move is made: the class taken out of the drawing that showed it and put in
        the one beside the model document its card goes to (``PersistentNode._drawn_moved``)."""
        move = ClassMove(self, to).checked()
        if move.changes_nothing:
            return self
        moved = move.made()
        if moved is None:
            raise OwnLinesNotWritten(self, "move_to")
        self._added = moved
        return type(self).from_graph_node(moved, moved.practice)

    def path_moved_to(self, edit: str, arguments: Mapping[str, Any]) -> str | None:
        """The path its ``move_to`` gives it, under the folder it goes to (*ClassMove* ``path_given``), for ``persisted``
        to refuse when another node stands there; a class no code declares is refused as its move is
        (*ClassNotMovable*). As any node's for every other edit."""
        if edit != "move_to":
            return super().path_moved_to(edit, arguments)
        move = ClassMove(self, str(arguments["to"]))
        given = move.path_given
        return given if given is not None else move.checked().path_given

    @classmethod
    def part_left_by(cls, change: NodeChange) -> str:
        """The path the member a rename, a removal or a move to another class was made on had before it; empty for a
        rename that leaves the member's path as it was, as one of its casing alone."""
        member = str(change.arguments.get("member", ""))
        if change.operation in _MEMBER_RENAMES:
            return member if Name(str(change.arguments["name"])).kebab != member.rpartition("/")[2] else ""
        return member if change.operation in ("remove_member", "move_member_to") else ""

    @classmethod
    def moved_to_file(cls, change: NodeChange, graph: Graph, file: str) -> tuple[str, str] | None:
        """The code file a move of a class (``move_to``) put it in (*ClassMove* ``goes_to``), or, for a class its tools
        named by its card, the model document its card is in there; and the path it has there: its own last part, under
        the module of the classes the code file holds, as the graph reads it or the log's later changes name one of
        them, since a later change may have renamed this class or taken it out; none when neither knows the file."""
        if change.operation != _MOVE_TO:
            return None
        in_graph = graph.practices.of(cls.practice_class).reading.in_graph
        to = Path(in_graph.source_root) / change.arguments["to"]
        graph.reads.open_files([to] if to.suffix else sorted(to.glob(f"{Name(change.node_name).snake}.*")))
        nodes = in_graph.nodes()
        held = [(node.source.file, node.path) for node in nodes if cls.loads_type(node.type) and node.source is not None]
        named = [(later.file, later.node_path) for later in graph.changes.after(change.position)]
        there = next(((code, path) for code, path in (*held, *named) if ClassMove.goes_to(code, change.arguments["to"], change.node_name)), None)
        if there is None:
            return None
        under, _, _ = there[1].rpartition("/")
        path = "/".join(each for each in (under, change.node_path.rpartition("/")[2]) if each)
        if Format.from_extension(PurePosixPath(file).suffix).is_code:
            return there[0], path
        cards = [place.file for node in in_graph.nodes_at_path(path) for place in node.places.values() if PurePosixPath(place.file).suffix == PurePosixPath(file).suffix]
        return next(iter(cards), file), path

    def _declared_in_own_file(self, name: str, description: str) -> bool:
        """Declare a class called name, description its doc comment, in a file named for it in the folder of this class's
        code, as ``module.new_class`` declares one (*NewClass*), in the first active code format that declares this
        class, and have the graph read it, so the card written next is joined to it (``_joined_with_code``); whether it
        was declared. Not where the graph holds no node of that folder, or the folder takes no class in a file named
        for it, as a language whose files open with more than a class, or has one of the name: it is then declared
        beside this class (``_declared_in_code_too``). Card dea1ebf31dac: MemberPlace added beside ClassMove's card was
        declared in class_move.py, the file of the class beside it."""
        node = self._graph_node
        in_graph = node.practice.reading.in_graph
        for format, place in node.places.items():
            writing = {fidelity.name for fidelity in self.fidelities_writing_in(format)} if Format(format).is_code else set()
            if not any(each.fidelity in writing for each in self.fidelity_formats_on(format)):
                continue
            folder = PurePosixPath(place.file).parent.as_posix()
            holder = next((each for kind in ("Package", "Module") for each in in_graph.nodes(kind) if each.source.file == folder), None)
            if holder is None:
                return False
            try:
                added = NewClass(holder, name, description, "")
                added.document = None
                added.checked().made()
            except ClassNotAddable:
                return False
            return True
        return False


class ClassArrows:
    """Where each relationship drawn from a class lands, which the class makes once and keeps (``oclass.arrows``): a
    composition, aggregation, or association becomes the properties whose type names its target; a dependency, what
    the class does to another class at run time, joins the class's dependencies; inheritance is the class's bases."""

    def __init__(self, oclass: OoadClass) -> None:
        self._class = oclass

    def place(self, relationship: Relationship) -> None:
        """Put the relationship on every property whose type names its target, or keep it as a dependency."""
        kind = (relationship.kind or "").lower()
        if kind == "inheritance":
            return
        if kind == "dependency":
            self._keep_dependency(relationship)
            return
        for prop in self._class.properties:
            if relationship.target in domain_type_names(getattr(prop, "type_hint", "") or ""):
                prop.arrow.take(relationship)

    def depend_on(self, target: str, label: str) -> None:
        """Record that the class acts on target at run time, labelled by the interaction; the same pair and label once."""
        self._keep_dependency(Relationship(target=target, kind="dependency", label=label))

    def _keep_dependency(self, dependency: Relationship) -> None:
        """Keep the dependency as read, with its details; the same target and label once."""
        held = self._class.dependencies
        if any(item.target == dependency.target and item.label == dependency.label for item in held):
            return
        held.append(dependency)


# How the name of a model document ends: `shop-model.md`, `domain-model.md`, `class-model.md`.
MODEL_DOCUMENT_ENDING = "-model.md"


@language_adapter(language="typescript")
@agent_toolset
class Module(FolderNode):
    """A named module boundary grouping closely related classes. Its node tools write its module card
    (`.context/module-context.md`) through the markdown format's adapter. A move takes its folder with everything in it
    under another module (``move_under``), and a rename gives the folder its new name where it is (``rename``). A module
    whose card a person gave another name than its folder's warns of it (*FidelitiesDisagree*)."""

    _semantic_type_name = "Module"
    # What each edit its card renders writes of the module, besides the facts a field edit names.
    _CARD_FACTS = {"edit_description": "description", "set_dependencies": "dependencies", "set_stereotypes": "stereotypes"}
    # The facts of its card a field edit writes: the lines that open it, its seam in words or as the list of its terms,
    # and what callers must and must not do.
    editable_fields = {"language": str, "seam": str, "seam_terms": list, "constraint": str}
    tool_details = {
        "edit_field": "They are written on its module card, every other line as it was: language as the lines that open it, seam as its "
        "**Seam (terms):** bullet word for word, seam_terms as the terms of that bullet, and constraint under its Constraint heading. "
        "Empty text takes the fact off the card."
    }

    def value_to_edit(self, fact: str) -> Any:
        """What its card says of fact, read from the card: the graph keeps only what its rules and links ask of one."""
        if fact == "name":
            return super().value_to_edit(fact)
        return getattr(self.read_in("markdown"), fact, None)

    def writes_edit_in(self, format: str, edit: str) -> EditWrite:
        """How format writes edit of a module: its card's edits are rendered in each format it is written in, code,
        which declares no module, having none to write."""
        return self._renders_in(format, edit) if edit in self._CARD_FACTS else super().writes_edit_in(format, edit)

    @classmethod
    def folder_of(cls, file: str) -> str | None:
        """The folder a module's card, file, is the card of; none for a file that is no card."""
        folder = file.removesuffix(f"/.context/{CARD_NAME}")
        return None if folder == file else folder

    @classmethod
    def not_found_because(cls, file: str, read_path: str, in_graph: Any) -> str:
        """Why a model document, file, holds no Module at read_path: a module's section in it is prose, and the graph
        reads a Module from its module card alone, so name that card, or, for a path no folder with a card is at, the
        card of the module whose code the path is in (card 171c6d1d8bae). Empty for any other file."""
        if not file.endswith(MODEL_DOCUMENT_ENDING):
            return ""
        path = "/".join(Name(part).kebab for part in read_path.strip("/").split("/"))
        cards = {node.path: node.places["markdown"].file for node in in_graph.nodes() if cls.loads_type(node.type) and "markdown" in node.places}
        prose = "a module's section in a model document is prose, not the Module"
        if path in cards:
            return f"{prose}: the graph reads the Module {path} from its module card alone, {cards[path]}, so name it by that card"
        nowhere = f"{prose}, and no folder at {read_path} has a module card, so no module is there"
        holding = max((module for module in cards if path.startswith(f"{module}/")), key=len, default=None)
        return nowhere if holding is None else f"{nowhere}; its code is the module {holding}'s, whose card is {cards[holding]}: write it there"

    @mcp
    @agent_tool
    @persisted
    def edit_description(self, description: str) -> Module:
        """Write description as this module's purpose on its card, its `**Purpose:**` bullet, every other line of the
        card as it was, and answer it (``PersistentNode.rendered``)."""
        return self.rendered("edit_description", description=" ".join(description.split()))

    @mcp
    @agent_tool
    @persisted
    def set_dependencies(self, dependencies: list[str]) -> Module:
        """Name dependencies as the modules this one depends on, one way, in place of the ones its card names: its
        `**Dependencies (one-way):**` bullet, every other line of the card as it was, the graph's card dependencies
        following; answer it (``PersistentNode.rendered``)."""
        return self.rendered("set_dependencies", dependencies=[each.strip() for each in dependencies if each.strip()])

    @mcp
    @agent_tool
    @persisted
    def set_stereotypes(self, stereotypes: list[str]) -> Module:
        """Give this module stereotypes, in place of the ones its card names: each a `<<Mark>>` after the name its
        card's `#` heading names, such as `# src/shop <<Bounded Context>>`, every other line of the card as it was; none
        takes them all off. Answer it (``PersistentNode.rendered``)."""
        return self.rendered("set_stereotypes", stereotypes=[each.strip() for each in stereotypes if each.strip()])

    @mcp
    @agent_tool
    @persisted
    def remove(self) -> Module:
        """Take this module away and answer it: its card is deleted, with the folders that leaves empty. Every other file
        of its folder stays, named in files_left, and each line that still names the card, or the folder once it is gone,
        is named in mentions_left. Refused before anything is written: a module whose folder holds code, one that holds
        another module, and one another module's card depends on (*ModuleNotRemovable*)."""
        removal = ModuleRemoval(self.persisted_on, self._source_root_read, self._folder).checked()
        removal.made()
        self._files_left, self._mentions_left = removal.files_left, removal.mentions_left
        return self

    def incorporate(self, format: str, change: NodeChange) -> bool:
        """Write change as every node does; the modules drawing is drawn from the card of every module it shows: a
        module added is drawn there from its own card, not this one's, and an edit of a module's card only when the
        drawing shows the module, so it gains no box for a module it never showed, nor a second box, "nested modules",
        for a parent it shows already (*ModuleDrawings*)."""
        if format not in DRAWN_FORMATS or change.operation not in _MODULES_DRAWN:
            return super().incorporate(format, change)
        if change.operation != _NEW_MODULE and self._graph_node.type != Module._semantic_type_name:
            return super().incorporate(format, change)
        drawn = self._drawn_in(format)
        if drawn is None:
            return True
        if change.operation == _NEW_MODULE:
            return self._module_drawings.added(drawn[0], format, f"{self._folder}/{change.arguments['name']}")
        return self._module_drawings.edited(drawn[0], format)

    @classmethod
    def kind_written_by(cls, adapter: "type[CleanEngineeringModel]") -> type:
        """The module a format's model writes its modules as, such as a markdown module card."""
        return adapter.module_type

    @classmethod
    @tool_subject
    def load(cls, file: str, read_path: str, *, call: ToolCall) -> PersistentNode:
        """The module at read_path, as ``PersistentNode.load`` finds it, named by the file its own lines are in: a module
        named by its folder, as the graph reads a module from its folder, is named by its card in that folder
        (`.context/module-context.md`), the one file its tools write; a folder with no card names the module as given."""
        card = PurePosixPath(file.rstrip("/")) / ".context" / CARD_NAME
        named = card.as_posix() if call.session.paths.path_named(file).is_dir() and call.session.paths.path_named(card.as_posix()).is_file() else file
        return super().load(named, read_path, call=call)

    def renamed_on_own_lines(self, lines: Any, name: str) -> None:
        """Write name as the module's name on its card, the last part of the path its heading names, by rendering the
        card through the markdown format's adapter, every other line as it was; then stop warning that its folder is
        called something else, which it now is not. A module named by a file that is no card is not renamed
        (*OwnLinesNotWritten*)."""
        if self.lines_format != "markdown" or not self._span_rendered("markdown", self._own_place, "rename", {"name": name}):
            raise OwnLinesNotWritten(self, "rename")
        FidelitiesDisagree(self._graph_node).cleared("code")

    def span_edited(self, read: PersistentNode, operation: str, arguments: dict) -> None:
        """Make operation's edit on read, the module as its card was read: its name, its purpose, its dependencies, or
        the fact a field edit names, the blank lines around its text left out."""
        if operation == "rename":
            prefix = read.name.rsplit("/", 1)[0] + "/" if "/" in read.name else ""
            read.name = prefix + arguments["name"]
        elif operation in self._CARD_FACTS:
            setattr(read, self._CARD_FACTS[operation], arguments[self._CARD_FACTS[operation]])
        else:
            super().span_edited(read, operation, arguments)
            for field, held in self.editable_fields.items():
                setattr(read, field, getattr(read, field).strip() if held is str else [str(each).strip() for each in getattr(read, field)])

    def span_taken(self, moved: Any, operation: str, arguments: dict) -> None:
        """Give the module's node each fact a read of its card now gives it, and have the next read compare the card
        with the code again (*CardDrift*), since it finds nothing changed of itself."""
        # The readings read this model, so they are imported once it is.
        from cdd_guidance.practices.clean_engineering.reading.compared_facts import ComparedFacts

        node = self._graph_node
        reading = node.practice.reading
        folder = Path(reading.in_graph.source_root) / node.source.file
        card = "".join(self.persisted_on.file_texts.of(folder / ".context" / CARD_NAME))
        now = ModuleContext(folder, card).folder_facts()
        changed = {fact for fact, value in now.items() if node.get_fact(fact) != value}
        for fact in changed:
            moved.fact_given(node, fact, now[fact])
        if changed:
            ComparedFacts(reading).left_after(ChangeSoFar([], set(), changed, set(), set(), set()))

    # The kind of class this module holds; a format's module names its own.
    class_type: type = OoadClass
    # The schema facts its node tools edit, read by NodeToolCoverage (``node-tools-cover-the-schema``).
    fact_tools = {"dependsOn": "set_dependencies", "stereotypes": "set_stereotypes", "purpose": "edit_description", "description": "edit_description", "name": "rename"}
    # Its arrows to other modules are worked out from the folders its files import; the dependencies its card lists,
    # which set_dependencies writes, keep a module another card names from being removed (*ModuleNotRemovable*).
    facts_not_edited = {"usedBy": "derived: read from the modules that depend on it", "dependsOn": "derived: read from the folders its files import"}
    graph_facts = (
        "has_module_context",
        "card_purpose",
        "card_seam_terms",
        "card_dependencies",
        "stereotypes",
        "has_bounded_context",
        "modules_heading",
        "names_seam",
        "names_constraint",
        "model_blocks",
        "is_a_in_context",
        "child_parent_in_context",
        "public_source_internal",
        "public_source_files",
        "dependencies",
        "imported_classes",
    )

    def __init__(self, name: str, sequential_order: int, graph: Optional[Graph] = None) -> None:
        super().__init__(name, sequential_order, graph)
        # What its module card says: its purpose, its public seam and the terms it names, its constraint, and the
        # modules it depends on. Its parser or a translation fills them.
        # Where its folder's node in the knowledge graph places it, which a drawing links its box to: the module card the
        # folder is described in (*GraphClassModel*); none for a module no node made.
        self.node_place: Optional[LinkTarget] = None
        # Its folder's node's path on the knowledge graph, which a drawing says its box draws (*DrawnPaths*); empty for a
        # module no node made.
        self.node_path = ""
        self.description = ""
        # Its language: the lines that open its card and define the terms a caller uses.
        self.language = ""
        self.seam = ""
        self.constraint = ""
        self.seam_terms: List[str] = []
        self.dependencies: List[str] = []
        # The marks its card's heading gives it after its name, such as `<<Bounded Context>>`.
        self.stereotypes: List[str] = []
        self._start_source()
        self._modules = ModelChildren(self, "participants")
        self._classes = ModelChildren(self, "participants")

    def _start_source(self) -> None:
        """The source this module is read from, empty until its parser keeps the file's text."""
        self.preamble = CodeBody()
        self.source_text = ""
        # The classes this module's code imports, re-exports, or reaches as `module.Class`, each with the module it
        # names it from.
        self.imported_classes: List[ClassReference] = []
        # What the file and folder it was read from say, as its parser reads them.
        self.source_facts = ModuleSourceFacts(self)

    @property
    def modules(self) -> List["Module"]:
        return self._modules

    @modules.setter
    def modules(self, modules: List["Module"]) -> None:
        self._modules.refill(modules)

    @property
    def classes(self) -> List[OoadClass]:
        return self._classes

    @classes.setter
    def classes(self, classes: List[OoadClass]) -> None:
        self._classes.refill(classes)

    def as_record(self) -> dict:
        return {
            "name": self.name,
            "sequential_order": self.sequential_order,
            "description": self.description,
            "language": self.language,
            "seam": self.seam,
            "seam_terms": list(self.seam_terms),
            "dependencies": list(self.dependencies),
            "constraint": self.constraint,
            "stereotypes": list(self.stereotypes),
            "place": self.node_place.record() if self.node_place is not None else None,
            **({"path": self.node_path} if self.node_path else {}),
            "modules": [module.as_record() for module in self.modules],
            "classes": [loaded.as_record() for loaded in self.classes],
        }

    @property
    def path_parent(self) -> Optional[str]:
        """The module whose path holds this one: `powers` for `powers/attack`; None at the top."""
        return path_parent(self.name)

    def external_deps(self) -> List[str]:
        """The modules this one depends on, leaving out the path parent that contains it."""
        return [dependency for dependency in self.dependencies if dependency != self.path_parent]

    def public_terms(self) -> List[str]:
        """Seam bullets for modules fidelity: explicit terms, else thin class names, else seam string."""
        if self.seam_terms:
            return list(self.seam_terms)
        if self.classes:
            return [c.name for c in self.classes]
        if self.seam:
            return [t.strip() for t in self.seam.replace(";", ",").split(",") if t.strip()]
        return []

    def update_self(self, source: "OoadNode") -> None:
        assert isinstance(source, Module)
        self.name = source.name or self.name
        self.description = source.description
        self.node_place = source.node_place
        self.node_path = source.node_path
        self.language = source.language
        self.seam = source.seam
        self.constraint = source.constraint
        self.seam_terms = list(source.seam_terms)
        self.dependencies = list(source.dependencies)
        self.stereotypes = list(source.stereotypes)
        self.preamble = source.preamble

    def take_words_from(self, earlier: "Module") -> None:
        """Keep the language, constraint, and description it has, and take earlier's where it has none, or where a
        drawing cut its description short and ended it with three dots."""
        self.language = self.language or earlier.language
        self.constraint = self.constraint or earlier.constraint
        drawn = self.description
        if drawn.endswith("...") and earlier.description.startswith(drawn[:-3].rstrip()):
            self.description = earlier.description

    def take_dependencies_off(self, earlier: "Module", shown: set[str]) -> None:
        """Take earlier's dependencies on modules not among shown, the modules a drawing holds: a drawing shows a
        dependency only as an arrow to a module on it, so one on a module it does not hold comes from earlier."""
        self.dependencies += [name for name in earlier.dependencies if name not in shown and name not in self.dependencies]

    def clone(self) -> "Module":
        cloned = type(self)(self.name, self.sequential_order)
        cloned.update_self(self)
        cloned.modules = [module.clone() for module in self.modules]
        cloned.classes = [oclass.clone() for oclass in self.classes]
        return cloned

    def load_module(self, source: "Module") -> "Module":
        """A module of this one's own kind for source, named and placed as it is; translating it fills the rest."""
        return type(self)(name=source.name, sequential_order=source.sequential_order)

    def load_class(self, source: OoadClass) -> OoadClass:
        """A class of the kind this module holds (``class_type``) for source, named and placed as it is; translating
        it fills the rest."""
        return self.class_type(name=source.name, sequential_order=source.sequential_order)

    def import_targets(self, file: Path, root: Path) -> List[str]:
        """Root-relative paths the relative script imports of its file reach; a language that reads its imports
        another way, as Python reads its syntax tree, names its own."""
        return ScriptImports(self.source_text).targets(file, root)

    @property
    def documentation(self) -> str:
        """The documentation the file this module was read from writes: its doc strings and comments. Only Python's
        is read; a string the code holds, such as a marker a rule looks for, is not documentation."""
        return ""

    def reconcile_children(self, source: "OoadNode") -> None:
        assert isinstance(source, Module)
        self._modules.reconcile(source.modules, self.load_module)
        self._classes.reconcile(source.classes, self.load_class)


class ModuleSourceFacts:
    """What the file and the folder a module was read from say, which the module makes once and keeps
    (``module.source_facts``): the file's text and the lines each class spans, what the file imports, the facts the
    folder's context files give, and what its public source files document."""

    def __init__(self, module: Module) -> None:
        self._module = module

    def take_lines(self, text: str) -> None:
        """Keep the text of the file the module was read from, and the span of each class in it."""
        self._module.source_text = text
        lines = text.split("\n")
        for oclass in self._module.classes:
            oclass.source_facts.take_lines(lines)

    def load(self, file: Path, root: Path) -> None:
        """Fill the facts the file the module was read from owns: what it imports, the classes it imports with the
        module each comes from, and which classes share it. The graph keeps each class apart from its module, so each class keeps its peers' names."""
        module = self._module
        module.dependencies = module.import_targets(file, root)
        module.imported_classes = ScriptImports(module.source_text).class_references(file, root)
        peer_names = [oclass.name for oclass in module.classes]
        for oclass in module.classes:
            oclass.peer_names = peer_names

    def load_folder(self, folder: Path) -> None:
        """Keep the facts a code folder's context files give, what its module card says, as the module's graph facts."""
        for name, fact in ModuleContext(folder).folder_facts().items():
            setattr(self._module, name, fact)

    def take_public_sources(self, internal_notes: List[str]) -> None:
        """Keep the facts the folder's public source files give, from the internal design notes each one's documentation
        carries (``internal_notes_in``): how many files there are, and whether any carries such notes."""
        public = PublicSources(internal_notes)
        self._module.public_source_files = public.count
        self._module.public_source_internal = public.internal_notes()


class CleanEngineeringModel(OoadNode, FormatAdapter):
    _semantic_type_name = "CleanEngineeringModel"
    # The kind of module this model holds; a format's model names its own.
    module_type: type = Module
    # Whether its format writes a model's prose: a class's intent, and the notes and calls under a member. A drawing
    # writes none, so a document written from one keeps the prose it already had.
    writes_prose = True

    def __init__(self, name: str | Graph = "", sequential_order: int = 1, graph: Optional[Graph] = None) -> None:
        opened = isinstance(name, Graph)
        if opened:
            graph = name
            name = "model"
        super().__init__(name, sequential_order, graph)
        self._modules = ModelChildren(self, "participants")

    @property
    def modules(self) -> List[Module]:
        return self._modules

    @modules.setter
    def modules(self, modules: List[Module]) -> None:
        self._modules.refill(modules)

    @property
    def modules_title(self) -> str:
        """The title a modules view is drawn under: the system's name, then what the view shows."""
        return f"{self.name or 'System'} - Modules Context"

    @property
    def is_modules_view(self) -> bool:
        """True when the model shows modules only: no class carries a member or a drawn relationship."""
        if not self.modules:
            return False
        classes = [oclass for module in self.modules for oclass in module.classes]
        for oclass in classes:
            if oclass.properties or oclass.operations:
                return False
            if any(relationship.kind for relationship in oclass.relationships):
                return False
        if any(module.dependencies or module.seam_terms for module in self.modules):
            return True
        if not classes:
            return True
        return all(not oclass.properties and not oclass.operations and not oclass.relationships for oclass in classes)

    def every_class(self) -> List[OoadClass]:
        """Every class in every module, nested modules included, in module order."""
        found: List[OoadClass] = []
        pending = list(self.modules)
        while pending:
            module = pending.pop(0)
            found.extend(module.classes)
            pending[:0] = module.modules
        return found

    def as_record(self) -> dict:
        return {
            "name": self.name,
            "modules": [module.as_record() for module in self.modules],
        }

    def update_self(self, source: "OoadNode") -> None:
        assert isinstance(source, CleanEngineeringModel)
        self.name = source.name

    def take_words_from(self, earlier: "CleanEngineeringModel") -> None:
        """Give each module and class this model still holds the words earlier held for it, where this model has none,
        and each module its dependencies on modules this model does not hold: a render from a drawing, which writes no
        prose and draws no arrow to a module it does not show, keeps them from the document it is written onto. Each
        module and class is found in earlier by its place under the same parent (``SamePlaces``), never by its name, so a module or class renamed in one format still keeps its words."""
        shown = {module.name for module in self.modules}
        earlier_modules, earlier_places = tree_places(earlier.modules, lambda module: module.modules)
        same_modules = SamePlaces(earlier_modules, earlier_places)
        mine, places = tree_places(self.modules, lambda module: module.modules)
        earlier_classes = [(oclass, (place, index)) for module, place in zip(earlier_modules, earlier_places) for index, oclass in enumerate(module.classes)]
        same_classes = SamePlaces([oclass for oclass, _place in earlier_classes], [place for _oclass, place in earlier_classes])
        for module, place in zip(mine, places):
            found = same_modules.of(module, place)
            if found is not None:
                module.take_words_from(found)
                module.take_dependencies_off(found, shown)
        for module, place in zip(mine, places):
            for index, oclass in enumerate(module.classes):
                found = same_classes.of(oclass, (place, index))
                if found is not None:
                    oclass.take_words_from(found)

    def clone(self) -> "CleanEngineeringModel":
        cloned = type(self)(self.name, self.sequential_order)
        for module in self.modules:
            cloned.modules.append(module.clone())
        return cloned

    def save(self) -> str:
        raise NotImplementedError(f"{type(self).__name__} must implement save")

    def parse(self, text: str, file: str = "") -> "CleanEngineeringModel":
        raise NotImplementedError(f"{type(self).__name__} must implement parse")

    def documentation_in(self, text: str) -> str:
        """What the source file holding text documents: its doc strings and comments, which only Python's are read. Text
        that does not parse raises ``UnreadableSource``, as its parse does."""
        self.parse(text)
        return ""

    def load_module(self, source: Module) -> Module:
        """A module of the kind this model holds (``module_type``) for source, named and placed as it is; translating
        it fills the rest."""
        return self.module_type(name=source.name, sequential_order=source.sequential_order)

    def reconcile_children(self, source: "OoadNode") -> None:
        assert isinstance(source, CleanEngineeringModel)
        self._modules.reconcile(source.modules, self.load_module)
