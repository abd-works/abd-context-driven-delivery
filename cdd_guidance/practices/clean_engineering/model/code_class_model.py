"""One code render for every language - the walk and the body rule. Each language's module, class, property, and
operation are subclasses of the domain parts that spell their own lines."""

from __future__ import annotations

import re
import textwrap
from functools import cached_property
from pathlib import Path
from typing import TYPE_CHECKING, List, Optional

from cdd_guidance.practices.clean_engineering.model.concepts import ConceptComments, place_of
from cdd_guidance.practices.clean_engineering.model.base_class_model import (
    CleanEngineeringModel,
    Module,
    OoadClass,
    UnreadableSource,
    is_interface_name,
)
from cdd_guidance.practices.clean_engineering.model.c_family_parse import CFamilyParse
from cdd_guidance.practices.clean_engineering.model.class_stereotypes import DocComment
from cdd_guidance.practices.clean_engineering.model.code_lines import ClassDeclarationLines, CodeLines
from cdd_guidance.practices.clean_engineering.model.code_names import unclosed_bracket
from cdd_guidance.practices.clean_engineering.model.markdown.class_card import member_declared
from cdd_guidance.practices.source_code import BodyTranslation, CodeBody, CodeLanguage, TranslatedBody
from cdd_guidance.practices.clean_engineering.model.member_head import BraceMemberHead, MemberHead
from cdd_guidance.practices.clean_engineering.model.operation import Operation
from cdd_guidance.practices.source_code import SourceText
from cdd_guidance.practices.clean_engineering.model.property import Property
from cdd_guidance.practices.clean_engineering.model.source_facts import (
    CONSTRUCTOR_NAMES,
    CodeClassSourceFacts,
    OperationShape,
)
from cdd_guidance.practices.source_code import MeasuredBody
from harness.graph.location import Location
from harness.graph.persistent_node import OwnLinesNotWritten
from harness.guidance.practice_formats import Written

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.python.python_imports import PythonImports
    from cdd_guidance.practices.clean_engineering.model.python.python_loads import PythonLoads
    from cdd_guidance.practices.clean_engineering.model.python.python_types import PythonTypes
    from harness.graph.file_texts import FileTexts


class CodeProperty(Property):
    """A property as one language writes it."""

    language: CodeLanguage

    def note_lines(self) -> List[str]:
        """The stereotype the model names, then origin, cardinality, and invariants, each as a comment."""
        notes = [f"<< {self.stereotype} >>"] if self.stereotype else []
        notes.extend(self.notes())
        return [f"{self.language.indent}{self.language.comment(note)}" for note in notes]

    def lines(self, contract: bool) -> List[str]:
        """The property's declaration in a class, or in a contract when contract is true."""
        raise NotImplementedError(f"{type(self).__name__} must spell its lines")


# The dash a markdown model writes between a type and the note after it: `email: string — identity`.
_NOTE_DASH = " — "


class CodeOperation(Operation):
    """An operation as one language writes it. A brace-language parser gives it the statements inside its braces, and
    it measures them itself once its class holds it, so it reads its own class, body, and parameters."""

    language: CodeLanguage
    # The measures a tool supplies of a file a read names, each kept only once the tool has supplied it: the paths
    # through it and its readability score. Its lines and its parameters are facts every read already keeps.
    paths_through: int
    readability_score: int
    graph_facts = (
        *Operation.graph_facts,
        "max_control_flow_depth",
        "has_bare_catch",
        "swallows_exceptions",
        "unreadable_read_as_empty",
        "unnamed_literal_numbers",
        "paths_through",
        "readability_score",
    )

    def __init__(self, name: str, sequential_order: int = 0, return_type: str = "") -> None:
        super().__init__(name, sequential_order, return_type)
        # The measures the rules read from its written body, each at its clean value until the body is measured.
        self.max_control_flow_depth: int = 0
        self.has_bare_catch: bool = False
        self.swallows_exceptions: bool = False
        # The failure to parse or decode a catch of its body answers with an empty value, by name; empty when none does.
        self.unreadable_read_as_empty: str = ""
        self.unnamed_literal_numbers: list[str] = []
        # The statements inside its braces as written, which the brace-language measures read.
        self._brace_text = SourceText("")

    def take_brace_body(self, text: str, callees: List[str]) -> None:
        """Keep the statements inside its braces as its body, with the operations they call."""
        self.callees = callees
        self.source_facts.take_body(text, self.language)
        self._brace_text = SourceText(text)
        self.line_count = max(1, len([line for line in text.splitlines() if line.strip()]))
        self.source_facts.take_body_fingerprint(text)

    def load_brace_body_facts(self) -> None:
        """Fill the facts the rules measure on its brace-language body."""
        measured = self._brace_text
        self.measure_body(measured)
        self.peer_private_access = measured.collaborators.reaches_peer_private(self._own_objects(), self._own_members())
        if self.is_constructor_of(self.parent):
            parameters = frozenset(parameter.name for parameter in self.parameters if parameter.name)
            self.constructed_types = measured.collaborators.built(parameters, self.line or 1)

    def measure_body(self, body: MeasuredBody) -> None:
        """Keep what the rules measure in its body, which its parser read as a span of text or as a syntax tree."""
        self.max_control_flow_depth = body.control_flow_depth()
        self.has_bare_catch = body.catches_everything()
        self.swallows_exceptions = body.swallows()
        self.unreadable_read_as_empty = body.unreadable_read_as_empty()
        self.unnamed_literal_numbers = body.unnamed_numbers()

    def _copy_measures_from(self, source: "Operation") -> None:
        """Copy the measures the parser took of source's body as well, when source was read from code too."""
        super()._copy_measures_from(source)
        if not isinstance(source, CodeOperation):
            return
        self.max_control_flow_depth = source.max_control_flow_depth
        self.has_bare_catch = source.has_bare_catch
        self.swallows_exceptions = source.swallows_exceptions
        self.unreadable_read_as_empty = source.unreadable_read_as_empty
        self.unnamed_literal_numbers = list(source.unnamed_literal_numbers)

    def _own_objects(self) -> frozenset[str]:
        """The names its body holds an object of its own class by, since privacy is per class: the class itself, each
        parameter typed as it (``other: Money``), and each local it builds with ``new`` of it."""
        owner = self.owner
        if not owner:
            return frozenset()
        typed = re.compile(rf"\b{re.escape(owner)}\b")
        parameters = {parameter.name for parameter in self.parameters if parameter.name and typed.search(parameter.type_hint or "")}
        return frozenset({owner, *parameters, *self._brace_text.collaborators.locals_built_of(owner)})

    def _own_members(self) -> frozenset[str]:
        """The operations and fields the class that holds it declares, which any object of that class may read."""
        holder = self.parent
        if not isinstance(holder, OoadClass):
            return frozenset()
        return holder.member_names()

    def doc_text(self) -> str:
        """The operation's own description. A description joined from its comments is not documentation."""
        joined = "\n".join(invariant.text for invariant in self.invariants)
        return "" if self.description == joined else self.description

    def signature(self, contract: bool) -> List[str]:
        """The lines that open the operation: its doc comment, decorators, and head."""
        raise NotImplementedError(f"{type(self).__name__} must spell its signature")

    def is_constructor_of(self, oclass: OoadClass) -> bool:
        return self.name == oclass.name or self.name in CONSTRUCTOR_NAMES

    def answers_to(self, oclass: OoadClass, operation_name: str) -> bool:
        """True for its own name; "constructor" finds the constructor in any language."""
        return self.name == operation_name or (operation_name in CONSTRUCTOR_NAMES and self.is_constructor_of(oclass))


class CodeClass(OoadClass):
    """A class as one language writes it: its doc comment, its declaration, its constructor, and its close. Only a
    class read from code is one, so only it declares the measures of its code, which its source facts fill when they
    load; a class read from a markdown model document has none of them."""

    language: CodeLanguage
    property_type: type = CodeProperty
    operation_type: type = CodeOperation
    # How its language writes a member's declaration over its own lines.
    member_head_type: type[MemberHead] = BraceMemberHead
    # The measures the reader keeps of a file a read names, each kept only once a tool has supplied it: its total complexity, the
    # classes it depends on, and the groups of its methods that share no data with one another.
    total_complexity: int
    classes_depended_on: int
    unshared_method_groups: int
    inherited_accessors: tuple[CodeOperation, ...] = ()
    """The getters and setters of the classes it extends, which a constructor added reads its fields from (``field_behind``)."""
    graph_facts = (
        *OoadClass.graph_facts,
        "method_count",
        "operation_shapes",
        "property_names",
        "constructs",
        "prose_comment",
        "prototype_swap",
        "total_complexity",
        "classes_depended_on",
        "unshared_method_groups",
    )

    def renamed_on_own_lines(self, lines: CodeLines, name: str) -> None:
        """Write name as the class's name on its declaration line, the first of its own lines that declares a class of
        its name, its decorators, bases, bodies, comments and every other line as they were. Only that line is written:
        a render of the whole class by its language's adapter writes a field its constructor declares apart and leaves
        out comments, so it lines up with the file's lines nowhere near the declaration. A class whose lines declare name
        already, as once a person renamed it there by hand, has nothing to write; one whose lines declare neither its
        name nor name is not renamed (*OwnLinesNotWritten*)."""
        declared = re.compile(rf"\bclass\s+{re.escape(self.name)}\b")
        text = lines.text
        at = next((index for index, line in enumerate(text) if declared.search(line)), None)
        if at is None:
            if any(re.search(rf"\bclass\s+{re.escape(name)}\b", line) for line in text):
                return
            raise OwnLinesNotWritten(self, "rename")
        renamed = declared.sub(f"class {name}", text[at], count=1)
        lines.rendered_over(text, [*text[:at], renamed, *text[at + 1:]])

    def span_written(self, lines: CodeLines, read: "CodeClass", before: List[str]) -> bool:
        """Write read, the class once edited, over lines, its declaration as rendered before the edit (before): an edit
        that changes the declaration line alone, such as its bases given, is written on that line of the file alone
        (``_declaration_written``), as a rename is, since a render of the whole class leaves out what its language's
        adapter does not read, such as a field with a value or a getter's `get`, and lines up with the file's lines
        nowhere near the declaration (card 16bdb756ecda: ooad-class.set_bases on BoardClient in board-client.tsx wrote
        nothing); any other edit as every node's is."""
        after = self.span_render(read)
        changed = [index for index, (old, new) in enumerate(zip(before, after)) if old != new] if len(before) == len(after) else []
        if len(changed) == 1 and self._class_declared_at(before[changed[0]]) is not None:
            return self._declaration_written(lines, after[changed[0]])
        return lines.rendered_over(before, after)

    def _class_declared_at(self, line: str) -> Optional[int]:
        """Where line declares this class, the column just after its name and the type parameters written after it, such
        as `<T>`; none when line declares no class of its name."""
        found = re.search(rf"\bclass\s+{re.escape(self.name)}\b", line)
        if found is None:
            return None
        at = found.end()
        if not line[at:].lstrip().startswith("<"):
            return at
        depth, at = 0, line.index("<", at)
        for index in range(at, len(line)):
            depth += {"<": 1, ">": -1}.get(line[index], 0)
            if depth == 0:
                return index + 1
        return None

    def _declaration_written(self, lines: CodeLines, rendered: str) -> bool:
        """Write the declaration line rendered gives the class over the line of the file that declares it: what rendered
        writes after the class's name, such as ` extends Base {`, in place of what the file writes there, the file's own
        words before it, `export`, decorators on the line and type parameters kept; whether it was written. A file
        whose declaration does not end its line the way rendered does, as one whose bases run onto the next line, is not
        written."""
        text = lines.text
        at = next((index for index, line in enumerate(text) if self._class_declared_at(line) is not None), None)
        rendered_from = self._class_declared_at(rendered)
        if at is None or rendered_from is None or not rendered.rstrip() or not text[at].rstrip().endswith(rendered.rstrip()[-1]):
            return False
        written = text[at][:self._class_declared_at(text[at])] + rendered[rendered_from:].rstrip()
        return lines.rendered_over(text, [*text[:at], written, *text[at + 1:]])

    def span_lines(self, texts: FileTexts, place: Optional[Location]) -> CodeLines:
        """Its declaration in the code file, at place, else where it is read from: its class's lines with the
        decorator lines just above them, which write its stereotypes, and a script's doc comment above those, which
        writes its description."""
        node = self._graph_node
        at = place or Location(node.source.file, node.source.start_line, node.source.end_line)
        held = texts.of(Path(node.practice.reading.in_graph.source_root) / at.file)
        start = at.line
        while start > 1 and held[start - 2].strip().startswith("@"):
            start -= 1
        return CodeLines(node, texts, Location(at.file, self._doc_comment_start(held, start), at.end_line), self)

    def refused_if_unreadable(self, file: str, before: List[str], after: List[str]) -> None:
        """Refuse after, the lines an edit would leave file with, when its language could not read them
        (*UnreadableSource*), naming file and the line: for a brace language, a bracket with no other, when before, the
        lines file has, left none so."""
        line = unclosed_bracket(after)
        if line and not unclosed_bracket(before):
            raise UnreadableSource(f"{file} is left as it was: the edit would leave a bracket with no other at line {line}")

    def declaration_lines(self, texts: FileTexts, place: Optional[Location]) -> "ClassDeclarationLines":
        """Its declaration in the code file, as ``span_lines`` spans it, as the lines a class added just after it is
        put in after; a class at no line refuses the add (*OwnLinesNotWritten*, at line 0)."""
        spanned = self.span_lines_edited(texts, place, "add")
        return ClassDeclarationLines(self._graph_node, texts, spanned.place, self)

    def declared_beside(self, name: str, description: str, adapter: type) -> List[str]:
        """The declaration of a new class of its language called name, description its doc comment, as adapter, its
        language's model, writes a class (``render_class``): a blank line first, which parts it from the class above; a
        script exports it as it does this class."""
        model, declared = adapter(), type(self)(name, 1, intent=description.strip())
        declared.exported = self.exported
        return model.render_class(declared, [], model)

    def _doc_comment_start(self, held: List[str], start: int) -> int:
        """The line the doc comment just above line start opens on, `/**` to `*/`, in held, its file's lines; start
        itself when no doc comment ends just above it, as in Python, whose doc comment is inside the class."""
        if start < 2 or not held[start - 2].strip().endswith("*/"):
            return start
        opening = start - 1
        while opening > 1 and not held[opening - 1].strip().startswith("/**"):
            opening -= 1
        return opening if held[opening - 1].strip().startswith("/**") else start

    def member_of(self, declaration: str) -> "Property | Operation":
        """The member declaration writes in a class card's notation, such as `position: int`, as a member of this
        class's language (*member_declared*)."""
        member = member_declared(declaration)
        return self.load_property(member) if isinstance(member, Property) else self.load_operation(member)

    def writes_properties_as_getters(self) -> bool:
        """Whether a property added to this class is written as a getter rather than a field: only a language that
        writes a getter says so, of a class that writes its properties that way."""
        return False

    def member_head(self, member: "Property | Operation", lines: List[str], at: int) -> MemberHead:
        """The declaration of member, one of this class's, in lines, its own lines, where it starts at line at."""
        return self.member_head_type(member, lines, at)

    def span_read(self, lines: List[str], adapter: type) -> Optional["CodeClass"]:
        """The class its declaration, lines, declares, read by a model of adapter, its language's, made for it alone;
        none when the lines declare no class."""
        model = adapter().parse(textwrap.dedent("\n".join(lines)))
        read = next(iter(model.every_class()), None)
        if read is not None:
            read.declared_in = model
        return read

    def span_render(self, read: "CodeClass") -> List[str]:
        """read's declaration as its language's model writes the class (``render_class``), each body as it was read."""
        model = read.declared_in
        return model.render_class(read, [], model)

    def __init__(self, name: str, sequential_order: int, intent: str = "") -> None:
        super().__init__(name, sequential_order, intent)
        # The model its declaration was read into on its own, which renders it again; none for a class not so read.
        self.declared_in: Optional[CodeCleanEngineeringModel] = None
        self.method_count = 0
        self.operation_shapes: List[OperationShape] = []
        self.property_names: List[str] = []
        # The classes its constructor builds that its caller cannot hand it.
        self.constructs: List[str] = []
        # Whether a `#` comment in the lines it spans narrates what the code already says.
        self.prose_comment = False
        # The code that swaps an object's class, and its line; empty when the class swaps none.
        self.prototype_swap: dict[str, str | int] = {}
        # The export a script declares the class under, `export` or `export default`; empty when it declares none.
        self.exported = ""

    def _source_facts(self) -> CodeClassSourceFacts:
        return CodeClassSourceFacts(self)

    @property
    def is_contract(self) -> bool:
        return is_interface_name(self.name)

    def constructor(self) -> Optional[CodeOperation]:
        return next((operation for operation in self.operations if operation.is_constructor_of(self)), None)

    def member_taken_off(self, name: str) -> None:
        """Take the property or operation called name off this class, and a property's parameter and the statement
        assigning it off its constructor, so the code no longer sets a field the class does not declare."""
        if any(each.name == name for each in self.properties):
            self._constructor_field_edited(name, None)
        super().member_taken_off(name)

    def member_renamed(self, name: str, renamed: str) -> None:
        """Call the property or operation called name renamed, and a property's parameter and the field its constructor
        assigns it to by that name too, so the code sets the field the class declares."""
        if any(each.name == name for each in self.properties):
            self._constructor_field_edited(name, renamed)
        super().member_renamed(name, renamed)

    def _constructor_field_edited(self, name: str, renamed: Optional[str]) -> None:
        """Rename the constructor's parameter called name and the statement assigning it to the field of that name, or
        take both off when renamed is none; nothing for a class whose constructor takes no such parameter."""
        constructor = self.constructor()
        if constructor is None or not any(parameter.name == name for parameter in constructor.parameters):
            return
        if renamed is None:
            constructor.parameters = [parameter for parameter in constructor.parameters if parameter.name != name]
        else:
            for parameter in constructor.parameters:
                if parameter.name == name:
                    parameter.name = renamed
        constructor.body = constructor.body.with_field_assigned(name, renamed)

    def stand_in_lines(self) -> Optional[List[str]]:
        """Lines a language writes instead of the class; none when it writes the class itself."""
        return None

    def opening(self, known_names: List[str]) -> List[str]:
        """A blank line, the class's doc comment, its stereotype decorators, then the declaration for its kind: an
        interface, or a class with the bases it declares. An interface takes no decorators, so its stereotypes are
        marked in its doc comment."""
        if self.is_contract:
            return [""] + self._doc(DocComment.from_class(self, marked=True).text()) + self._interface_declaration()
        lines = [""] + self._doc(self._doc_intent()) + self._stereotype_decorators()
        return lines + self._class_declaration(self.declared_bases(known_names))

    def _doc(self, intent: str) -> List[str]:
        """A one-line doc comment for a one-line intent; a block, a line for each line of it, for a longer one."""
        if len(intent.strip().splitlines()) > 1:
            return self._doc_block(intent)
        return [f"/** {intent} */"] if intent else []

    def _doc_block(self, intent: str) -> List[str]:
        """The doc comment as a block: each line of intent after a star, a bare star between its paragraphs."""
        notes = [f" * {note.strip()}" if note.strip() else " *" for note in intent.strip().splitlines()]
        return ["/**", *notes, " */"] if notes else []

    def _doc_intent(self) -> str:
        """What the class's doc comment says. A language with no decorators marks the stereotypes there."""
        return DocComment.from_class(self, marked=True).text()

    def _stereotype_decorators(self) -> List[str]:
        """The decorator lines that carry the class's stereotypes; none for a language that marks them in the doc."""
        return []

    def _interface_declaration(self) -> List[str]:
        raise NotImplementedError(f"{type(self).__name__} must spell interface_declaration")

    def _class_declaration(self, bases: List[str]) -> List[str]:
        """`class Name extends Base implements Contract, Other {`: the first base that is not an I{Class} contract is
        extended, and every other base is implemented."""
        extended, implemented = self._heritage(bases)
        extends = f" extends {self.language.type_name(extended)}" if extended else ""
        implements = f" implements {', '.join(implemented)}" if implemented else ""
        return [f"{self._export()}{self._class_modifiers(implemented)}class {self.name}{extends}{implements} {{"]

    def _export(self) -> str:
        """The export the class's declaration is written under, `export ` or `export default `, as it was read; none
        for a class read from no script."""
        return f"{self.exported} " if self.exported else ""

    def _heritage(self, bases: List[str]) -> tuple:
        """(the one base a class extends, the bases it implements). A brace language extends one class only."""
        extended = next((base for base in bases if not is_interface_name(base)), "")
        return extended, [base for base in bases if base != extended]

    def _class_modifiers(self, implemented: List[str]) -> str:
        """The words before `class`, such as TypeScript's `abstract`."""
        return ""

    def closing(self, has_members: bool) -> List[str]:
        return ["}"]

    def block_close(self) -> List[str]:
        """The line that closes an operation's block."""
        return [f"{self.language.indent}}}"]

    def constructor_lines(self, constructor: Optional[Operation], body: List[str]) -> List[str]:
        raise NotImplementedError(f"{type(self).__name__} must spell constructor_lines")

    def constructor_parameters(self, constructor: Optional[Operation]) -> list[tuple[str, str, str]]:
        """(name, type hint, default) for each constructor parameter: the constructor's own, its default as declared,
        else the class properties, with none. A ``(...)`` constructor names no parameters of its own, so it takes the
        properties too."""
        if constructor is None or self._elides_parameters(constructor):
            return [(prop.name, prop.type_hint, "") for prop in self.properties]
        return [(parameter.name, parameter.type_hint, parameter.default or "") for parameter in constructor.parameters]

    def _elides_parameters(self, constructor: Operation) -> bool:
        """True for a ``(...)`` constructor, which leaves its parameters to the class's properties."""
        return bool(constructor.parameters) and all(parameter.name.strip() == "..." for parameter in constructor.parameters)

    def decorator_names(self, stereotypes: list[str]) -> list[str]:
        """The name each of stereotypes is read by in code that marks a class with it, which the code imports
        (*BaseImports*); none in a language whose code writes no import yet."""
        return []

    def needs_import(self, lines: list[str], name: str, file: str) -> bool:
        """Whether the code of file, of lines, needs an import to read name, such as a base given to the class (*BaseImports*);
        false in a language whose code writes no import yet."""
        return False

    def imports_put_in(self, lines: list[str], modules: dict[str, str], file: str) -> list[str]:
        """lines, the code of file, with an import of each name of modules from its module put in where the language
        writes imports; as they are in a language whose code writes no import yet."""
        return list(lines)

    def types_of(self, before: list[str], after: list[str], held: list[str], file: str) -> PythonTypes | None:
        """The types of the class's members an edit wrote, before and after being the class's lines and held those of
        file, where they are before it (*TypeImports*); none in a language whose code writes no import yet."""
        return None

    def loads(self, root: Path, written: dict[str, list[str]] | None = None) -> PythonLoads | None:
        """The files of the project at root a file of its language loads as it is imported, which an import put in must
        not bring back to the file it is put in, those of written as the lines given say; none in a
        language whose code writes no import yet."""
        return None

    def import_module_of(self, file: str, read_from: str = "") -> str:
        """The module a file of the project, by its path from the project, is imported as in its language, its package
        read from the folder read_from (*ImportRoots*); empty in a language whose code writes no import yet."""
        return ""

    def file_imports(self, lines: list[str], file: str, read_from: str = "") -> PythonImports | None:
        """The imports of file, of its language, by its path from the project, whose lines are lines, which a class moved out
        of it takes with it and moves (*ClassMove*); none in a language whose code writes no import yet, which refuses
        the move."""
        return None

    def field_behind(self, name: str) -> str:
        """The field a constructor sets for its parameter called name, spelled as its code spells it: the field a
        read-only property of that name answers, its own or one a class it extends declares, as `owner` answers
        `_held_by`; name itself for a field, or a property with a setter. A read-only property whose getter answers no
        one field, such as one joining two, is refused (*FieldBehindPropertyUnknown*)."""
        accessors = [*self.accessors(), *self.inherited_accessors]
        getter = next((each for each in accessors if each.name == name and getattr(each, "is_property", False)), None)
        has_setter = any(each.name == name and getattr(each, "is_setter", False) for each in accessors)
        if getter is None or has_setter:
            return self.language.identifier(name)
        answered = self.language.field_answered(getter.body.text)
        if answered is None:
            raise FieldBehindPropertyUnknown(self.name, name)
        return answered

    def accessors(self) -> list[CodeOperation]:
        """Its getters and setters, in the order its code declares them."""
        return [each for each in self.operations if getattr(each, "is_property", False) or getattr(each, "is_setter", False)]


class FieldBehindPropertyUnknown(ValueError):
    """A constructor added for a parameter a read-only property names, whose getter answers no one field of the object,
    such as one joining two fields: nothing is written, since the constructor would set a field nothing reads. It names
    the class and the property, so the constructor's body is written by hand."""

    def __init__(self, oclass: str, name: str) -> None:
        super().__init__(f"{oclass}'s read-only property {name} answers no one field a constructor could set, so nothing was written: write the constructor's body by hand")
        self.oclass = oclass
        self.name = name


class CodeModule(Module):
    """A module as one language reads and writes it: its classes and nested modules are that language's."""

    class_type: type = CodeClass


class CodeCleanEngineeringModel(CleanEngineeringModel):
    """A class model written as code. Python, TypeScript, and JavaScript parts spell their own lines."""

    language: CodeLanguage
    module_type: type = CodeModule
    # The source files this model reads, by extension.
    suffixes: tuple = ()

    @property
    def class_type(self) -> type:
        return self.module_type.class_type

    @property
    def operation_type(self) -> type:
        return self.class_type.operation_type

    @property
    def property_type(self) -> type:
        return self.class_type.property_type

    def file_module(self) -> Module:
        """The module the last text this model parsed forms, with that text kept, whether or not it holds a class."""
        return self._file_module

    def render(self, canonical: CleanEngineeringModel, written: Written = Written()) -> str:
        """Write canonical as code, keeping the bodies the previous file had. A practice keeps one channel per format
        and renders every model through it, so another model is written from a model of its own, never translated into
        this one, whose classes would keep the names of the model rendered before."""
        if canonical is not self:
            own = type(self)(name="", sequential_order=1)
            own.translate_from(canonical)
            own.keep_notes_out_of_code()
            own.declare_assigned_fields()
            return own.render(own, written)
        kept = type(self)(name="", sequential_order=1)
        if written.previous:
            kept.parse(written.previous)
        known_names = [oclass.name for oclass in self.every_class()]
        lines = self.file_header(self._preamble(kept))
        for module in self.modules:
            lines.extend(self._render_module(module, known_names, kept))
        return "\n".join(lines).strip("\n") + "\n"

    def keep_notes_out_of_code(self) -> None:
        """Move what a markdown model writes beside a name or type into comments, so the code parses: the words a class
        heading writes after the class's name go into its description, and a note written after a type with a dash
        (`email: string — identity`) becomes the member's note."""
        for oclass in self.every_class():
            self._keep_class_name_alone(oclass)
            for prop in oclass.properties:
                prop.type_hint = self._type_alone(prop, prop.type_hint)
            for operation in oclass.operations:
                operation.return_type = self._type_alone(operation, operation.return_type)
                for parameter in operation.parameters:
                    parameter.type_hint = self._without_note(parameter.type_hint)[0]

    def declare_assigned_fields(self) -> None:
        """Make each field a class's constructor assigns, and the class does not declare, a property of it, as Python
        holds its fields: a language that declares its fields, such as TypeScript, then declares each one."""
        for oclass in self.every_class():
            fields = oclass.source_facts.assigned_fields()
            oclass.properties.extend(oclass.property_type(field.name, field.sequential_order, field.type_hint) for field in fields)

    def _keep_class_name_alone(self, oclass: OoadClass) -> None:
        """Name oclass by the identifier its heading starts with, keeping the rest in its description, and its
        constructor, named after the class, by that name too."""
        named = re.match(r"\w+", oclass.name or "")
        if named is None or named.group(0) == oclass.name:
            return
        written, oclass.name = oclass.name, named.group(0)
        oclass.intent = " ".join(part for part in (oclass.intent, written[named.end():].strip()) if part)
        for operation in oclass.operations:
            if operation.name == written:
                operation.name = oclass.name

    def _type_alone(self, member: Operation | Property, written: str) -> str:
        """written without the note after its dash, which member keeps as a note."""
        type_hint, note = self._without_note(written)
        if note:
            member.add_invariant(note)
        return type_hint

    def _without_note(self, written: str) -> tuple:
        """(the type written before a note's dash, the note after it); the note is empty when there is none."""
        type_hint, _dash, note = (written or "").partition(_NOTE_DASH)
        return type_hint.strip(), note.strip()

    def operation_body(self, class_name: str, operation_name: str) -> CodeBody:
        """The body this model read for one operation; "constructor" finds the constructor in any language."""
        for oclass in self.every_class():
            if oclass.name != class_name:
                continue
            for operation in oclass.operations:
                if operation.answers_to(oclass, operation_name):
                    return operation.body
        return CodeBody()

    def render_class(self, oclass: CodeClass, known_names: List[str], kept: "CodeCleanEngineeringModel") -> List[str]:
        stand_in = oclass.stand_in_lines()
        if stand_in is not None:
            return stand_in
        groups = self._member_groups(oclass, kept)
        lines = oclass.opening(known_names)
        for index, group in enumerate(groups):
            lines.extend(([""] if index else []) + group)
        return lines + oclass.closing(bool(groups))

    def _member_groups(self, oclass: CodeClass, kept: "CodeCleanEngineeringModel") -> List[List[str]]:
        """The class's members as blocks a blank line separates: its properties, its constructor, then each operation
        with the body kept from the previous file. A contract writes no constructor and no private operation."""
        contract = oclass.is_contract
        groups: List[List[str]] = []
        comments = ConceptComments(lambda text: f"{self.language.indent}{self.language.comment(text)}", [*oclass.properties, *oclass.operations])
        properties = comments.lines(oclass.properties, lambda prop: prop.note_lines() + prop.lines(contract))
        if properties:
            groups.append(properties)
        constructor = oclass.constructor()
        if not contract and (constructor is not None or oclass.properties):
            groups.append(oclass.constructor_lines(constructor, self._constructor_body(oclass, constructor, kept)))
        # The operations name their concepts afresh, as the properties above them do: a reader takes each part apart.
        place = (None, False)
        for operation in oclass.operations:
            if operation is constructor or (contract and operation.name.startswith("_")):
                continue
            previous = kept.operation_body(oclass.name, operation.name)
            above = comments.above(operation.concept) if place_of(operation) != place else []
            place = place_of(operation)
            groups.append(above + self.render_operation(oclass, operation, previous))
        return groups

    def render_operation(self, oclass: CodeClass, operation: CodeOperation, previous: CodeBody) -> List[str]:
        signature = operation.signature(oclass.is_contract)
        if oclass.is_contract:
            return signature
        return signature + self.render_body(operation, previous) + oclass.block_close()

    def render_body(self, operation: Operation, previous: CodeBody) -> List[str]:
        body = operation.body.in_language_of(previous, self.language)
        indent = self.language.indent * 2
        if body.language is self.language:
            return body.lines_in(self.language, indent, self.language.unfinished)
        translated = self._translated(operation, body)
        if translated is not None:
            unfinished = [f"{indent}{self.language.unfinished}"] if translated.untranslated else []
            return [f"{indent}{line}" if line else line for line in translated.lines] + unfinished
        return self._scaffold(operation, body, indent) + body.lines_in(self.language, indent, self.language.unfinished)

    def _translated(self, operation: Optional[Operation], body: CodeBody) -> Optional[TranslatedBody]:
        """body, written in another language, translated statement by statement into this one; none when the two
        languages have no translation between them, or the body holds nothing."""
        if body.language is None or body.is_empty:
            return None
        parameters = [parameter.name for parameter in operation.parameters] if operation is not None else []
        return BodyTranslation(body.language, self.language, self._parameters_by_operation).translate(body.text, parameters)

    @cached_property
    def _parameters_by_operation(self) -> dict:
        """The parameters of each operation the model declares, by its name: what a call with keyword arguments is
        ordered by."""
        return {
            operation.name: [parameter.name for parameter in operation.parameters]
            for oclass in self.every_class()
            for operation in oclass.operations
        }

    def file_header(self, preamble: CodeBody) -> List[str]:
        return preamble.lines_in(self.language, "", "")

    def _render_module(self, module: Module, known_names: List[str], kept: "CodeCleanEngineeringModel") -> List[str]:
        lines = self._module_banner(module)
        for oclass in module.classes:
            lines.extend(self.render_class(oclass, known_names, kept))
        for child in module.modules:
            lines.extend(self._render_module(child, known_names, kept))
        return lines

    def _module_banner(self, module: Module) -> List[str]:
        if not module.name:
            return []
        lines = ["", self.language.comment(f"=== {module.name} ===")]
        lines.extend(self.language.comment(line) for line in module.description.splitlines())
        return lines

    def _preamble(self, kept: "CodeCleanEngineeringModel") -> CodeBody:
        """The lines above the first class as this language wrote them, from this model or the previous file; else the
        imports another language's preamble states, written as this language imports them."""
        preambles = [module.preamble for model in (self, kept) for module in model.modules]
        own = next((preamble for preamble in preambles if preamble.language is self.language), None)
        if own is not None:
            return own
        imports = [
            self.language.import_line(module, names)
            for preamble in preambles
            if preamble.language is not None
            for module, names in preamble.language.imports_in(preamble.text)
        ]
        return CodeBody("\n".join(imports), self.language)

    def _constructor_body(
        self, oclass: CodeClass, constructor: Optional[Operation], kept: "CodeCleanEngineeringModel"
    ) -> List[str]:
        """The constructor as read in this language, else its scaffold, then a field assignment per parameter."""
        own = constructor.body if constructor is not None else CodeBody()
        body = own.in_language_of(kept.operation_body(oclass.name, "constructor"), self.language)
        indent = self.language.indent * 2
        if body.language is self.language:
            return body.lines_in(self.language, indent, "")
        translated = self._translated(constructor, body)
        if translated is not None and not translated.untranslated:
            return [f"{indent}{line}" if line else line for line in translated.lines]
        scaffold = self._scaffold(constructor, body, indent) if constructor is not None else []
        passed = body.language.base_constructor_arguments(body.text) if body.language is not None else None
        base_call = [f"{indent}{self.language.base_constructor_call(passed)}"] if passed is not None else []
        assignments = [
            f"{indent}{self.language.field_assignment(oclass.field_behind(name), name)}"
            for name, _hint, _default in oclass.constructor_parameters(constructor)
            if name not in (passed or [])
        ]
        return scaffold + body.lines_in(self.language, indent, "") + base_call + assignments

    def _scaffold(self, operation: Operation, body: CodeBody, indent: str) -> List[str]:
        """What the model says about a body nobody has written yet: its invariants, then its interactions.
        A body from another language already carries its own comments and calls, so it gets none."""
        if not body.is_empty:
            return []
        notes = [self.language.comment(invariant.text) for invariant in operation.invariants]
        calls = [self.language.interaction(callee) for callee in operation.callees]
        return [f"{indent}{line}" for line in notes + calls if line]


class BraceCleanEngineeringModel(CFamilyParse, CodeCleanEngineeringModel):
    """A class model written in a brace language: TypeScript or JavaScript. Each reads its own text through
    the brace-language reading it shares."""
