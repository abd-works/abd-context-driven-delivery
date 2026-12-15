"""NameFactsInGraph: the facts the story map's rules read of an epic, a story, a scenario or a Background, given again to
the node the knowledge graph holds once an edit renamed it or changed what is under it, no file read again (card
74c5be121f19). Before, a story renamed Handle Artifacts kept the verb of its old name, and a sub-epic left with one story
kept the band of three, so the rules judged the map as it was until the next read of its file."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.stories.model.name_facts import NameFacts, repeats_later, shared_opening

if TYPE_CHECKING:
    from harness.graph.graph import Node, PracticeNodes

_EPIC_TYPES = ("Epic", "SubEpic")


class NameFactsInGraph:
    """*NameFactsInGraph* is the *NameFacts* of nodes as the knowledge graph holds them: a node's name and file, its
    children by the edges that hang them, and the stories beside it, as a read of its file gives them to the part it
    reads (``load_map_facts``)."""

    def __init__(self, nodes: PracticeNodes) -> None:
        self._nodes = nodes

    def give(self, node: Node) -> None:
        """Give node the facts its name and its children now give it, and each story of an epic whether one after it has
        nearly its name; nothing to a node that keeps none, such as a step."""
        if not node.has_fact("child_count"):
            return
        facts = NameFacts(node.name, (node.source.file if node.source is not None else "") or "")
        if node.type in _EPIC_TYPES:
            self._size_epic(facts, node)
        elif node.type == "Story":
            facts.count(len(self._children(node, "scenarios")), label="scenarios")
            facts.judge(facts.opens_with_generic_handler, self._repeats_later_sibling(node))
        elif node.type == "Scenario":
            facts.count(len(self._children(node, "steps")), label="steps")
        else:
            facts.judge(facts.opens_with_generic_handler)
        node.set_facts(facts.facts)

    def give_renamed(self, node: Node) -> None:
        """Give node, just renamed, its facts again, and the epic above it and the stories beside it theirs, which read
        its name."""
        self.give(node)
        epic = self._nodes.edge_index.direct_parent(node)
        if node.type == "Story" and epic is not None:
            self.give(epic)

    def _size_epic(self, facts: NameFacts, epic: Node) -> None:
        # The story map's module imports this one.
        from cdd_guidance.practices.stories.model.story_map import LAYER_BANDS

        parts = self._children(epic, "decomposedInto")
        stories = [part for part in parts if part.type == "Story"]
        facts.count(len(parts), LAYER_BANDS.of_layer(len(stories) < len(parts), epic.type == "SubEpic"))
        facts.judge(shared_verb=shared_opening([story.name for story in stories]))
        names = [story.name for story in stories]
        for at, story in enumerate(stories):
            if story.has_fact("near_duplicate"):
                story.set_fact("near_duplicate", repeats_later(names, at))

    def _repeats_later_sibling(self, story: Node) -> bool:
        epic = self._nodes.edge_index.direct_parent(story)
        beside = [part for part in self._children(epic, "decomposedInto") if part.type == "Story"] if epic is not None else []
        index = next((at for at, part in enumerate(beside) if part is story), None)
        return index is not None and repeats_later([part.name for part in beside], index)

    def _children(self, node: Node, kind: str) -> list[Node]:
        return [edge.child for edge in self._nodes.edge_index.from_parent(kind, node)]
