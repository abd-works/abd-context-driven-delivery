"""KindSchema. What the schema of a kind of node's practice declares of the types the kind edits, read as the kind's class
is declared, before any practice or graph is open: the practice's ``model/schema.yaml`` is found beside the kind's
module, with the patterns' schemas that add to it (*WrittenBlocks*), so a kind's tools are made from the schema as its
other declarations make theirs (*DeclaredTools*)."""

from __future__ import annotations

from harness.annotations.class_folder import class_folder
from harness.graph.schema_edges import SchemaKey
from harness.guidance.node_tools import edited_types
from harness.guidance.written_blocks import WrittenBlocks


class KindSchema:
    """*KindSchema* is the schema of the practice a kind of node belongs to, the one beside the nearest of its classes
    written in a practice's folder, and what it declares of the types the kind edits (``edited_types``); nothing for a
    kind written in no practice's folder. The practice it extends is the one beside the nearest further class of the
    kind written in another practice's folder, as a domain class is a Clean Engineering class, so a type of it that is a
    type there writes what that practice's schema says of it besides, as a domain class writes a class's dependencies."""

    def __init__(self, kind: type) -> None:
        self._kind = kind
        found: dict[str, WrittenBlocks] = {}
        for base in kind.__mro__[:-1]:
            blocks = WrittenBlocks.beside(class_folder(base))
            if blocks is not None:
                found.setdefault(blocks.key, blocks)
        practices = list(found.values())
        self._blocks = practices[0].extending(practices[1]) if len(practices) > 1 else next(iter(practices), None)

    def written(self) -> dict[str, str]:
        """How the files of the types the kind edits write each relationship as links, as the ``written:`` blocks of
        the practice's schema and its patterns' say for them (*WrittenBlocks*): the relationships its link tools edit.
        A relationship the kind marks as one no tool of its edits (``facts_not_edited``) is left out, as a background
        is a Given in the schema but links no class itself: its givens do; and so is one it names another tool for
        (``fact_tools``), as an interaction's When→Then pair, which its screen or control sets whole."""
        found = self._blocks.of(*edited_types(self._kind)) if self._blocks is not None else {}
        left = {mark for base in self._kind.__mro__ for marks in ("facts_not_edited", "fact_tools") for mark in vars(base).get(marks, {})}
        return {relation: written for relation, written in found.items() if relation not in left}

    def written_only_on(self) -> dict[str, tuple[str, ...]]:
        """Each relationship of ``written`` that not every type the kind edits writes, with the types that write it: a
        control's tools edit a plain control and a Story Demo control, and only a Story Demo control writes bound_property,
        so its link tools say so and a plain control refuses it. Only the types of the nodes its tools load count, not
        a type every node of the practice is, such as ``storyNode``."""
        if self._blocks is None:
            return {}
        types = [key for key in edited_types(self._kind) if self._blocks.declares(key) and self._kind.loads_type(SchemaKey(key).node_type)]
        writing = {relation: tuple(key for key in types if relation in self._blocks.of(key)) for relation in self.written()}
        return {relation: keys for relation, keys in writing.items() if len(keys) < len(types)}
