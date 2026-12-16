"""ShownLinks. The relations a screen or a control shows what it serves by, as every format writes them: each story
(``shows``), each scenario (``shows_scenarios``) and, in a map kept as the knowledge graph's slice, each step of its
interactions' pairs it shows itself (``showsSteps``). The UX schema's ``written:`` blocks of a screen and a control
name each writer, and the base node's one set of link edits writes them (``PersistentNode.linked``), with what each
relation adds."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cdd_guidance.practices.ux.model.shown_steps import ShownSteps
from cdd_guidance.practices.ux.model.story_link import SHOWS_STEPS, StoryLink
from harness.graph.node_links import LinkText, WrittenLinks

if TYPE_CHECKING:
    from cdd_guidance.practices.ux.model.nodes import ServesStories
    from harness.graph.graph import Node
    from harness.graph.moved_in_graph import MovedInGraph


# The kind of node each relation a screen or a control serves by leads to.
_SERVED_KIND = {"shows": "Story", "shows_scenarios": "Scenario"}


class ServedLinks(WrittenLinks):
    """*ServedLinks* are the links of a screen or a control to the stories (``shows``) or the scenarios
    (``shows_scenarios``) it serves, kept in fact as each format writes them, each story or scenario recording
    ``shownOn`` it."""

    def __init__(self, relation: str, fact: str) -> None:
        super().__init__(relation, fact, back="shownOn")
        self.kind = _SERVED_KIND[relation]

    def taken(self, moved: MovedInGraph, node: ServesStories, links: list[str]) -> None:
        """Have the knowledge graph take links, and keep on the node each that names no path, as a read of them does."""
        super().taken(moved, node, links)
        node._graph_node.practice.reading.links_without_path_kept(node._graph_node)

    def text_of(self, target: Node) -> str:
        """The link to a story by its name, to a scenario as ``Story › Scenario``."""
        return StoryLink.from_shown(self.kind, target).written


class ShownStepLinks(WrittenLinks):
    """*ShownStepLinks* are the links of a screen or a control to the steps it shows itself (*ShownSteps*), which only a
    map kept as the knowledge graph's slice holds, as edges of the graph and in no fact."""

    def __init__(self, relation: str = SHOWS_STEPS, fact: str = "") -> None:
        super().__init__(relation, fact)

    def held_by(self, node: ServesStories) -> list[str]:
        """Each step node shows; none in a nested map."""
        return self._steps(node).links if node.holds_shown_steps else []

    def taken(self, moved: MovedInGraph, node: ServesStories, links: list[str]) -> None:
        """Have the knowledge graph's node show the steps links name, each edge kept holding what it held."""
        self._steps(node).set_to(links)

    def named_by(self, node: ServesStories, written: str) -> str:
        """The path of the step written names among those node shows, or the old id of a link left stale by a step that
        is gone or reworded."""
        named = self._steps(node).named(written) if node.holds_shown_steps else None
        return LinkText(named or written).path

    def text_of(self, target: Node) -> str:
        """The link to a step, as ``Story › Scenario › step``."""
        return StoryLink.from_shown("Step", target).written

    def refused(self, node: ServesStories, path: str) -> str:
        """Why node cannot show the step at path: its map is nested, the step is none it may lead to, or no interaction
        of node carries the step out, and a step reaches a screen only through a When→Then pair."""
        tool = "screen" if node._graph_node.type == "Screen" else "control"
        paired = f"Add the When and the Thens that answer it as one interaction's pair ({tool}.new_interaction, or on the control that sets it off)."
        if not node.holds_shown_steps:
            return (f"{node.change_file} is a nested map, and it holds a step only in the When→Then pair an interaction carries out; only a map "
                    f"kept as the knowledge graph's slice links a screen to a step itself. {paired}")
        why = super().refused(node, path)
        step = self.target_of(node, path)
        if why or step is None or self._steps(node).pairs(step):
            return why
        return f"no interaction of it carries the step out, and a step reaches a screen through a pair. {paired}"

    def _steps(self, node: ServesStories) -> ShownSteps:
        return ShownSteps(node._graph_node)


SERVED_LINKS = tuple(ServedLinks(relation, relation) for relation in _SERVED_KIND)
"""The stories and the scenarios a screen or a control serves, as every format writes them, for the reading's own reads
of them; a node's link edits write them by the writer its schema names (``PersistentNode.link_fields``)."""
SERVING_TYPES = ("Screen", "Control", "StoryDemoControl")
"""The node types that serve stories: a screen, and each kind of control on it."""
SHOWN_RELATIONS = (*_SERVED_KIND, SHOWS_STEPS)
"""Each relation a screen or a control shows something by."""

SHOWN_LINK_DETAILS = {
    "link": "``shows`` leads to a story, ``shows_scenarios`` to a scenario and ``showsSteps`` to a step, and the story or scenario records "
            "shownOn it. A step, such as shop/browse-books/pick-a-book/step-3, is shown only once an interaction of it, or of a control on "
            "it, carries the step out, and only in a map kept as the knowledge graph's slice: a nested map refuses it, and a drawing, a "
            "board or a mockup's page leaves it out. Send several in one graph.batch.",
    "unlink": "A link whose path names nothing on the story map (``shown-links-name-a-node``) is taken out so too, and a step link left "
              "stale (``step-links-reach-a-step``) by the old id the finding gives.",
}
"""What the link tools of a screen and a control say of the stories, scenarios and steps they link to."""
