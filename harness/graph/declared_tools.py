"""DeclaredTools. The edit tools a kind of persistent node gets by declaring what is edited, made as its class is
declared (``PersistentNode.__init_subclass__``), so no practice writes one by hand and every kind's tool works alike."""

from __future__ import annotations

import inspect
from collections.abc import Callable, Iterator, Mapping
from functools import cached_property
from typing import TYPE_CHECKING, Any, ForwardRef, get_type_hints

from harness.annotations.name import Name
from harness.annotations.placed import Placed
from harness.graph.kind_schema import KindSchema

if TYPE_CHECKING:
    from harness.graph.persistent_node import PersistentNode

# How the text of a field that holds each type is written, for a field that holds no text.
_TEXT_OF = {dict: "a JSON object", list: "a JSON list", int: "a JSON number", bool: "true or false"}
# What a link tool made for a kind holds of the relations it edits, so a class that inherits it with no other relations
# keeps it.
_RELATIONS = "declared_relations"
# How a link tool's caller names a linked node.
_LINK_NAMED = "by its path, or by a markdown link to it, ``[Its name](#its/path)``"
# The argument every ``new_<type>`` tool takes the place of the node it adds by: the path of the sibling it goes just
# before, none for last. The base declares it once here and marks each such tool with it (*Placed*), which the language
# adapter reads to leave it out of a form and to send it from a page's + (``ChildKind.edit``).
PLACING = "before"


class Needed:
    """A field of a child kind its add cannot go without, declared in ``child_kinds`` as ``{"givens": Needed(list)}``,
    such as a background's givens: the child's ``new_<type>`` tool takes it with no default, so a call, the schema an
    agent reads and a page that would add the child by its name alone are each told it is needed before anything is
    written."""

    def __init__(self, held: type) -> None:
        self.held = held


class DeclaredTools:
    """*DeclaredTools* are the tools a kind of node, a class of persistent node, declares: ``edit_field`` for its
    ``editable_fields``, ``link``, ``unlink`` and ``relink`` for the links the ``written:`` blocks of its types in its
    practice's schema name, ``move_under`` for
    ``movable_under``, ``move_before`` and ``remove`` for ``ordered_under``, and ``new_<type>`` for each type of its
    ``child_kinds``. Each declaration makes its tools on the
    class that writes it, which a subclass inherits. A tool is described from what the kind declares, with what the
    kind says of that tool besides (``tool_details``), and answers the node it was called on, as answers, the base
    class, types it."""

    def __init__(self, kind: type[PersistentNode], answers: type) -> None:
        self._kind = kind
        self._answers = answers
        self._called = Name(kind.__name__).kebab.replace("-", " ")

    def made(self) -> Iterator[Callable[..., Any]]:
        """Each tool the kind's own declarations make, named as it is published."""
        declared = vars(self._kind)
        if declared.get("editable_fields"):
            yield self._edit_field()
        if self._links and self._links != self._links_inherited:
            yield from self._link_tools()
        if declared.get("movable_under"):
            yield self._move_under()
        if declared.get("ordered_under"):
            yield from self._order_tools()
        for child, fields in declared.get("child_kinds", {}).items():
            yield self._new_child(child, fields)

    def _edit_field(self) -> Callable[..., Any]:
        fields = self._kind.editable_fields
        kept = "".join(f" {field} is written as {_TEXT_OF[held]}." for field, held in fields.items() if held is not str)

        def edit_field(self: PersistentNode, field: str, text: str) -> PersistentNode:
            return self.field_edited(field, text)

        return self._tool(edit_field, {"field": str, "text": str},
                          f"Write text as field, one of this {self._called}'s {_listed(fields)}, in each format that writes it, and answer "
                          f"the {self._called} (``PersistentNode.field_edited``).{kept} Another field, or text that writes no value of "
                          "the field's type, is refused before any line is written.")

    @cached_property
    def _links(self) -> tuple[str, ...]:
        """The relations the kind's link tools edit: those the ``written:`` blocks of its types in its practice's schema
        name (*KindSchema*)."""
        return tuple(KindSchema(self._kind).written())

    @property
    def _relations_said(self) -> str:
        """The relations its link tools edit, as a sentence lists them: those every type it edits writes, then each that
        only some write, with them, ``and bound_property on a story demo control only``."""
        only_on = KindSchema(self._kind).written_only_on()
        every = [relation for relation in self._links if relation not in only_on]
        some = [f"{relation} on {_with_article(' or '.join(_words(key) for key in keys))} only" for relation, keys in only_on.items()]
        return ", and ".join(part for part in (_listed(dict.fromkeys(every)) if every else "", *some) if part)

    @property
    def _links_inherited(self) -> tuple[str, ...]:
        """The relations of the link tool the kind takes from a base class, made for that class; none when it takes none."""
        return getattr(getattr(self._kind, "link", None), _RELATIONS, ())

    def _link_tools(self) -> Iterator[Callable[..., Any]]:
        relations = self._relations_said
        written = f"written in its own lines and on the knowledge graph; answer the {self._called}"

        def link(self: PersistentNode, relation: str, target: str) -> PersistentNode:
            return self.linked(relation, target)

        def unlink(self: PersistentNode, relation: str, target: str) -> PersistentNode:
            return self.unlinked(relation, target)

        def relink(self: PersistentNode, relation: str, old: str, new: str) -> PersistentNode:
            return self.relinked(relation, old, new)

        for tool in (link, unlink, relink):
            setattr(tool, _RELATIONS, self._links)
        yield self._tool(link, {"relation": str, "target": str},
                         f"Link this {self._called} to the node target names by relation, one of {relations}, after those it links and once "
                         f"for each path: {written} (``PersistentNode.linked``). target names the node {_LINK_NAMED}, which is written as it "
                         "is given. A path the relation cannot lead to is refused before any line is written (*LinkNotWritable*).")
        yield self._tool(unlink, {"relation": str, "target": str},
                         f"Take the link of relation, one of {relations}, to the node target names off this {self._called}: {written} "
                         f"(``PersistentNode.unlinked``). target names the node {_LINK_NAMED}, whether a node is there or not. A link it does "
                         "not hold, and the last one of a relation the schema requires, are refused before any line is written (*LinkNotHeld*, "
                         "*LinkRequired*).")
        yield self._tool(relink, {"relation": str, "old": str, "new": str},
                         f"Put a link to the node new names in the place of this {self._called}'s link to old, by relation, one of "
                         f"{relations}, such as to the path a rename or a move gave a node: {written} (``PersistentNode.relinked``). Each "
                         f"names a node {_LINK_NAMED}. A link it does not hold (*LinkNotHeld*) and a path the relation cannot lead to "
                         "(*LinkNotWritable*) are refused before any line is written.")

    def _move_under(self) -> Callable[..., Any]:
        parents = " or ".join(_words(parent) for parent in self._kind.movable_under)

        def move_under(self: PersistentNode, parent: str, before: str = "") -> PersistentNode:
            return self.moved_under(self.parent_at(parent), before)

        return self._tool(move_under, {"parent": str, "before": str},
                          f"Move this {self._called}, with everything under it and every link to it, under the {parents} at the path parent "
                          "in its file, which may be the one it has and need hold no node yet: just before the node of parent at the path "
                          f"before, or last when before is empty; answer the {self._called} (``PersistentNode.moved_under``). A parent that "
                          "already holds another node of its name, or cannot hold it, is refused before any line is written "
                          "(*NodeNotMovable*).")

    def _order_tools(self) -> Iterator[Callable[..., Any]]:
        holders = " or ".join(_words(holder) for holder in self._kind.ordered_under)

        def move_before(self: PersistentNode, other: PersistentNode) -> PersistentNode:
            return self.moved_before(other)

        def remove(self: PersistentNode) -> PersistentNode:
            return self.removed()

        yield self._tool(move_before, {"other": self._kind},
                         f"Move this {self._called} to just before other, {_with_article(self._called)} of the same {holders}, in each format that "
                         f"writes it and on the knowledge graph; answer the {self._called} (``PersistentNode.moved_before``). other is "
                         f"named by its path. Other under another {holders}, or in another file, is refused before any line is written "
                         "(*OwnLinesNotWritten*).")
        yield self._tool(remove, {},
                         f"Take this {self._called}, with every node under it, out of its {holders} in each format that writes it and "
                         f"off the knowledge graph; answer the {self._called} taken out (``PersistentNode.removed``).")

    def move_after(self) -> Callable[..., Any]:
        """The kind's ``move_after`` tool, made once here for every kind whose own class has a ``move_before``, declared
        from ``ordered_under`` or written by hand as a practice's is (a story's, an aggregate's, a class's): its move
        before other, then other's move before it, each kept in the change log as the move before it is, so the tool
        itself is not kept as an edit of its own. It answers what its kind's ``move_before`` answers and takes other as
        a node of its kind, as that tool does, so the generated ``{Kind}Edits.moveAfter`` names other as
        ``moveBefore`` does."""

        def move_after(self: PersistentNode, other: PersistentNode) -> Any:
            return self.moved_after(other)

        # What its kind's move_before answers, resolved in the kind's module: a name such as "StoryMap", which a module
        # of postponed annotations gives as text, names nothing in this one, so no hint of the tool resolved and the
        # server handed other on as the dict the call named it by (issue 302).
        answers = ForwardRef(self._answers.strip("'\""), module=self._kind.__module__) if isinstance(self._answers, str) else self._answers
        return self._tool(move_after, {"other": self._kind},
                          f"Move this {self._called} to just after other, {_with_article(self._called)} of its own kind, last when other is "
                          f"the last of its siblings, as its move before other then other's move before it, the call naming this "
                          f"{self._called} as the node it edited (``PersistentNode.moved_after``). other is named by its path. Refused "
                          "as move_before refuses, before any line is written.", answers=answers)

    def placed_add(self, child: str, body: Callable[..., Any]) -> Callable[..., Any]:
        """The kind's ``new_<type>`` tool for child, a type of its ``child_kinds`` whose add its class writes by hand as
        body: body's arguments and the place (``PLACING``), last. body makes the child and hands it back with the list
        that holds it (``ModelChildren.made``); the base puts it there just before the sibling at the path the place
        names, or last (``ModelChildren.put``, a sibling the list does not hold refused with *NodeAddRefused*), and the
        node saves it once (``child_saved``), so an add at a place is one edit in the change log and one write, and a
        change logged before the place was taken replays the add last."""
        hints = get_type_hints(body)
        given = list(inspect.signature(body).parameters.values())[1:]
        takes = {parameter.name: hints.get(parameter.name, str) for parameter in given}

        def placed(*arguments: Any, **named: Any) -> Any:
            asked = dict(inspect.signature(placed).bind(*arguments, **named).arguments)
            parent, before = asked.pop("self"), asked.pop(PLACING, "")
            return parent.child_saved(body(parent, **asked).put(before))

        placed.__name__ = body.__name__
        # What it answers, as the kind's child_saved names it, resolved in the kind's module: a name such as "StoryMap"
        # read in this module's would name nothing when a change in the log is made again (``_arguments_of``).
        answers = ForwardRef(self._answers, module=self._kind.__module__) if isinstance(self._answers, str) else self._answers
        said = " ".join((body.__doc__ or "").split())
        tool = self._tool(placed, {**takes, PLACING: str},
                          f"{said} It goes just before the {_words(child)} this {self._called} holds at the path {PLACING}, or last when "
                          f"{PLACING} is empty, in one edit; a {PLACING} it does not hold is refused (*NodeAddRefused*).",
                          defaults={**{parameter.name: parameter.default for parameter in given}, PLACING: ""}, answers=answers)
        return tool

    def _new_child(self, child: str, fields: Mapping[str, type]) -> Callable[..., Any]:
        called = _words(child)

        def new_child(*given: Any, **named: Any) -> PersistentNode:
            asked = dict(inspect.signature(new_child).bind(*given, **named).arguments)
            parent, name, before = asked.pop("self"), asked.pop("name"), asked.pop("before", "")
            return parent.added(child, name, before, {field: value for field, value in asked.items() if value not in ("", None)})

        new_child.__name__ = f"new_{Name(child).snake}"
        needed = {field: held.held for field, held in fields.items() if isinstance(held, Needed)}
        optional = {field: held for field, held in fields.items() if not isinstance(held, Needed)}
        # A field that holds no text is left out by naming none, since an empty list or number may be a value given.
        taken = {**needed, **{field: held if held is str else held | None for field, held in optional.items()}}
        with_fields = "".join((f", with its {_listed(needed, 'and')}" if needed else "", f", with its {_listed(optional, 'and')} when given" if optional else ""))
        return self._tool(new_child, {"name": str, **taken, "before": str},
                          f"Add {_with_article(called)} called name to this {self._called}{with_fields}: just before the node this {self._called} holds at "
                          "the path before, or last when before is empty, in each format that writes it and on the knowledge graph; answer "
                          f"the {self._called} (``PersistentNode.added``). A name it already holds, or a before it does not hold, is refused "
                          "before any line is written (*NodeAddRefused*).",
                          defaults={"before": "", **{field: "" if held is str else None for field, held in optional.items()}})

    def _tool(self, tool: Callable[..., Any], takes: dict[str, Any], described: str, defaults: Mapping[str, Any] | None = None, answers: Any = None) -> Callable[..., Any]:
        """tool as the kind's own operation: described, with what the kind says of it besides, and taking takes, each
        parameter by its type, which the change log and the server read off it."""
        details = self._kind.tool_details.get(tool.__name__, "")
        tool.__doc__ = f"{described} {details}".strip()
        tool.__module__ = self._kind.__module__
        tool.__qualname__ = f"{self._kind.__qualname__}.{tool.__name__}"
        annotations = {**takes, "return": answers if answers is not None else self._answers}
        tool.__annotations__ = annotations
        # A wrapper functools.wraps makes, as an edit's logging is (``persisted``), takes __annotate__ and not
        # __annotations__ since Python 3.14; without it the wrapper's hints are empty, so an object argument such as
        # move_before's other is never loaded and reaches the edit as the dict the call named it by.
        tool.__annotate__ = lambda format: dict(annotations)
        given = defaults if defaults is not None else {name: each.default for name, each in inspect.signature(tool).parameters.items()}
        passed = inspect.Parameter.POSITIONAL_OR_KEYWORD
        if PLACING in takes and tool.__name__.startswith("new_"):
            Placed.mark(tool, PLACING)
        tool.__signature__ = inspect.Signature(
            [inspect.Parameter("self", passed), *(inspect.Parameter(name, passed, default=given.get(name, inspect.Parameter.empty), annotation=held) for name, held in takes.items())],
            return_annotation=annotations["return"])
        return tool


class AddedBy:
    """A child type its kind adds through a tool written by hand, declared in ``child_added_by`` as ``{"Then": AddedBy("new_step", "text", step_type="then")}``: the tool, the argument the name a person types is given as, and the arguments the tool is given besides, so the Knowledge Graph's + offers the child by its type and adds it through that tool, with no second tool for it (*NodeKind*)."""

    def __init__(self, tool: str, typed: str, **given: str) -> None:
        self.tool = tool
        self.typed = typed
        self.given = given


def _words(kind: str) -> str:
    """The type kind as a sentence says it, such as ``bounded context``."""
    return Name(kind).kebab.replace("-", " ")


def _with_article(words: str) -> str:
    """words after the article a sentence gives them, such as ``an interaction``."""
    return f"{'an' if words[0] in 'aeiou' else 'a'} {words}"


def _listed(names: Mapping[str, Any], joined: str = "or") -> str:
    """names as a sentence lists them, such as ``area or view``."""
    *first, last = names
    return f"{', '.join(first)} {joined} {last}" if first else last
