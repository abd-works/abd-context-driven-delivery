"""DeclaredTools. The edit tools a kind of persistent node gets by declaring what is edited, made as its class is
declared (``PersistentNode.__init_subclass__``), so no practice writes one by hand and every kind's tool works alike."""

from __future__ import annotations

import inspect
from collections.abc import Callable, Iterator, Mapping
from functools import cached_property
from typing import TYPE_CHECKING, Any

from harness.annotations.name import Name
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


class LinkDeclaredTwice(TypeError):
    """A kind of node declares in its own table (``editable_links``, ``links_written_elsewhere``) a relationship whose
    links the ``written:`` block of its type in its practice's schema, or a pattern's, already declares: one of the two
    would be read and the other forgotten, so the class is refused as it is declared."""


class DeclaredTools:
    """*DeclaredTools* are the tools a kind of node, a class of persistent node, declares: ``edit_field`` for its
    ``editable_fields``, ``link``, ``unlink`` and ``relink`` for the links the ``written:`` blocks of its types in its
    practice's schema name, and its ``editable_links``, ``move_under`` for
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
        name (*KindSchema*), and those it declares itself (``editable_links``). A relation declared in both is refused
        (*LinkDeclaredTwice*)."""
        schema = KindSchema(self._kind).written()
        twice = [relation for relation in (*self._kind.editable_links, *self._kind.links_written_elsewhere) if relation in schema]
        if twice:
            raise LinkDeclaredTwice(f"{self._kind.__name__} declares {', '.join(twice)} in its own table, which its practice's schema "
                                    "declares in a written: block already: take it out of the table")
        return tuple(dict.fromkeys((*schema, *self._kind.editable_links)))

    @property
    def _relations_said(self) -> str:
        """The relations its link tools edit, as a sentence lists them: those every type it edits writes, then each that
        only some write, with them, ``and boundField on a story demo control only``."""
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

    def _new_child(self, child: str, fields: Mapping[str, type]) -> Callable[..., Any]:
        called = _words(child)

        def new_child(*given: Any, **named: Any) -> PersistentNode:
            asked = dict(inspect.signature(new_child).bind(*given, **named).arguments)
            parent, name, before = asked.pop("self"), asked.pop("name"), asked.pop("before", "")
            return parent.added(child, name, before, {field: value for field, value in asked.items() if value not in ("", None)})

        new_child.__name__ = f"new_{Name(child).snake}"
        # A field that holds no text is left out by naming none, since an empty list or number may be a value given.
        taken = {field: held if held is str else held | None for field, held in fields.items()}
        with_fields = f", with its {_listed(fields, 'and')} when given" if fields else ""
        return self._tool(new_child, {"name": str, **taken, "before": str},
                          f"Add {_with_article(called)} called name to this {self._called}{with_fields}: just before the node this {self._called} holds at "
                          "the path before, or last when before is empty, in each format that writes it and on the knowledge graph; answer "
                          f"the {self._called} (``PersistentNode.added``). A name it already holds, or a before it does not hold, is refused "
                          "before any line is written (*NodeNotAddable*).",
                          defaults={"before": "", **{field: "" if held is str else None for field, held in fields.items()}})

    def _tool(self, tool: Callable[..., Any], takes: dict[str, Any], described: str, defaults: Mapping[str, Any] | None = None) -> Callable[..., Any]:
        """tool as the kind's own operation: described, with what the kind says of it besides, and taking takes, each
        parameter by its type, which the change log and the server read off it."""
        details = self._kind.tool_details.get(tool.__name__, "")
        tool.__doc__ = f"{described} {details}".strip()
        tool.__module__ = self._kind.__module__
        tool.__qualname__ = f"{self._kind.__qualname__}.{tool.__name__}"
        tool.__annotations__ = {**takes, "return": self._answers}
        given = defaults if defaults is not None else {name: each.default for name, each in inspect.signature(tool).parameters.items()}
        passed = inspect.Parameter.POSITIONAL_OR_KEYWORD
        tool.__signature__ = inspect.Signature(
            [inspect.Parameter("self", passed), *(inspect.Parameter(name, passed, default=given.get(name, inspect.Parameter.empty), annotation=held) for name, held in takes.items())],
            return_annotation=self._answers)
        return tool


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
