"""Stories' node types as the graph's shared tables ask them: the relationships its reading records itself, and the
story map's types a session's stories scope."""
from __future__ import annotations

from harness.graph.practice_node_types import PracticeNodeTypes

from cdd_guidance.practices.stories.model.story_tree import STORY_MAP_TYPES


class StoryNodeTypes(PracticeNodeTypes):
    """Stories' node types. Its reading records itself, each from an explicit link, what a step ``invokes`` (its code's
    reach, its realization's linked classes), ``observes`` and ``demonstrates`` (an example's identity or identifier),
    what an example is ``retrievedUsing`` and the examples it ``refersTo``, the modules an epic ``uses``, what a story is ``specifiedBy``, and a
    Background's ``given``. A session that names its stories scopes every node of the story map itself. A schema's
    ``subEpic`` is an ``Epic``, and its ``given``, ``when`` and ``then`` are each a ``Step``."""

    schema_node_types = {"subEpic": "Epic", "given": "Step", "when": "Step", "then": "Step"}
    display_labels = {"SubEpic": "Sub-epic"}
    child_lists = frozenset({"decomposedInto", "background", "scenarios", "steps", "examples", "increments", "stories", "ands"})
    edge_order = {
        "decomposedInto": 1, "background": 2, "given": 2, "scenarios": 3, "steps": 4, "demonstrates": 4, "shownOn": 4, "pairedOn": 4,
        "specifiedBy": 4, "examples": 5, "increments": 6, "stories": 7, "observes": 8, "ands": 9, "uses": 9,
        "retrievedUsing": 11, "invokes": 12, "refersTo": 13,
    }
    read_kinds = frozenset({"invokes", "observes", "demonstrates", "retrievedUsing", "uses", "specifiedBy", "given", "refersTo"})
    scope_types = STORY_MAP_TYPES
