"""State handed down as parameters: a value an operation takes and hands on, unchanged, to the next operation and that
one to the next; and one value every operation of a class takes. Each is state an object should hold, so the
operations read it there instead of being handed it again on every call."""

from __future__ import annotations

from collections.abc import Iterable
from typing import TYPE_CHECKING, NamedTuple

from cdd_guidance.practices.clean_engineering.reading.compared_reads import FactReads
from cdd_guidance.practices.clean_engineering.model.source_facts import CONSTRUCTOR_NAMES
from cdd_guidance.practices.clean_engineering.reading.call_arguments import CallArguments
from cdd_guidance.practices.clean_engineering.reading.folder_facts import record_fact
from cdd_guidance.practices.clean_engineering.reading.operation_facts import qualified_name
from cdd_guidance.practices.clean_engineering.measures.read_facts import parameters_of

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

    from cdd_guidance.practices.clean_engineering.reading.kept_bodies import KeptOperations
    from cdd_guidance.practices.clean_engineering.reading.production_classes import ProductionClasses

# The fact the operation that starts handing a value down keeps: the parameter, and each operation it passes through.
HANDS_DOWN = "hands_down"
# The fact a class keeps when every one of its operations takes one parameter: its name, and how many operations.
TAKEN_BY_EVERY_OPERATION = "taken_by_every_operation"
# The parameter a method takes for its own object, which no caller hands down.
_OWN_OBJECT = frozenset({"self", "cls"})
# A class needs at least two operations for one parameter to be taken by every one.
_FEWEST_OPERATIONS_COMPARED = 2

# One hand-on: an operation, and the parameter of it that holds the value.
_Step = tuple[str, str]


class HandsOn(NamedTuple):
    """<<Value Object>> What one operation hands on: its node id, its name as a fact names it, the class it belongs to,
    else its file, and each step it hands a value from, with the step of the operation it calls that receives it."""

    node_id: str
    name: str
    owner: str
    steps: tuple[tuple[_Step, _Step], ...]


class HandedDownParameters:
    """Each production operation that takes a parameter and hands it, unchanged, as an argument to an operation it
    calls, which hands it on again; the operation that starts the chain that reaches the most other classes keeps it
    (``hands_down``: the parameter, how many times the value passes to another class, and the operations,
    `Class.operation`, in the order the value passes them). A value handed between one class's own operations stays
    with the object that holds it, so only a pass to another class counts. What each operation hands on is kept from one
    record to the next (*KeptOperations*): a refresh reads again only the operations it changed and those whose calls it
    did, and follows the chains again only when one of them hands on another value (card 2f5349326f11)."""

    # What it reads of the graph and writes there, so a refresh runs it again only when what it reads changed.
    reads = FactReads((HANDS_DOWN,), types=frozenset({"Operation"}), facts=frozenset({"body_text", "owner"}), edges=frozenset({"hasParameter", "invokes"}))

    def __init__(self, in_graph: "PracticeNodes", kept: "KeptOperations", whole: bool) -> None:
        self._in_graph = in_graph
        self._kept = kept
        self._whole = whole

    def record(self) -> None:
        calling = self._in_graph.edge_index.parents_touched.take(HANDS_DOWN)
        taken = self._kept.taken(self._in_graph, self._whole or calling is None, calling)
        hands_on = self._kept.of_each
        before = sorted(hands_on.pop(id(node)) for node in taken.gone)
        reader = HandOnReader(self._kept.held)
        read = {id(node): reader.read(node) for node in taken.now}
        hands_on.update(read)
        chains, held = self._kept.found, taken.now
        if taken.is_whole or before != sorted(read.values()):
            found = HandOnChains(hands_on.values()).longest()
            changed = {node_id for node_id in chains.keys() | found.keys() if chains.get(node_id) != found.get(node_id)}
            chains = self._kept.found = found
            held = [*held, *(node for node in self._kept.held.values() if node.node_id in changed)]
        for node in held:
            record_fact(node, HANDS_DOWN, chains.get(node.node_id, []))
        self._kept.settled()


class HandOnReader:
    """Reads what each operation hands on, among production, the production operations by their ``id``. The names of the
    parameters an operation takes are read once for one record."""

    def __init__(self, production: dict[int, "Node"]) -> None:
        self._production = production
        self._names: dict[int, list[str]] = {}

    def read(self, operation: "Node") -> HandsOn:
        """Each of the operation's parameters it hands, as written, to an operation of the code it calls. A value handed to a
        constructor is how the object built comes to hold it, which is what the rule asks for, so it ends the chain."""
        calls = CallArguments(str(operation.get_fact("body_text") or ""))
        called = [edge.child for edge in operation.graph.edges.from_parent("invokes", operation)]
        handed = [callee for callee in called if id(callee) in self._production and callee is not operation and callee.name not in CONSTRUCTOR_NAMES]
        steps = tuple(((operation.node_id, value), onward) for callee in handed for value, onward in self._handed_to(callee, calls, self._parameters(operation)))
        return HandsOn(operation.node_id, qualified_name(operation), str(operation.get_fact("owner") or operation.source.file), steps)

    def _handed_to(self, callee: "Node", calls: CallArguments, taken: list[str]) -> list[tuple[str, _Step]]:
        """Each parameter of taken the body hands to callee, with the step of callee that receives it."""
        receiving = self._parameters(callee)
        received = [self._received(argument, place, receiving) for arguments in calls.of(callee.name) for place, argument in enumerate(arguments)]
        return [(value, (callee.node_id, receiver)) for value, receiver in received if value in taken and receiver]

    def _parameters(self, operation: "Node") -> list[str]:
        """The names of the parameters operation takes, its own object's aside."""
        names = self._names.get(id(operation))
        if names is None:
            names = self._names[id(operation)] = [parameter.name for parameter in parameters_of(operation) if parameter.name not in _OWN_OBJECT]
        return names

    def _received(self, argument: str, place: int, receiving: list[str]) -> tuple[str, str]:
        """The value an argument hands, and the callee's parameter that takes it: by keyword, the parameter of that
        name; else the parameter in its place."""
        keyword, equals, value = argument.partition("=")
        if equals and not value.startswith("=") and keyword.strip() in receiving:
            return value.strip(), keyword.strip()
        positional = argument.strip() if not equals else ""
        return positional, receiving[place] if positional and place < len(receiving) else ""


class HandOnChains:
    """The chains the values handed on make, across what every operation hands on."""

    def __init__(self, hands_on: Iterable[HandsOn]) -> None:
        # Sorted, so the chains do not hang on the order the operations were read in, which a refresh changes.
        self._operations: dict[str, HandsOn] = {}
        self._hands: dict[_Step, list[_Step]] = {}
        for each in sorted(hands_on):
            self._operations[each.node_id] = each
            for step, onward in each.steps:
                self._hands.setdefault(step, []).append(onward)
        # The longest chain of hand-ons from each step, once it is worked out.
        self._chains: dict[_Step, list[_Step]] = {}

    def longest(self) -> dict[str, list]:
        """For each operation that starts a chain, by its node id, the one that passes to the most other classes, the
        longest of those: its parameter, how many times it passes to another class, and its operations' names."""
        received = {onward for onwards in self._hands.values() for onward in onwards}
        found: dict[str, list] = {}
        for step in sorted(set(self._hands) - received):
            chain = self._longest(step, self._hands, frozenset())
            kept = found.get(step[0], [None, 0, []])
            if (self._crossings(chain), len(chain)) > (kept[1], len(kept[2])):
                found[step[0]] = [step[1], self._crossings(chain), [self._operations[node_id].name for node_id, _name in chain]]
        return found

    def _longest(self, step: _Step, hands: dict[_Step, list[_Step]], seen: frozenset[_Step]) -> list[_Step]:
        """The longest chain of hand-ons from step, never passing one operation's parameter twice. Each step's chain is
        worked out once and kept, so a repository's many calls are followed in time linear in its hand-ons."""
        if step not in self._chains:
            onward = [self._longest(next_step, hands, seen | {step}) for next_step in hands.get(step, []) if next_step not in seen | {step}]
            self._chains[step] = [step, *max(onward, key=self._crossings, default=[])]
        return self._chains[step]

    def _crossings(self, chain: list[_Step]) -> int:
        """How many times the value passes from one class's operation to another class's."""
        owners = [self._operations[node_id].owner for node_id, _name in chain]
        return sum(1 for before, after in zip(owners, owners[1:]) if before != after)


class ParameterEveryOperationTakes:
    """Each production class every public operation of which, constructors and properties aside, takes a parameter of
    the same name (``taken_by_every_operation``: the parameter and how many operations take it)."""

    # What it reads of the graph and writes there, so a refresh runs it again only when what it reads changed.
    reads = FactReads((TAKEN_BY_EVERY_OPERATION,), facts=frozenset({"is_property"}), edges=frozenset({"hasParameter"}), with_classes=True)

    def __init__(self, classes: "ProductionClasses") -> None:
        self._classes = classes

    def record(self) -> None:
        for each in self._classes:
            record_fact(each.node, TAKEN_BY_EVERY_OPERATION, self._taken_by_all(each.operations))

    def _taken_by_all(self, operations: list["Node"]) -> list:
        acting = [
            operation for operation in operations
            if operation.name not in CONSTRUCTOR_NAMES and not operation.name.startswith("_") and not operation.get_fact("is_property")
        ]
        if len(acting) < _FEWEST_OPERATIONS_COMPARED:
            return []
        shared = set.intersection(*({parameter.name for parameter in parameters_of(operation)} - _OWN_OBJECT for operation in acting))
        return [sorted(shared)[0], len(acting)] if shared else []
