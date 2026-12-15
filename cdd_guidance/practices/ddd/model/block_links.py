"""What a building block is linked to by its members: the entities an entity associates with, the root a repository
keeps, the root a factory creates, the domain object a specification judges, and the aggregates a domain service works
on. Each is written on the block's card, and in the code that declares it, as a member's type, so each kind here says
which types write its links, and how an edit of a link changes them (*BlockLinks*)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any, NamedTuple

from harness.annotations.name import Name
from harness.graph.node_links import JoinedLinks

from cdd_guidance.practices.clean_engineering.model import Property
from cdd_guidance.practices.ddd.model.aggregate_parts import AggregateRuleBroken
from cdd_guidance.practices.ddd.model.one_name import is_one_name

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.persistent_node import PersistentNode

_ASSOCIATION = "association"
# What an operation that answers nothing is declared to answer, on a card, in TypeScript and in Python.
_NOTHING = ("void", "None")


def variable_of(name: str) -> str:
    """What a member that holds the class called name is called: ``orderLine`` for OrderLine."""
    return name[:1].lower() + name[1:]


def retyped(written: str, old: str, new: str) -> str:
    """written, a member's type, naming new where it named the class old."""
    return re.sub(rf"\b{re.escape(old)}\b", new, written or "")


def _names(written: str, name: str) -> bool:
    """Whether written, a member's type, names the class called name."""
    return re.search(rf"\b{re.escape(name)}\b", written or "") is not None


class LinkChange(NamedTuple):
    """One edit of a block's links, by the names its members' types write: the class no longer named, and the one
    named in its place; either is empty when the edit only adds or only takes out. taken_by is the operation of the card
    that takes the one named, so the code adds it to the same; empty for the one the block has of its own."""

    out: str = ""
    into: str = ""
    taken_by: str = ""


class BlockLinks(JoinedLinks):
    """*BlockLinks* are a building block's links of relation to other nodes of its domain, each written as the type of
    one of the block's members. A relation to one node holds at most one link."""

    def __init__(self, relation: str) -> None:
        super().__init__(relation, relation)

    def named_on(self, card: Any) -> str:
        """The types on card, a block as a format reads it, that write the relation's links, as one text."""
        raise NotImplementedError

    def changed_on(self, read: Any, change: LinkChange) -> None:
        """Make change on read, the block as a format's adapter read it."""
        raise NotImplementedError

    def made_on(self, read: Any, change: LinkChange) -> None:
        """Make change on read unless read is already as the change leaves it, as a file that took it before is."""
        if not self.is_made_on(read, change):
            self.changed_on(read, change)

    def is_made_on(self, read: Any, change: LinkChange) -> bool:
        """Whether read is already as change leaves it: no type that writes the relation's links names the class taken
        out, and one names the class put in."""
        named = self.named_on(read)
        out, into = (bool(name) and _names(named, name) for name in (change.out, change.into))
        return not out and (into or not change.into)

    def handed(self, operation: Any, name: str) -> list[str]:
        """What operation calls each parameter that is handed the class called name to write a link; none for a relation
        its answers write."""
        return []

    def taken_by(self, card: Any, name: str) -> str:
        """The operation of card that takes the class called name to write a link; empty for none."""
        return next((each.name for each in card.operations if self.handed(each, name)), "")

    def name_of(self, target: Node) -> str:
        """The class a member's type names to link the block to target."""
        return target.name

    def refused(self, node: PersistentNode, path: str) -> str:
        target = self.target_of(node, path)
        return super().refused(node, path) if target is None else self.refused_for(node._graph_node, target)

    def refused_for(self, block: Node, target: Node) -> str:
        """Why block cannot be linked to target, a node of a type the schema allows; empty when it can."""
        return self.refused_in(block.practice.reading.in_graph.edge_index.direct_parent(block), target)

    def refused_in(self, aggregate: Node, target: Node) -> str:
        """Why a block of aggregate, one it holds or one being added to it, cannot be linked to target, a node of a type
        the schema allows; empty when it can."""
        return ""


def _called(parameter: Any) -> str:
    """The name of parameter, without the mark TypeScript puts after one a caller may leave out."""
    return parameter.name.rstrip("?")


def entered_only_by_root(aggregate: Node, target: Node) -> str:
    """Why a block of aggregate cannot reach target: an entity inside another aggregate, which is entered only by its
    root, named; empty for a root, a value object, which is copied, not reached, and anything of aggregate itself
    (``members-composed-by-root``)."""
    index = target.practice.reading.in_graph.edge_index
    other = index.direct_parent(target)
    if other is aggregate or target.type != "Entity":
        return ""
    root = next((each for each in index.direct_children(other) if each.type == "EntityRoot"), None)
    return f"{target.name} is inside {other.path}, which is entered only by its root" + (f", {root.path}" if root is not None else "")


class AssociatedEntities(BlockLinks):
    """The entities an entity refers to without owning them, each a property of its own, ``<< association >>
    payment: Payment``. An aggregate is entered by its root alone, so an entity of another aggregate is refused."""

    def __init__(self) -> None:
        super().__init__("associates")

    def named_on(self, card: Any) -> str:
        return " ".join(each.type_hint or "" for each in card.properties if isinstance(each, Property) and getattr(each, "stereotype", "") == _ASSOCIATION)

    def refused_for(self, block: Node, target: Node) -> str:
        if target is block:
            return "an entity associates with another, never with itself"
        return super().refused_for(block, target)

    def refused_in(self, aggregate: Node, target: Node) -> str:
        return entered_only_by_root(aggregate, target)

    def changed_on(self, read: Any, change: LinkChange) -> None:
        named = [each for each in read.properties if change.out and _names(each.type_hint, change.out)]
        if not change.into:
            read.properties = [each for each in read.properties if not any(each is held for held in named)]
        elif named:
            for each in named:
                each.type_hint = retyped(each.type_hint, change.out, change.into)
                each.name = change.into if each.name == change.out else variable_of(change.into) if Name(each.name).kebab == Name(change.out).kebab else each.name
        else:
            read.member_put_on(read.member_of(f"+ << {_ASSOCIATION} >> {variable_of(change.into)}: {change.into}"))


class OperationLinks(BlockLinks):
    """The links an operation of the block writes, by what it answers or takes; operation is how the block declares one
    when it has none to write a link in."""

    def __init__(self, relation: str, operation: str) -> None:
        super().__init__(relation)
        self._operation = operation


class AnsweredRoot(OperationLinks):
    """The one root a repository keeps or a factory creates, which an operation of it answers. The operation that answers
    it is added with the link, named for what the block does with the root, such as ``load(orderId: OrderId): Order``,
    unless the block has one of that name that answers nothing yet. With its link taken out, the operation stays and
    answers nothing, ``void`` on a card and in TypeScript, ``None`` in Python."""

    def named_on(self, card: Any) -> str:
        return " ".join(each.return_type or "" for each in card.operations)

    def declared(self, root: str) -> str:
        """The operation that answers the root called root, as a card writes it."""
        return self._operation.format(root=root, variable=variable_of(root))

    def changed_on(self, read: Any, change: LinkChange) -> None:
        if not change.out:
            self._answered(read, read.member_of(self.declared(change.into)), change)
            return
        for operation in read.operations:
            if _names(operation.return_type, change.out):
                answers = retyped(operation.return_type, change.out, change.into) if change.into else read.member_of(f"+ {operation.name}(): void").return_type
                operation.return_type = answers
        if not change.into:
            return
        for each in [*read.properties, *(parameter for operation in read.operations for parameter in operation.parameters)]:
            for out, into in ((change.out, change.into), (f"{change.out}Id", f"{change.into}Id")):
                each.type_hint = retyped(getattr(each, "type_hint", ""), out, into)
                each.name = {variable_of(out): variable_of(into), f"{variable_of(out)}s": f"{variable_of(into)}s"}.get(each.name, each.name)


    def taken_by(self, card: Any, name: str) -> str:
        """The operation of card that answers the class called name."""
        return next((each.name for each in card.operations if name and _names(each.return_type, name)), "")

    def _answered(self, read: Any, added: Any, change: LinkChange) -> None:
        """Have read answer the root put in: the operation its card answers it by, the one called as added is, or the one
        operation the block has (``_only_operation``), when it answers nothing yet; added itself when read has none."""
        named = [each for name in (change.taken_by, added.name) for each in read.operations if name and is_one_name(each.name, name)]
        called = [*named, *self._only_operation(read)]
        silent = next((each for each in called if not each.return_type or each.return_type in _NOTHING), None)
        if silent is not None:
            silent.return_type = added.return_type
        else:
            read.member_put_on(added)


    def _only_operation(self, read: Any) -> list[Any]:
        """The one operation read offers, which creates what a factory creates whatever it is called; none when it offers
        another number of them."""
        public = [each for each in read.operations if not read.is_constructor(each) and not each.is_private and not each.name.startswith(("_", "#"))]
        return public if len(public) == 1 else []


class KeptRoot(AnsweredRoot):
    """The root a repository keeps: the root of the aggregate it is in, which no second repository keeps. Its one
    operation may be the one that saves the root, so only one called as it loads answers it."""

    def __init__(self) -> None:
        super().__init__("accesses", "+ load({variable}Id: {root}Id): {root}")

    def _only_operation(self, read: Any) -> list[Any]:
        return []

    def refused_in(self, aggregate: Node, target: Node) -> str:
        other = target.practice.reading.in_graph.edge_index.direct_parent(target)
        return "" if other is aggregate else f"a repository keeps the root of its own aggregate, {aggregate.path}; move the repository to {other.path} instead"


class TakenObjects(OperationLinks):
    """What the operations of a block take as a parameter: the domain object a specification judges, or the root of
    each aggregate a domain service works on."""

    def named_on(self, card: Any) -> str:
        return " ".join(parameter.type_hint or "" for operation in card.operations for parameter in operation.parameters)

    def declared(self, block: str, taken: list[str]) -> str:
        """The operation of the block called block that takes each class of taken, as a card writes it."""
        parameters = ", ".join(f"{variable_of(each)}: {each}" for each in taken)
        return self._operation.format(block=variable_of(block), parameters=parameters)

    def handed(self, operation: Any, name: str) -> list[str]:
        return [each.name for each in self._handed(operation, name)]

    def _handed(self, operation: Any, name: str) -> list[Any]:
        return [each for each in operation.parameters if _names(each.type_hint, name)] if name else []

    def changed_on(self, read: Any, change: LinkChange) -> None:
        if change.out:
            for operation in read.operations:
                self._handed_another(read, operation, change)
            return
        added = read.member_of(self.declared(read.name, [change.into]))
        operation = self._taking(read, change.taken_by or added.name)
        if operation is None:
            read.member_put_on(added)
        else:
            self._handed_too(read, operation, added.parameters[0])

    def _handed_another(self, read: Any, operation: Any, change: LinkChange) -> None:
        """Have operation of read take the class put in where it takes the one taken out, and no second one where it
        takes it already; each parameter that took the one taken out goes when none is put in."""
        held = self._handed(operation, change.out)
        if not held:
            return
        if not change.into or self._handed(operation, change.into):
            operation.parameters = [each for each in operation.parameters if not any(each is gone for gone in held)]
            return
        for each in held:
            each.type_hint = retyped(each.type_hint, change.out, change.into)
            if _called(each) == variable_of(change.out):
                self._refused_when_called(read, operation, variable_of(change.into))
                each.name = each.name.replace(_called(each), variable_of(change.into))

    def _handed_too(self, read: Any, operation: Any, parameter: Any) -> None:
        """Have operation of read take parameter too, before the first a caller may leave out, since none that must be
        given can follow it; one of its name with no type yet is the one it is."""
        named = next((each for each in operation.parameters if _called(each) == parameter.name and not each.type_hint), None)
        if named is not None:
            named.type_hint = parameter.type_hint
            return
        self._refused_when_called(read, operation, parameter.name)
        held = operation.parameters
        at = next((at for at, each in enumerate(held) if each.default or each.name.endswith("?") or each.name.startswith("*")), len(held))
        operation.parameters = [*held[:at], parameter, *held[at:]]

    def _refused_when_called(self, read: Any, operation: Any, name: str) -> None:
        """Refuse to have operation of read take a parameter called name when it takes one already
        (*AggregateRuleBroken*)."""
        held = next((each for each in operation.parameters if _called(each) == name), None)
        if held is not None:
            raise AggregateRuleBroken(f"handing {read.name} one more aggregate", f"its operation {operation.name} takes a parameter called {name} already, `{held.name}: {held.type_hint}`; call that one something else first")

    def _taking(self, read: Any, name: str) -> Any:
        """The operation of read that takes what the block is linked to: the one called name, else the first of its
        public ones that takes something, else the first; none when it has none. A helper of its own, or one that only
        tells something, is handed nothing."""
        public = [each for each in read.operations if not read.is_constructor(each) and not each.is_private and not each.name.startswith(("_", "#"))]
        called = [each for each in public if is_one_name(each.name, name)]
        return next(iter([*called, *(each for each in public if each.parameters), *public]), None)


class JudgedObject(TakenObjects):
    """The one entity or value object a specification judges, handed to its ``isSatisfiedBy``; an entity inside another
    aggregate is reached only by its root, so it is refused."""

    def __init__(self) -> None:
        super().__init__("judges", "+ isSatisfiedBy({parameters}): boolean")

    def refused_in(self, aggregate: Node, target: Node) -> str:
        return entered_only_by_root(aggregate, target)


class WorkedOnAggregates(TakenObjects):
    """The aggregates a domain service works on, each handed to its operation by its root."""

    def __init__(self) -> None:
        super().__init__("worksOn", "+ {block}({parameters}): void")

    def name_of(self, target: Node) -> str:
        root = next((edge.child for edge in target.practice.reading.in_graph.edge_index.from_parent("root", target)), None)
        return root.name if root is not None else target.name

    def refused_in(self, aggregate: Node, target: Node) -> str:
        roots = target.practice.reading.in_graph.edge_index.from_parent("root", target)
        return "" if roots else f"{target.path} states no root yet, and a service is handed an aggregate by its root; add it with aggregate.new_entity_root"


# The links each kind of building block holds.
LINKS_OF_KIND: dict[str, BlockLinks] = {
    "Repository": KeptRoot(),
    "Factory": AnsweredRoot("creates", "+ create(): {root}"),
    "Specification": JudgedObject(),
    "DomainService": WorkedOnAggregates(),
}
ASSOCIATED_ENTITIES = AssociatedEntities()
LINKS_OF_KIND.update({"EntityRoot": ASSOCIATED_ENTITIES, "Entity": ASSOCIATED_ENTITIES})
