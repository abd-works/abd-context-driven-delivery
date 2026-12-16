"""One node a person may create at the top of a practice's explorer tree: at the practice's root, or in an area of it
such as the Story Map, where no node stands whose own client adds children (``PracticeReading.explorer_creations``)."""

from __future__ import annotations

from dataclasses import dataclass, field

from harness.installation.data_class import data_fields


@data_fields
@dataclass(frozen=True)
class NodeCreation:
    """A kind of node offered at the top of a practice's tree: what a person reads it as, such as ``Epic``; the published
    name of the node tool that makes it, such as ``story-map.new_epic``; and what that tool is sent besides the new
    node's name, such as the story map's file. The page sends the tool with those arguments and the name typed, so the
    graph, not the page, decides which tool makes a top-level node and on which file."""

    label: str
    tool: str
    arguments: dict[str, str] = field(default_factory=dict)
