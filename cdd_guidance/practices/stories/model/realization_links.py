"""RealizationLinks. A markdown step's realization, under a Given as under a When, names the model operations the step
leads to, as a story test's step calls the code it tests: each is an edge from the step to the operation in the domain
model (DDD) or the class model (Clean Engineering) its domain terms link to."""

from __future__ import annotations

import re
from pathlib import Path
from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.step_lines import StepLines
from cdd_guidance.practices.stories.model.term_links import ModelHeadings

if TYPE_CHECKING:
    from harness.graph.graph import Node
    from harness.graph.practice_reading import PracticeReading

    from cdd_guidance.practices.stories.model.relinked_steps import RelinkedSteps
    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# A realization's call: what it is called on, written as the realization writes it (`Cart`, `checkout-flow`,
# `self.session`), then the operation's name and its opening bracket.
_REALIZED_CALL = re.compile(r"^(?P<receiver>.+?)\.(?P<operation>[A-Za-z_$][\w$]*)\s*\(")
# The name a realization gives the value a call returns, written before the call (``line = cart.addLine(plan)``).
_ASSIGNED_NAME = re.compile(r"^(?P<name>[A-Za-z_$][\w$]*)\s*=\s*")
# The class a return type names, read from its first word: ``AppliedVoucher``, ``Line[]``, ``Plan | null``.
_RETURNED_CLASS = re.compile(r"^\s*(?P<name>[A-Za-z_$][\w$]*)")
# The fact a step with a realization records once a model is read: whether its realization names an operation of it.
REALIZATION_REACH_FACT = "realization_reach"
REALIZATION_REACHES_MODEL = "model"
REALIZATION_REACHES_NONE = "none"


class RealizationLinks:
    """The edges from each step whose realization names calls (its ``realization_calls`` fact) to the model operations
    they name: the step ``invokes`` each, which is ``invokedBy`` the step. A call is matched only inside the model
    documents the step's own domain-term links lead to (*ModelHeadings*), never by its name across the whole model: a
    call on a class those documents hold (``Cart.addBook``) is that class's operation of that name; a call on anything
    else, an example or a field (``checkout-flow.edit_text``), names no class, so it is never guessed to be the
    operation of a linked class that declares the name. An operation the model no longer declares leaves the step
    unlinked. Each step with a realization whose links lead to a document the graph read records whether
    it reached the model (``realization_reach``), which the rule code-steps-invoke-code reads; a step whose links lead
    to no document read records nothing, as scenarios are often written before the model they will join."""

    def __init__(self, tree: StoryTree, models: list[PracticeReading], relinked: RelinkedSteps) -> None:
        self.tree = tree
        self.graph = tree.stories.graph
        stories_root = Path(tree.stories.in_graph.source_root)
        self.headings = [ModelHeadings(stories_root, model) for model in models]
        self.lines = StepLines(tree)
        self.relinked = relinked

    def link(self) -> None:
        """Link each step with a realization on a whole read, and on a refresh each whose links lead to a document it
        read again (*RelinkedSteps*); every other one keeps the links the graph holds."""
        for step in self.tree.every_step():
            calls = step.get_fact("realization_calls") or []
            if calls and self._links(step):
                self._link_step(step, calls)

    def _links(self, step: "Node") -> bool:
        return self.relinked.is_whole or self.relinked.links_terms_of(step, self.headings, lambda: (link for heading in self.headings for link in heading.links_of(step)))

    def _link_step(self, step: "Node", calls: list[str]) -> None:
        linked = LinkedModel(step, self.headings)
        if not linked.reads_a_document:
            return
        operations = linked.operations_called_by_any(calls)
        step.set_fact(REALIZATION_REACH_FACT, REALIZATION_REACHES_MODEL if operations else REALIZATION_REACHES_NONE)
        for operation in operations:
            self.graph.edges.relate("invokes", step, operation, self.lines.named_on(step, operation))
            self.graph.edges.relate("invokedBy", operation, step)


class LinkedModel:
    """What one step's domain-term links reach in the model: the nodes and the operations of every class in the
    documents they lead to."""

    def __init__(self, step: "Node", headings: list[ModelHeadings]) -> None:
        links = [(heading, link) for heading in headings for link in heading.links_of(step)]
        documents = {(heading, link.document) for heading, link in links}
        read = [node for heading, document in documents for node in heading.nodes_in(document)]
        self._operations = [node for node in read if node.type == "Operation"]
        # Every name the documents give a node, a class's among them, so a call on a class that declares no operation
        # of the name is never matched to another class's.
        self._names = {node.name for node in read}

    @property
    def reads_a_document(self) -> bool:
        """Whether the step's links lead to a document the graph read a node from."""
        return bool(self._names)

    def operations_called_by_any(self, calls: list[str]) -> list["Node"]:
        """The operations calls name, each once, in the order the calls name them. A name a call gives what it returns
        (``voucher = AppliedVoucherRepository.forCode(code)``) stands, in the calls after it, for the class the called
        operation's return type names, so ``voucher.redeem(plans)`` is that class's operation; the model says the
        class, never the operation's name alone."""
        found: list["Node"] = []
        locals_: dict[str, str] = {}
        for call in calls:
            operations = self._operations_called_by(call, locals_)
            assigned = _ASSIGNED_NAME.match(call.strip())
            if assigned is not None and len(operations) == 1:
                returned = _RETURNED_CLASS.match(str(operations[0].get_fact("return_type") or ""))
                if returned is not None and returned.group("name") in self._names:
                    locals_[assigned.group("name")] = returned.group("name")
            found.extend(operation for operation in operations if operation not in found)
        return found

    def _operations_called_by(self, call: str, locals_: dict[str, str]) -> list["Node"]:
        """The operations call names, after the name it gives what the call returns: of the class it is called on, or
        of the class a name an earlier call gave stands for (locals_), when the linked documents hold that class; none
        for a call on anything else, and for a call that is not on an object, a constructor among them."""
        found = _REALIZED_CALL.match(_ASSIGNED_NAME.sub("", call.strip(), count=1))
        if found is None:
            return []
        receiver = found.group("receiver").rsplit(".", 1)[-1].strip()
        receiver = locals_.get(receiver, receiver)
        named = found.group("operation")
        return self._declared(named, {receiver}) if receiver in self._names else []

    def _declared(self, name: str, owners: set[str]) -> list["Node"]:
        return [operation for operation in self._operations if operation.name == name and operation.get_fact("owner") in owners]
