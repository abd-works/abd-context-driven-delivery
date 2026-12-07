"""CodeNodeTypes. Clean Engineering's node types as the graph's shared tables ask them."""
from __future__ import annotations

from harness.graph.practice_node_types import PracticeNodeTypes


class CodeNodeTypes(PracticeNodeTypes):
    """Clean Engineering's node types: its reading records itself what an operation ``invokes``, what a class
    ``dependsOn``, and the class a property or operation ``hasType`` or ``returnType``, each by what the code reaches in
    its file (*CodeFile*). A schema's ``class`` is an ``OoadClass``; a class lists its members and its concepts, a
    concept the members it groups, and an operation its parameters. A class's concepts sit below its members in the
    explorer tree, each with the members it groups."""

    schema_node_types = {"class": "OoadClass"}
    display_labels = {"OoadClass": "Class"}
    child_lists = frozenset({"participants", "parameters", "concepts", "groups"})
    edge_order = {
        "participants": 1, "parameters": 2, "properties": 3, "concepts": 4, "groups": 4, "hasParameter": 6, "hasType": 7, "returnType": 7,
        "demonstratedThrough": 8, "invokedBy": 9, "returns": 10, "invokes": 12, "dependsOn": 13, "usedBy": 14,
    }
    read_kinds = frozenset({"invokes", "dependsOn", "hasType", "returnType"})
