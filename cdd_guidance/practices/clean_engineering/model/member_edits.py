"""MemberEdits. A member of a class declared again, moved before another, or handed to another class, checked before any
line is written and written in each format that holds it: the card from the class the markdown format reads, the code on
the member's own lines, its body as a person wrote it."""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, List, Optional

from cdd_guidance.practices.clean_engineering.model.class_parts import ClassParts, members_called
from cdd_guidance.practices.clean_engineering.model.member_declaration import DeclaredParameter, MemberDeclaration
from cdd_guidance.practices.clean_engineering.model.member_head import MemberNotRedeclarable
from cdd_guidance.practices.clean_engineering.model.member_lines import MemberLines, MemberNotMovable
from cdd_guidance.practices.clean_engineering.model.member_place import MemberPlace
from cdd_guidance.practices.clean_engineering.model.operation import Operation, Parameter
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.python.python_imports import ReadImports
from cdd_guidance.practices.clean_engineering.model.type_refs import default_apart
from cdd_guidance.practices.clean_engineering.model.type_imports import TypeImports
from harness.annotations.name import Name
from harness.graph.file_texts import FileChangedOutside
from harness.graph.moved_in_graph import MovedInGraph
from harness.markdown.format import Format

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.base_class_model import OoadClass
    from cdd_guidance.practices.clean_engineering.model.member_overrides import MemberOverrides
    from harness.graph.graph import Node
    from harness.graph.location import Location

# The kinds that make a property an operation of its own, rather than a value the class's instances show.
_CALLED = ("static", "classmethod", "instance")
# The edits of a member written in code only where the code declares it: a member only the class's cards declare is
# taken off, renamed or declared again on the cards alone.
_WRITTEN_WHERE_DECLARED = ("remove_member", "rename_member", "rename_override", "edit_member")


class MemberEdits:
    """*MemberEdits* are the edits of the members of oclass, a class standing on its node of the knowledge graph, that
    keep the member: each edit its tools make is first checked against the graph, then written in each format."""

    def __init__(self, oclass: "OoadClass") -> None:
        self._class = oclass
        self._node = oclass._graph_node

    ## checked against the graph

    def redeclared(self, member: "Node", declared: MemberDeclaration) -> MemberDeclaration:
        """declared, refused when member cannot be declared so with its body kept (*MemberNotRedeclarable*)."""
        why = self._not_redeclared(member, declared)
        if why:
            raise MemberNotRedeclarable(member.path, declared.line, why)
        self._redeclared_in_each_code(member, declared)
        return declared

    def _redeclared_in_each_code(self, member: "Node", declared: MemberDeclaration) -> None:
        """Declare member again on the lines of each code that declares it, written nowhere, so a head that holds what
        the declaration cannot write back refuses the edit before its card is written. Code that cannot be read as the
        graph holds it, changed by hand since or with lines that do not parse, is told when the edit is written there."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import UnreadableSource

        for format, place in self._class.references.code_places.items():
            try:
                held = self._lines_in(format, place, "edit_member")
            except (FileChangedOutside, UnreadableSource):
                continue
            if held is not None and held[1].holds(member.name):
                held[1].redeclared(member.name, declared)

    def _not_redeclared(self, member: "Node", declared: MemberDeclaration) -> str:
        is_getter = member.has_fact("is_property") and bool(member.get_fact("is_property"))
        if member.type == "Property" and declared.is_operation and not is_getter:
            return "it is a field, so take it off and add the operation"
        if member.type == "Operation" and not declared.is_operation and declared.kind != "property":
            return "it is an operation, so write its parameters in brackets, or {property} to make it one"
        if declared.description is not None and not Format.from_extension(_suffix(member.source.file)).is_code:
            return "no code declares it, and its card writes no doc comment: a `//` line under a member is one of its invariants"
        if Name(declared.name).kebab != member.local_name and any(each.local_name == Name(declared.name).kebab for each in self._members_of(self._node)):
            return f"{self._class.name} already holds a member of that name"
        return ""

    def with_parameter(self, member: "Node", written: str, before: str) -> str:
        """The declaration of the operation member with the parameter written, just before the one called before, else
        last; every other parameter is named alone, so it stays as the operation has it."""
        names = self._parameters_of(member)
        at = self._parameter_place(member, names, before) if before else len(names)
        return f"{member.name}({', '.join([*names[:at], written.strip(), *names[at:]])})"

    def without_parameter(self, member: "Node", name: str) -> str:
        """The declaration of the operation member without the parameter called name."""
        names = self._parameters_of(member)
        at = self._parameter_place(member, names, name)
        return f"{member.name}({', '.join([*names[:at], *names[at + 1:]])})"

    def _parameters_of(self, member: "Node") -> list[str]:
        """Each parameter of member as a declaration names it, `loud?` for one a caller may leave out."""
        line = str(member.get_fact("card_line") or "") if member.has_fact("card_line") else ""
        declared = MemberDeclaration.read(line) if line else MemberDeclaration("", True)
        return [f"{each.name}{'?' if each.optional else ''}" for each in declared.parameters]

    def _parameter_place(self, member: "Node", names: list[str], name: str) -> int:
        """Where the parameter called name stands; refused when member has none (*MemberNotRedeclarable*)."""
        bare = [each.rstrip("?") for each in names]
        if name not in bare:
            raise MemberNotRedeclarable(member.path, f"{member.name}({', '.join(names)})", f"it has no parameter {name!r}")
        return bare.index(name)

    def moved_before(self, member: "Node", other: "Node") -> None:
        """Refuse a move of member before one of another kind (*MemberNotMovable*)."""
        if member.type != other.type:
            raise MemberNotMovable(member.path, f"it is a {member.type.lower()}, and {other.path} is a {other.type.lower()}: a class writes each kind together")

    def moved_to(self, member: "Node", path: str) -> None:
        """Refuse a move of member to the class at path when it cannot hold it (*MemberNotMovable*), judged on the code of
        that class and the classes related to it as their files are now (``refused_if_related_changed``): it holds a
        member of that name, or a class that extends it, at any depth, does, whose member would then override the one
        moved there (card adbdfb982e64)."""
        target = self._class_node(path)
        if target is None:
            raise MemberNotMovable(member.path, f"no class is at {path!r}")
        self.refused_if_related_changed(target)
        if target is self._node or any(each.local_name == member.local_name for each in self._members_of(target)):
            raise MemberNotMovable(member.path, f"{path} already holds a member of that name")
        references = self._class.references
        extending = next((each for each in references.classes_extending(target) if each is not self._node and self._holds_name(each, member)), None)
        if extending is not None:
            raise MemberNotMovable(member.path, f"{extending.name}, which extends {target.name}, holds a member of that name already, which would override it")
        declared_in = [format for format in member.places if Format(format).is_code]
        missing = [format for format in declared_in if format not in target.places]
        if missing:
            raise MemberNotMovable(member.path, f"no {missing[0]} declares {path}, so its body would be lost")

    def _holds_name(self, node: "Node", member: "Node") -> bool:
        return any(each.local_name == member.local_name for each in self._members_of(node))

    def _members_of(self, node: "Node") -> list:
        edges = node.practice.reading.in_graph.edge_index.leaving(node)
        return [edge.child for edge in edges if edge.child.type in ("Property", "Operation")]

    def _class_node(self, path: str) -> Optional["Node"]:
        nodes = self._node.practice.reading.in_graph.nodes_at_path(path)
        return next((node for node in nodes if type(self._class).loads_type(node.type)), None)

    def class_at(self, path: str, format: str) -> Optional["OoadClass"]:
        """The class at path, its tools naming it by its file in format; none when no file of format writes it."""
        node = self._class_node(path)
        place = node.places.get(format) if node is not None else None
        return type(self._class).from_graph_node(node, node.practice, place.file) if place is not None else None

    def held_name(self, read: "OoadClass", declaration: str) -> str:
        """The name read, the class as a format reads it, writes a member by that the graph would read as the one
        declaration writes, such as `_tidy` for `tidy(): None`; empty when it writes none."""
        local = Name(read.member_of(declaration).name).kebab
        return next((name for name in sorted(self._class.names_written(read)) if Name(name).kebab == local), "")

    def refused_if_name_taken(self, renamed: "Node", name: str) -> None:
        """Refuse name for renamed, a member of the class, when another of its members is at the path that name gives,
        or its constructor assigns a field of that very name (*MemberNotRenamable*), naming the line of the member, or
        of the class for such a field. A field kept behind a getter, `_total` behind `total`, is no other member, nor is
        one no file writes beside renamed: the code renamed by hand writes the card's member under its new name."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotRenamable

        files = {place.file for place in renamed.places.values()}
        others = [each for each in self._members_of(self._node) if each.name != renamed.name and files & {place.file for place in each.places.values()}]
        taken = next((each for each in others if each.local_name == Name(name).kebab), None)
        fields = self._node.get_fact("held_fields") or {} if self._node.source.file in files else {}
        if taken is None and (name == renamed.name or name not in fields):
            return
        source = (taken or self._node).source
        raise MemberNotRenamable(self._class, renamed.name, name, f"{source.file}:{source.start_line}", clashing=taken.name if taken is not None else name)

    def refused_if_written_onto_another(self, format: str, old: str, name: str) -> None:
        """Refuse writing in format the rename of the member called old to name when the class's file in format declares
        another member at the path name takes, `check_in` for `_check_in` renamed `check_in` (*MemberNotRenamable*),
        naming it and its line there, before a line is written: a rename a hand edit was taken for, as change 5690 was,
        wrote `self._check_in(` as `self.check_in(` inside `check_in` itself, and every chat's check-in waited on itself
        (issue 306). Nothing is refused once format's file no longer declares old, since the rename is taken there."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotRenamable

        place = self._node.places.get(format)
        if place is None:
            return
        declared = [each for each in self._members_of(self._node) if (at := each.places.get(format)) is not None and at.file == place.file]
        if not any(each.name == old for each in declared):
            return
        taken = next((each for each in declared if each.name != old and each.local_name == Name(name).kebab), None)
        if taken is not None:
            at = taken.places[format]
            raise MemberNotRenamable(self._class, old, name, f"{at.file}:{at.line}", clashing=taken.name)

    def refused_if_not_declared_in_code(self, renamed: "Node") -> None:
        """Refuse a rename of renamed, a member the class's code declares nowhere a read finds one, when that code names
        it on the class's own object, such as a field an operation assigns after the object is built
        (*MemberNotDeclaredInCode*), naming the first such line: only the card would take the new name, and every line of
        code would keep the old one. A member only the cards declare, which no code names, is renamed on the cards."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotDeclaredInCode

        if any(each.name == renamed.name for each in self._class._code_members()):
            return
        at = self._class.references.own_object_naming(renamed.name)
        if at:
            raise MemberNotDeclaredInCode(self._class, renamed.name, at)

    def refused_if_overrides_taken(self, overrides: "MemberOverrides", name: str) -> None:
        """Refuse name for the members of overrides, which are renamed together, when the class of one holds it already,
        or a class that one extends or that extends it does, whose member would then override theirs or be overridden by
        it (*MemberNotRenamable*)."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotRenamable

        if (taken := overrides.taken()) is not None:
            member, declaring, related, held, extends = taken
            relation = f"which extends {declaring.name}" if extends else f"which {declaring.name} extends"
            raise MemberNotRenamable(self._class, member.name, name, f"{held.source.file}:{held.source.start_line}", f"{related.name}, {relation}")

    def refused_if_held(self, read: "OoadClass", declaration: str, members: Optional[MemberLines] = None) -> None:
        """Refuse the member declaration writes when read, the class as the file its tools name it by writes it, holds
        it already (*MemberAlreadyHeld*), naming the line that does: the graph's line for the member in that file, or,
        for a field only the constructor assigns, the one of members, the class's lines, that assigns it."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberAlreadyHeld

        held = self.held_name(read, declaration)
        if not held:
            return
        file = self._class.change_file
        local = Name(held).kebab
        lines = [place.line for each in self._members_of(self._node) if each.local_name == local for place in each.places.values() if place.file == file]
        start = next((place.line for place in self._node.places.values() if place.file == file), self._node.source.start_line)
        if not lines and members is not None and members.assigns(held):
            lines = [start + members.assigned_at(held)]
        raise MemberAlreadyHeld(self._class, held, f"{file}:{lines[0] if lines else start}")

    def refused_if_inherited(self, member: "Property | Operation", declaration: str = "") -> None:
        """Refuse member, about to be added to the class, when a class it extends, at any depth, declares one of its name
        (*MemberInherited*), naming the nearest such class and the line that declares it: the member would be added with
        no body, so it would hide the one inherited as the program runs (issue 270). A constructor is each class's own,
        and so is a value given, by declaration, to a field the class inherits, such as `builds_on = ("cdd_tool",)` on a
        pattern: it has no body to lose, and is how a class says its own value of the field (card 0a1680370efc).
        The classes it extends are read as their code is now (``refused_if_related_changed``): a member given a base by hand
        since the graph read it was not seen, and the stub hid it (card cfdeb2b4f07b). The class's own code is not
        refused here: its write takes a hand edit in as the file holds it (``WritesWaiting.edited_as_read``), where a
        refusal had the edit made again on the file as read and wrote a member the person had written there a second
        time (card 34030b28e0a1)."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberInherited

        if self._class.is_constructor(member):
            return
        self.refused_if_related_changed()
        local = Name(member.name).kebab
        for base in self._class.references.classes_extended(self._node):
            held = next((each for each in self._members_of(base) if each.local_name == local), None)
            if held is not None and not (held.type == "Property" and _gives_a_value(declaration)):
                raise MemberInherited(self._class, held.name, base.name, f"{held.source.file}:{held.source.start_line}")

    def refused_if_field_unknown(self, member: "Property | Operation") -> None:
        """Refuse member, a constructor about to be added to the class, when a parameter of it names a read-only property,
        the class's own or one it inherits, whose getter in the class's code answers no one field
        (*FieldBehindPropertyUnknown*), before any line is written: the constructor would set a field nothing reads. A
        class that holds a constructor already is left to refuse the second (*MemberAlreadyHeld*)."""
        if not self._class.is_constructor(member):
            return
        for format, place in self._node.places.items():
            held = self._lines_in(format, place, "new_member") if Format(format).is_code else None
            if held is None:
                continue
            read = held[1].read
            if read.constructor() is not None:
                continue
            read.inherited_accessors = tuple(self._inherited_accessors(format))
            for name, _hint, _default in read.constructor_parameters(member):
                read.field_behind(name)

    def refused_if_related_changed(self, target: "Node | None" = None) -> None:
        """Refuse a member edit before it decides from what the graph holds of other classes' code, when a code file of
        a class this one extends or that extends it, at any depth, changed by hand since the graph read it
        (*FileChangedOutside*); with target, the class a member moves to, that class's code and the code of the classes
        it extends and that extend it, at any depth, too (card adbdfb982e64). The edit then reads that file into the graph and is made again on what it now holds
        (``PersistentNode._after_hand_edit``), so a member given one of them by hand is seen: a rename onto its name, or
        a move into a class given one of the member's name, is refused instead of written over it (card 34030b28e0a1).
        Every member edit that decides from another class's members calls this one check: ``new_member``,
        ``rename_member``, ``edit_member`` and ``move_member_to``. The class's own code file alone is not refused: its
        own write takes a hand edit in (``WritesWaiting.edited_as_read``)."""
        references = self._class.references
        related = [*references.classes_extended(self._node), *references.classes_extending(self._node)]
        if target is not None and target is not self._node:
            related += [target, *references.classes_extended(target), *references.classes_extending(target)]
        texts, root = self._class.persisted_on.file_texts, self._class._source_root
        for file in {place.file for each in related for format, place in each.places.items() if Format(format).is_code}:
            texts.refused_if_changed_outside(root / file)

    ## written in code

    def written_in_code(self, format: str, place: Optional["Location"], operation: str, arguments: dict[str, Any], logged: bool) -> bool:
        """Write operation, a member added, renamed, taken off, declared again or moved before another, on the lines of the
        class's declaration in format, every line of every body as it was; whether the declaration is there. An edit the
        change log keeps (logged) counts as written where the code is already as it leaves it (``span_holds_edit``)."""
        held = self._lines_in(format, place, operation)
        if held is None:
            return False
        lines, members = held
        if logged and self._class.span_holds_edit(members.read, operation, arguments):
            return True
        if operation in _WRITTEN_WHERE_DECLARED and self._declared_by_no_name(members, arguments):
            return True
        if operation == "new_member":
            self.refused_if_held(members.read, arguments["declaration"], members)
            member = self._class.member_of(arguments["declaration"])
            inherited = self._inherited_accessors(format) if self._class.is_constructor(member) else []
            written = members.added(member, MemberDeclaration.read(arguments["declaration"]).kind, inherited)
        elif operation == "remove_member":
            written = self._taken_off(members, arguments)
        elif operation in ("rename_member", "rename_override"):
            if self._is_only_assigned(members, arguments):
                return True
            written = members.renamed(self._held_as(members, arguments), arguments["name"])
        elif operation == "edit_member":
            declared = MemberDeclaration.read(arguments["declaration"], arguments.get("description", ""))
            written = members.redeclared(self._held_as(members, arguments, declared.name), declared)
        else:
            return self._moved_before_in_code(members, lines, arguments)
        return self._types_written(format, place, lines, written, logged)

    def _types_written(self, format: str, place: Optional["Location"], lines: Any, written: List[str], logged: bool, given: ReadImports = ReadImports([], [])) -> bool:
        """Write written, the class's lines as an edit of its members leaves them, over lines, with the import of each
        type a member names that the file does not have, and of given, those a member moved here needs (*TypeImports*);
        whether they were written."""
        imports = TypeImports(self._class, format, place)
        told, needed = imports.told(list(lines.text), written, logged, given)
        return lines.rendered_over(lines.text, told) and imports.put_in(needed)

    def _declared_by_no_name(self, members: MemberLines, arguments: dict[str, Any]) -> bool:
        """Whether the code neither declares nor assigns the member an edit names, by the name it had before the edit or
        the one the edit gives it, as code declares no member only the class's cards declare: the edit has nothing to
        write there, so the code is left as it is (card 1773026f777c)."""
        names = [name for name in (arguments["named_before"]["member"], self._class._renamed_to(arguments)) if name]
        return not any(members.holds(name) or members.assigns(name) for name in names)

    @staticmethod
    def _is_only_assigned(members: MemberLines, arguments: dict[str, Any]) -> bool:
        """Whether the member a rename names is a field the class's constructor assigns and no line declares, which the
        rename writes with the places that name it on an object."""
        named = (arguments["named_before"]["member"], arguments["name"])
        return not any(members.holds(each) for each in named) and any(members.assigns(each) for each in named)

    def _taken_off(self, members: MemberLines, arguments: dict[str, Any]) -> List[str]:
        """The class's lines without the member the edit names: a member its code declares, else a field only its
        constructor assigns (``self.root = ""``), which the code's own read of the class holds no line of."""
        named = arguments["named_before"]["member"]
        if not members.holds(named) and members.assigns(named):
            return members.assignment_taken_out(named)
        return members.removed(self._held_as(members, arguments))

    def _moved_before_in_code(self, members: MemberLines, lines: Any, arguments: dict[str, Any]) -> bool:
        """Write the member just before the other, taken out and put in as one write, so no failure between the two
        loses it (card c482c64b2805)."""
        name, other = self._held_as(members, arguments), self._held_as(members, arguments, argument="other")
        if members.stands_before(name, other):
            return True
        lines.written_in_turn(members.taken_out(name), members.moved_before(name, other))
        return True

    def _inherited_accessors(self, format: str) -> list:
        """The getters and setters of each class the class extends, at any depth, nearest first, as their code in format
        declares them, so a constructor added sets the field behind a read-only property the class inherits."""
        found = []
        for base in self._class.references.classes_extended(self._node):
            place = base.places.get(format)
            held = MemberEdits(type(self._class).from_graph_node(base, base.practice, place.file))._lines_in(format, place, "new_member") if place is not None else None
            found += held[1].read.accessors() if held is not None else []
        return found

    def _lines_in(self, format: str, place: Optional["Location"], operation: str) -> Optional[tuple]:
        """The lines of the class's declaration in format, and each member's among them; none where none declares it."""
        written = self._class._written_by(format)
        lines = written.span_lines_edited(self._class.persisted_on.file_texts, place, operation)
        read = written.span_read(lines.text, self._class._formats_writing(format).adapter_class(format)) if lines is not None else None
        return (lines, MemberLines(read, lines.text)) if read is not None else None

    def _held_as(self, members: MemberLines, arguments: dict[str, Any], renamed: str = "", argument: str = "member") -> str:
        """The name the declaration holds the member argument names by: the one it had before the edit, else the one the
        edit gives it, as when the edit is written a second time; refused when it holds neither."""
        from cdd_guidance.practices.clean_engineering.model.base_class_model import MemberNotOnClass

        named = arguments["named_before"][argument]
        found = next((name for name in (named, renamed) if name and members.holds(name)), None)
        if found is None:
            raise MemberNotOnClass(self._class, arguments[argument])
        return found

    ## grouped on its card

    def grouped_in_code(self, format: str, place: Optional["Location"], arguments: dict[str, Any]) -> Optional[bool]:
        """Write the member the class's card groups under a concept just after the last member of its kind its group
        holds in format's code (*MemberPlace*), taken out and put in as one write, as a move before another is; whether
        the declaration is there. Code that declares no other member of the group of its kind is left as it is (card
        31664f1306fc). None for code that writes concepts of its own, which the class's own render writes."""
        held = self._lines_in(format, place, "group_member")
        if held is None:
            return False
        lines, members = held
        if members.read.concepts:
            return None
        name, card = arguments["named_before"]["member"], self._card_grouping(arguments)
        after = MemberPlace(card, members).after(name) if card is not None else None
        if after is None or members.stands_before(after.name, name):
            return True
        lines.written_in_turn(members.taken_out(name), members.moved_after(name, after.name))
        return True

    def _card_grouping(self, arguments: dict[str, Any]) -> Optional["OoadClass"]:
        """The class as its card writes it, with the member grouped under the concept the edit names, whether the card
        took the edit before its code or takes it after; none for a class no card writes."""
        card = self._class if self._class.span_is_card else self._class.on_its_card()
        if card is None:
            return None
        written = card.as_written()
        ClassParts(written).made("group_member", arguments)
        return written

    ## handed to another class

    def handed_over(self, format: str, place: Optional["Location"], arguments: dict[str, Any], logged: bool) -> bool:
        """Write the member on the class at the path to, then take it off this one, in format; whether both were there.
        Written on the other class first, so a member no line of it can be written for is not lost."""
        target = self.class_at(arguments["to"], format)
        if Format(format).is_code:
            return self._handed_over_in_code(format, place, target, arguments, logged)
        carried = {**arguments, "carried": []}
        if not self._class._span_rendered(format, place, "member_read", carried):
            return False
        if target is not None and carried["carried"]:
            target._span_rendered(format, target._own_place, "member_taken_in", carried)
        return self._class._span_rendered(format, self._place_again(format, place), "member_handed_over", carried)

    def _handed_over_in_code(self, format: str, place: Optional["Location"], target: Optional["OoadClass"], arguments: dict[str, Any], logged: bool) -> bool:
        held = self._lines_in(format, place, "move_member_to")
        taking = target.member_edits._lines_in(format, target._own_place, "move_member_to") if target is not None else None
        if held is None or taking is None:
            return False
        named = arguments["named_before"]["member"]
        if logged and not held[1].holds(named) and taking[1].holds(named):
            return True
        name = self._held_as(held[1], arguments)
        block = held[1].block(name)
        given = TypeImports(self._class, format, place).read_by(block, TypeImports(target, format, target._own_place))
        held[0].refused_if_unreadable(held[1].taken_out(name))
        if not target.member_edits._types_written(format, target._own_place, taking[0], taking[1].put_in(block, held[1].member(name)), logged, given):
            return False
        lines, members = self._lines_in(format, self._place_again(format, place), "move_member_to")
        return lines.rendered_over(lines.text, members.taken_out(name))

    def _place_again(self, format: str, place: Optional["Location"]) -> Optional["Location"]:
        """The class's place in format now that lines were written above it; none for the file it was read from."""
        return self._node.places.get(format) if place is not None else None

    ## written on a card

    def made_on(self, read: "OoadClass", operation: str, arguments: dict[str, Any]) -> None:
        """Make operation on read, the class as its card was read; a member the card does not list, such as a private
        one, changes nothing there."""
        if operation == "member_taken_in":
            read.member_put_on(arguments["carried"][0])
            return
        held = members_called(read, arguments["named_before"]["member"])
        if operation == "edit_member":
            declared = MemberDeclaration.read(arguments["declaration"], arguments.get("description", ""))
            for member in (held or members_called(read, declared.name))[:1]:
                CardMember(read, member).declared(declared)
        elif operation == "move_member_before":
            others = members_called(read, arguments["named_before"]["other"])
            if held and others and isinstance(held[0], Property) == isinstance(others[0], Property):
                CardMember(read, held[0]).moved_before(others[0])
        elif operation == "member_read":
            arguments["carried"] += [each.clone() for each in held[:1]]
        elif held:
            read.member_taken_off(held[0].name)

    ## taken by the graph

    def target_taken(self, arguments: dict[str, Any], format: str) -> None:
        """Have the graph take the member just written on the class at the path to in format, as a read of that file
        gives it: with the class read again from its card, or its members from its code, and the card's line for it."""
        target = self.class_at(arguments["to"], format)
        if target is None:
            return
        node, name = target._graph_node, arguments["named_before"]["member"]
        moved = MovedInGraph(node.practice.reading.in_graph, node.source.file)
        if node.source.file == target.change_file and target.span_is_card:
            target.read_again_from_span(moved)
        elif not target.span_is_card:
            target._members_read_again(moved, {"named_before": {"member": name}})
        elif any(each.name == name for each in target._code_members()):
            target._member_carded(target.change_file, name)
        elif not target._code_active:
            target._member_added(name)


class CardMember:
    """*CardMember* is member as oclass, a class read from its card, holds it, declared again or moved in its place: its
    calls and its concept stay its own, and its notes too unless the declaration gives it a description, written in
    their place."""

    def __init__(self, oclass: "OoadClass", member: "Property | Operation") -> None:
        self._class = oclass
        self._member = member

    def declared(self, declared: MemberDeclaration) -> None:
        """Have the card write the member as declared says."""
        member, name = self._member, self._member.name
        if isinstance(member, Operation) and declared.kind == "property":
            self._shown_as(declared)
        elif isinstance(member, Operation):
            self._operation_declared(member, declared)
        elif declared.kind in _CALLED:
            self._called_for(declared)
        else:
            self._property_declared(member, declared)
        if isinstance(member, Property):
            self._constructor_follows(name, declared)
        if declared.description:
            member.described(declared.description)

    def _operation_declared(self, member: Operation, declared: MemberDeclaration) -> None:
        held = {each.name.rstrip("?"): each for each in member.parameters}
        if not self._class.is_constructor(member):
            member.name = declared.member().name
            member.return_type = declared.type_hint or member.return_type
        member.is_static = declared.kind in ("static", "classmethod") if declared.kind else member.is_static
        member.parameters = [_parameter_declared(each, order, held.get(each.name)) for order, each in enumerate(declared.parameters, start=1)]

    def _property_declared(self, member: Property, declared: MemberDeclaration) -> None:
        hint, default = default_apart(member.type_hint)
        default = default if declared.default is None else declared.default
        member.name = declared.name
        member.type_hint = f"{declared.type_hint or hint}{f' = {default}' if default else ''}"
        written = declared.member()
        if isinstance(written, Property) and written.stereotype:
            member.stereotype = written.stereotype
        member.arrow.derive()

    def _called_for(self, declared: MemberDeclaration) -> None:
        """Write a property the code now has callers call, a getter made an operation, as the operation it is."""
        operation = Operation(declared.name, return_type=declared.type_hint or self._member.type_hint)
        operation.callees, operation.invariants = list(self._member.callees), list(self._member.invariants)
        self._operation_declared(operation, declared)
        self._replaced_by(operation)

    def _shown_as(self, declared: MemberDeclaration) -> None:
        """Write an operation the code now shows as a property, by a getter, among the card's properties, as a property
        added with that kind is written."""
        shown = Property(declared.name, type_hint=declared.type_hint or self._member.return_type)
        shown.callees, shown.invariants = list(self._member.callees), list(self._member.invariants)
        self._replaced_by(shown)

    def _replaced_by(self, written: "Property | Operation") -> None:
        """Write written on the card in place of the member, among the members of its own kind."""
        concept = self._member.concept
        self._class.member_taken_off(self._member.name)
        self._class.member_put_on(written)
        if concept is not None:
            concept.group(written)

    def _constructor_follows(self, name: str, declared: MemberDeclaration) -> None:
        """Give the constructor's parameter that sets the property called name the name and type declared gives it."""
        for constructor in (each for each in self._class.operations if self._class.is_constructor(each)):
            for parameter in (each for each in constructor.parameters if each.name == name):
                parameter.name, parameter.type_hint = declared.name, declared.type_hint or parameter.type_hint

    def moved_before(self, other: "Property | Operation") -> None:
        """Write the member just before other, in the concept other serves."""
        members = self._class.properties if isinstance(self._member, Property) else self._class.operations
        left = [each for each in members if each is not self._member]
        at = next(index for index, each in enumerate(left) if each is other)
        ordered = [*left[:at], self._member, *left[at:]]
        if isinstance(self._member, Property):
            self._class.properties = ordered
        else:
            self._class.operations = ordered
        if other.concept is not None:
            other.concept.group(self._member)
        elif self._member.concept is not None:
            self._member.concept.release(self._member)
        self._member.outside_groups = other.outside_groups


def _suffix(file: str) -> str:
    return "." + file.rsplit(".", 1)[-1]


def _parameter_declared(declared: DeclaredParameter, order: int, held: Optional[Parameter]) -> Parameter:
    """The parameter as declared writes it at order, keeping the type and the default of held, the parameter of its
    name the operation had, where it writes none; a default written with nothing after its `=` is taken off."""
    type_hint = declared.type_hint or (held.type_hint if held is not None else "")
    default = (held.default if held is not None else "") if declared.default is None else declared.default
    return Parameter(f"{declared.name}{'?' if declared.optional else ''}", order, type_hint, default)


def _gives_a_value(declaration: str) -> bool:
    """Whether declaration declares a field with a value of its own, `kind: str = "runner"`, not an operation."""
    if not declaration:
        return False
    declared = MemberDeclaration.read(declaration)
    return not declared.is_operation and bool(declared.default)
