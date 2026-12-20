"""Operation and Parameter — behaviour on a class."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Dict, List, Optional

from cdd_guidance.practices.source_code import CodeBody
from harness.graph.model_node import ModelChildren

from cdd_guidance.practices.clean_engineering.model.ooad_node import OoadNode
from cdd_guidance.practices.clean_engineering.model.property import InvariantHolder
from cdd_guidance.practices.clean_engineering.model.source_facts import CONSTRUCTOR_NAMES, OperationSourceFacts
from cdd_guidance.practices.source_code import split_top_level
from cdd_guidance.practices.clean_engineering.model.type_refs import default_apart, name_with_type, parse_parameter

if TYPE_CHECKING:
    from cdd_guidance.practices.clean_engineering.model.concept import Concept
    from harness.guidance.link_target import LinkTarget

# `save(cart: Cart, note: str = ""): Receipt` as a model line writes an operation.
_SIGNATURE = re.compile(r"^(_?\w+)\s*\((.*)\)\s*(?::\s*(.+))?$")


# A doc comment that opens a body, and a line that stands for a body nobody has written yet.
_DOC_COMMENT = re.compile(r"""^\s*(?:\"{3}[\s\S]*?\"{3}|'{3}[\s\S]*?'{3}|/\*[\s\S]*?\*/)""")
_NOT_WRITTEN_YET = re.compile(r"""^(?:pass|\.\.\.|raise NotImplementedError(?:\(.*\))?|throw new Error\(['"]not implemented['"]\);?)$""")
# A constructor's statement that stores a value on the property it names, and one that calls the base class's constructor.
_STORES_A_PARAMETER = re.compile(r"^(?:self|this)\.(\w+)(?:\s*:\s*[^=]+)?\s*=\s*(\w+);?$")
_BASE_CONSTRUCTED = re.compile(r"^(?:super\(\)\.__init__|super)\((.*)\);?$")


class Parameter(OoadNode):
    _semantic_type_name = "Parameter"
    graph_facts = ("type_hint", "default", "operation_name", "property_setter", "in_typed_language")

    def __init__(self, name: str, sequential_order: int = 0, type_hint: str = "", default: str = "") -> None:
        super().__init__(name, sequential_order)
        self.type_hint = type_hint
        # The value a caller who leaves it out gets, as its code writes it (`None`, `""`, `false`); empty when it has none.
        self.default = default
        # The operation that declares it, which it keeps after the graph places it in its explorer tree.
        self.operation: Operation | None = None
        # The line of its file its parser read it on, where its type is written; none when it read none, as a model
        # document's parameter has, which sits on its operation's line.
        self.line: int | None = None

    @property
    def operation_name(self) -> str:
        """The name of the operation that declares this parameter; empty before one holds it."""
        return self.operation.name if self.operation is not None else ""

    @property
    def in_typed_language(self) -> bool:
        """True when the operation that declares it is written in a language with a syntax for a parameter's type;
        plain JavaScript has none. A parameter no code operation holds, such as one read from a model document, is
        judged as typed."""
        return self.operation is None or self.operation.declares_types

    @property
    def property_setter(self) -> bool:
        """True for the one parameter of a property's setter."""
        operation = self.operation
        if operation is None or len(operation.parameters) != 1:
            return False
        return operation.is_setter or operation.is_property

    def clone(self) -> "Parameter":
        cloned = type(self)(self.name, self.sequential_order, self.type_hint, self.default)
        cloned.line = self.line
        return cloned

    def save(self) -> str:
        """The parameter as a model line writes it: `note: str = ""`, its default after its type when it has one."""
        written = name_with_type(self.name, self.type_hint)
        return f"{written} = {self.default}" if self.default else written

    def __str__(self) -> str:
        return self.save()

    def as_record(self) -> dict:
        return {"name": self.name, "sequential_order": self.sequential_order, "type_hint": self.type_hint, "default": self.default}

    def update_self(self, source: OoadNode) -> None:
        assert isinstance(source, Parameter)
        self.name = source.name
        self.sequential_order = source.sequential_order
        self.type_hint = source.type_hint
        self.default = source.default


class Operation(InvariantHolder, OoadNode):
    _semantic_type_name = "Operation"
    # Whether the language the operation is written in has a syntax for a parameter's type. Plain JavaScript's
    # operation says it has none; every other language, and a model document, has one.
    declares_types = True

    @property
    def is_constructor(self) -> bool:
        """True for the operation that builds its class: `__init__` or `constructor`."""
        return self.name in CONSTRUCTOR_NAMES

    @property
    def has_body(self) -> bool:
        """Whether its body holds a statement that does something. A body that is empty, only ``pass`` or an
        ellipsis, only a doc comment, or only the line that fails until it is written (``raise NotImplementedError``,
        ``throw new Error('not implemented')``) is no body: an operation declared so far and not yet written. Nor is a
        constructor's that only stores each of its parameters on the property of its name and hands its parameters to
        the base class's constructor (``_declared_by_signature``), which a render of the model writes from the signature
        alone: a domain model rendered to Python was read at the tactics fidelity for its constructors, so the model
        fidelity found none of the files it had just written (card 4c5738cf56a8)."""
        written = _DOC_COMMENT.sub("", self.body.text)
        statements = [line.strip() for line in written.splitlines() if line.strip() and not line.strip().startswith(("#", "//"))]
        return any(not _NOT_WRITTEN_YET.match(statement) and not self._declared_by_signature(statement) for statement in statements)

    def _declared_by_signature(self, statement: str) -> bool:
        """Whether statement, one of a constructor's, says only what its signature says: ``self.total = total`` for one of
        its parameters, or the base class's constructor called with its parameters alone."""
        if not self.is_constructor:
            return False
        given = {parameter.name for parameter in self.parameters}
        stored = _STORES_A_PARAMETER.match(statement)
        if stored:
            return stored.group(1) == stored.group(2) and stored.group(2) in given
        handed = _BASE_CONSTRUCTED.match(statement)
        arguments = [argument.strip() for argument in handed.group(1).split(",") if argument.strip()] if handed else None
        return arguments is not None and all(argument in given for argument in arguments)

    @property
    def body_text(self) -> str:
        """The statements of its body. They save with the graph, so a rule that compares bodies reads the same text from
        an operation read now and from one read back from a saved graph."""
        return self.body.text
    graph_facts = (
        "card_line",
        "card_notes",
        "description",
        "outside_groups",
        "line_count",
        "is_static",
        "is_private",
        "is_classmethod",
        "is_property",
        "is_setter",
        "published_as_tool",
        "annotations",
        "body_fingerprint",
        "callees",
        "peer_private_access",
        "io_and_domain",
        "io_and_domain_callees",
        "raises_on_empty",
        "exception_without_message",
        "generic_exception_message",
        "mutates_without_record",
        "prose_comment",
        "bold_interaction_lines",
        "bold_invariant_lines",
        "owner",
        "packed_parameters",
        "return_type",
        "return_line",
        "value_type",
        "body_text",
    )

    def __init__(self, name: str, sequential_order: int = 0, return_type: str = "") -> None:
        super().__init__(name, sequential_order)
        self.return_type = return_type
        # The line of its file its return type is written on, which a rename of a class the type names writes the new
        # name on; none when it writes none, or its parser read no line, as a model document's operation has.
        self.return_line: int | None = None
        # What it says about itself: its doc comment, or its invariant lines joined.
        self.description = ""
        # The operations its body calls, as written.
        self.callees: List[str] = []
        # For each call on a class the knowledge graph joined it to, as written, the heading of that class's card in
        # the model document that describes it, found by the class's identity; none when no model document does.
        # Only a model drawn from the graph knows them, so a model document written from it links each such call.
        self.callee_cards: Dict[str, Optional[LinkTarget]] = {}
        self._parameters = ModelChildren(self, "parameters")
        self.invariants: List = []
        # The concept of its class it serves, the section of the class card it sits in (`// Lines`); none when its
        # class gathers its members under no concept. The concept sets it as it groups the operation.
        self.concept: Concept | None = None
        # Whether a person wrote it after a concept's members while it serves none, below a `----` or an empty `//`
        # between groups or after the last: it keeps that place in every format, and gather-members-by-concept reports it.
        self.outside_groups = False
        # The class that declares it, once kept (keep_owner).
        self._declared_by = ""
        self._start_modifiers()
        self._start_source()
        self._start_measures()

    def _start_modifiers(self) -> None:
        """The kind of operation it is, a plain instance operation until its parser reads otherwise."""
        self._is_property = False
        # A property's setter, such as Python's `@total.setter`; a getter is `is_property`.
        self.is_setter = False
        # A class card may mark it private by its `-` alone: `- words(): int` for the code's `_words`.
        self.is_private_by_mark = False
        # The mark of each invariant and call its card writes under it, in order, which an edit of the card keeps.
        self.marks_under: List[str] = []
        self.is_static = False
        # Declared private with the language's own keyword, such as TypeScript's `private`; a name starting with `_`
        # says the same in every language.
        self.is_private = False
        self.is_classmethod = False
        # Published as an MCP tool, such as Python's `@mcp` or `@agent_tool`: its parameters are the tool's published
        # argument schema, which the tool's callers fill by name.
        self.published_as_tool = False
        # Each annotation it is written with, with its arguments, in the order written, as code that is annotated writes
        # them (Python's decorators): `{"name": "command", "arguments": [], "keywords": {"name": "close-session"}}`.
        self.annotations: List[dict] = []
        # A JavaScript constructor function: a capitalised `function` that assigns `this.` fields and its file calls
        # with `new`. Like a constructor, it builds its object and has no record to return.
        self.is_constructor_function = False

    def _start_source(self) -> None:
        """Where it sits in its file and what its body says, empty until its parser reads the file."""
        self.line: int | None = None
        self.end_line: int | None = None
        self.line_count: int | None = None
        self.body_fingerprint: str = ""
        self.body = CodeBody()
        # What its source says, as its parser reads it: its body, its fingerprint, and the lines it spans.
        self.source_facts = OperationSourceFacts(self)
        self.constructed_types: list[tuple[str, int]] = []

    def _start_measures(self) -> None:
        """The measures the rules read from what it says about its body, each at its clean value until it is read. The
        measures taken of a written body belong to an operation read from code (CodeOperation)."""
        self.peer_private_access: bool = False
        # Each parameter that packs several values, with how many; only Python's parse measures it.
        self.packed_parameters: dict[str, int] = {}
        self.io_and_domain = False
        self.io_and_domain_callees = False
        self.raises_on_empty = False
        self.exception_without_message = ""
        self.generic_exception_message = False
        self.mutates_without_record = False
        self.prose_comment = False
        self.bold_interaction_lines: list[int] = []
        self.bold_invariant_lines: list[int] = []

    @classmethod
    def from_signature(cls, text: str) -> "Operation | None":
        """The operation a model line such as `save(cart: Cart, note: str = ""): Receipt` writes, each parameter with
        its type and its default; none for a line that is no operation. Every format that writes members as such lines
        reads them here."""
        match = _SIGNATURE.match(text.strip())
        if match is None:
            return None
        operation = cls(match.group(1), return_type=(match.group(3) or "").strip())
        operation.take_parameters(split_top_level(match.group(2) or ""))
        return operation

    @property
    def is_property(self) -> bool:
        """True for a getter, such as Python's `@property` or TypeScript's `get total()`: the operation its class's
        instances show as a property. A getter's graph node is that property, so its kind reads `Property`."""
        return self._is_property

    @is_property.setter
    def is_property(self, value: bool) -> None:
        self._is_property = bool(value)
        self.type = "Property" if self._is_property else self._semantic_type_name

    @property
    def value_type(self) -> str:
        """The type a reader of this operation gets back: its return type, which is a getter's property type."""
        return self.return_type

    def attach(self, child: OoadNode, kind: str) -> None:
        """A parameter it takes keeps it as the operation that declares it."""
        super().attach(child, kind)
        if isinstance(child, Parameter):
            child.operation = self

    @property
    def owner(self) -> str:
        """The name of the class that declares this operation; ``_module`` for a module function; empty before a class holds it."""
        declaring = self._declaring_class()
        return declaring.name if declaring is not None else self._declared_by

    def owner_renamed(self, old: str, new: str) -> None:
        """Keep new as the name of the class that declares this operation, kept as old, once that class is called new."""
        if self._declared_by == old:
            self._declared_by = new

    def keep_owner(self) -> None:
        """Keep the class that declares this operation as its owner from now on: a graph's tree may hang it under a group
        of its class's members, and its owner, which saves with the graph, stays the class."""
        self._declared_by = self.owner

    @property
    def parameters(self) -> List[Parameter]:
        return self._parameters

    @parameters.setter
    def parameters(self, parameters: List[Parameter]) -> None:
        self._parameters.refill(parameters)

    def take_parameters(self, parameters: list) -> None:
        """Take its parameters as written, each a `name: Type = default` line or a parameter to copy."""
        taken: List[Parameter] = []
        for index, item in enumerate(parameters, start=1):
            if isinstance(item, Parameter):
                taken.append(item.clone())
                continue
            signature, default = default_apart(str(item))
            name, type_hint = parse_parameter(signature)
            taken.append(Parameter(name or f"arg{index}", index, type_hint=type_hint, default=default or ""))
        self.parameters = taken

    def place_parameters(self, lines: list[int]) -> None:
        """Give each of its parameters, in order, the line of its file its parser read it on, from lines."""
        for parameter, line in zip(self.parameters, lines):
            parameter.line = line

    def clone(self) -> "Operation":
        cloned = type(self)(self.name, self.sequential_order)
        cloned._copy_from(self)
        return cloned

    def _copy_from(self, source: "Operation") -> None:
        """Become a copy of source that shares none of its lists or members."""
        self.name = source.name
        self.sequential_order = source.sequential_order
        self.return_type = source.return_type
        self.return_line = source.return_line
        self.description = source.description
        self.callees = list(source.callees)
        self.callee_cards = dict(source.callee_cards)
        self.parameters = [parameter.clone() for parameter in source.parameters]
        self.invariants = [item.clone() for item in source.invariants]
        self._copy_source_from(source)
        self._copy_measures_from(source)

    def _copy_source_from(self, source: "Operation") -> None:
        """Copy where source sits in its file, its body, and its kind."""
        self.line = source.line
        self.end_line = source.end_line
        self.line_count = source.line_count
        self.body_fingerprint = source.body_fingerprint
        self.body = source.body
        self.constructed_types = list(source.constructed_types)
        self.is_property = source.is_property
        self.is_setter = source.is_setter
        self.is_static = source.is_static
        self.is_private = source.is_private
        self.is_classmethod = source.is_classmethod
        self.published_as_tool = source.published_as_tool
        self.annotations = list(source.annotations)
        self.is_constructor_function = source.is_constructor_function

    def _copy_measures_from(self, source: "Operation") -> None:
        """Copy the measures the parser took of source."""
        self.peer_private_access = source.peer_private_access

    @property
    def source_lines(self) -> tuple[int, int]:
        """The first and last line of its file this operation spans: its line through its end line, or as many lines
        as its body counts; its line alone when its parser recorded no end."""
        start = self.line or 1
        if self.end_line is not None and self.end_line >= start:
            return start, self.end_line
        if self.line_count and self.line_count > 0:
            return start, start + self.line_count - 1
        return start, start

    @property
    def card_line(self) -> str:
        """Its line as its class card writes it, the line a class box shows for it."""
        from cdd_guidance.practices.clean_engineering.model.markdown.class_card import operation_line

        return operation_line(self)

    @property
    def card_notes(self) -> List[str]:
        """The calls and invariants its class card writes set in under its line."""
        from cdd_guidance.practices.clean_engineering.model.markdown.class_card import lines_under

        return lines_under(self.callees, self.invariant_lines())

    def save(self) -> str:
        params = ", ".join(parameter.save() for parameter in self.parameters)
        suffix = f": {self.return_type}" if self.return_type else ""
        prefix = "- " if self.name.startswith("_") else ""
        return f"{prefix}{self.name}({params}){suffix}"

    @property
    def added_with(self) -> Dict[str, str]:
        """Its declaration as its class's ``new_member`` takes it, `{static}` or `{classmethod}` before it when it is one,
        so a hand edit adding it to a card adds it as written there (*HandEdits*)."""
        kind = "{static} " if self.is_static else "{classmethod} " if self.is_classmethod else ""
        return {"declaration": f"{kind}{self.save()}"}

    def as_record(self) -> dict:
        return {
            "name": self.name,
            "sequential_order": self.sequential_order,
            "parameters": [parameter.as_record() for parameter in self.parameters],
            "return_type": self.return_type,
            "description": self.description,
            "is_static": self.is_static,
            "invariants": [item.text for item in self.invariants],
            "callees": list(self.callees),
            "concept": self.concept.name if self.concept is not None else "",
            "outside_groups": self.outside_groups,
        }

    def update_self(self, source: OoadNode) -> None:
        assert isinstance(source, Operation)
        self._copy_from(source)

    def _load_parameter(self, source: Parameter) -> Parameter:
        kind = type(self.parameters[0]) if self.parameters else Parameter
        return kind(source.name, source.sequential_order, source.type_hint, source.default)

    def reconcile_children(self, source: OoadNode) -> None:
        assert isinstance(source, Operation)
        if source.parameters:
            self._parameters.reconcile(source.parameters, self._load_parameter)

