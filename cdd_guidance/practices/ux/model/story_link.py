"""StoryLink - a story, scenario, or step a screen shows."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional, Sequence, Union

from harness.graph.graph import Node
from harness.markdown.identity_mark import IDENTITY_SHAPE

from cdd_guidance.practices.stories.model.story_tree import StoryTree, WrittenStoryNodes, linked_node

# An association written as a markdown link: its key as the link's text, and the file and heading it is written at.
_WRITTEN_LINK = re.compile(r"^\[(?P<key>[^\]]+)\]\((?P<target>[^)\s]+)\)$")
# What separates a link target's file from the heading it names.
_HEADING_MARK = "#"


class StoryLinkWithoutTarget(ValueError):  # id:cl-hvs6fs
    """A link to a story, a scenario or a step that names neither a file and heading nor the node's identity: a key
    alone, ``Story › Scenario``, or a markdown link to a file with no ``#heading``. No link between knowledge graph
    nodes is made by matching names, so such a link reaches no node and is refused, naming it."""

    def __init__(self, kind: str, written: str) -> None:
        super().__init__(
            f"The {kind.lower()} link {written!r} names neither a file and heading nor an identity: write it as a "
            f"markdown link to the heading the {kind.lower()} is written at, [key](file#heading), or to its identity, "
            f"[key](#identity)"
        )
        self.kind = kind
        self.written = written


class StoryLink:  # id:cl-71g3kv
    """A story, scenario, or step a screen or a control serves.

    Once that Stories node is on the graph of the screen or control the link holds the node itself, so a story renamed
    after it is linked keeps its screens and the formats write its new name. Until then the link holds what the
    formats store: a markdown link whose text is the key (a story by its name, a scenario as ``Story › Scenario``, a
    step as ``Story › Scenario › Step``) and whose target is the file the story is written in with the heading of the
    story or scenario after ``#``, a step's being its scenario's, or, for a node no heading holds, ``#`` and the node's
    identity alone. A link is followed to that heading or that identity, never matched by its key: one that names
    neither is refused (*StoryLinkWithoutTarget*).
    """

    def __init__(self, kind: str, key: str = "", node: Optional[Node] = None) -> None:
        self.kind = kind
        self._key = key
        self.node = node
        # The file and heading the association was written with as a markdown link; none for one written by its key.
        self.target = ""
        # Where the screen is while it shows this step: the settings that place it, such as the page or an open sheet,
        # for the step group that ends on the step; an empty state keeps the screen as it opens. None for a link that
        # keeps no state, whose step group shows the state of the group before it.
        self.state: Optional[dict] = None
        # The state of each example row of an outline that differs from the step's own, by the row's name, such as the
        # row whose refusal opens an error page.
        self.example_states: dict = {}

    @property
    def keeps_state(self) -> bool:
        """Whether the link keeps a state for the step, or for any example row of it."""
        return self.state is not None or bool(self.example_states)

    def state_record(self) -> dict:
        """The link as the formats write a step with a state: ``{"step": key, "state": {...}, "examples": {...}}``,
        each part only when it keeps one."""
        record: dict = {"step": self.written}
        if self.state is not None:
            record["state"] = dict(self.state)
        if self.example_states:
            record["examples"] = {row: dict(state) for row, state in self.example_states.items()}
        return record

    @classmethod
    def from_shown(cls, kind: str, shown: Union[Node, str]) -> "StoryLink":
        """A link to the Stories node a screen or control serves, or to what a format read for it: a markdown link whose
        text is the key and whose target names the file and heading the node is written at, or the node's identity.
        Anything else a format reads, a key alone or a link to a file with no heading, is refused
        (*StoryLinkWithoutTarget*)."""
        if not isinstance(shown, str):
            return cls(kind, node=shown)
        written = _WRITTEN_LINK.match(shown.strip())
        if written is None or not written.group("target").partition(_HEADING_MARK)[2]:
            raise StoryLinkWithoutTarget(kind, shown)
        link = cls(kind, key=written.group("key").strip())
        link.target = written.group("target")
        return link

    @property
    def key(self) -> str:
        return StoryTree.key_of(self.node) if self.node is not None else self._key

    @property
    def identity(self) -> str:
        """The identity of the node the link names by its identity alone (``#st-4k2p9x``); empty for a link to a
        heading."""
        path, _mark, heading = self.target.partition(_HEADING_MARK)
        return heading if not path and re.fullmatch(IDENTITY_SHAPE, heading) else ""

    @property
    def written(self) -> str:
        """The link as the formats write it: a markdown link to its target, the one it was read with, else the heading
        the node it holds is written at, else the node's identity. A link to a node with neither has nothing to write
        and is refused (*StoryLinkWithoutTarget*), since a key alone would reach no node when read back."""
        return f"[{self.key}]({self.target or self._target_of_node()})"

    def _target_of_node(self) -> str:
        story_tree = StoryTree.of_graph(self.node.graph) if self.node is not None and self.node.practice is not None else None
        headed = story_tree.written_nodes().target_of(self.node) if story_tree is not None else ""
        if headed:
            return headed
        named = linked_node(self.node) if self.node is not None else None
        if named is not None and named.identity:
            return f"{_HEADING_MARK}{named.identity}"
        raise StoryLinkWithoutTarget(self.kind, self.key)

    def resolved_in(self, story_tree: Optional[StoryTree], written_in: Sequence[Path] = ()) -> Optional[Node]:
        """The node this link names in story_tree; the first node found is held from then on. The link's target names
        the node read from that file and heading, the target's path taken from each folder of written_in in turn, then
        from the folders the graph reads. A graph that reads no Stories (no story_tree) names none."""
        if self.node is None and story_tree is not None:
            self.node = self.found_in(story_tree.written_nodes(), written_in)
        return self.node

    def found_in(self, written: WrittenStoryNodes, written_in: Sequence[Path] = ()) -> Optional[Node]:
        """The node this link names, its target followed through written, the Stories nodes by the file each was read
        from, which a run of links shares: the node carrying its identity, else the node written at its heading."""
        if self.identity:
            return written.node_with_identity(self.kind, self.identity, self.key)
        return written.node_written_at(self.kind, self.target, self.key, written_in)
