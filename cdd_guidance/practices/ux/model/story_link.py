"""StoryLink - a story, scenario, or step a screen shows."""

from __future__ import annotations

import re
from typing import Any, Iterable, Mapping, Optional, Union

from harness.graph.graph import Node

from cdd_guidance.practices.stories.model.story_tree import StoryTree

# An association written as a markdown link: its key as the link's text, and the path of the node it names after ``#``.
_WRITTEN_LINK = re.compile(r"^\[(?P<key>[^\]]+)\]\(#(?P<path>[^)\s#]+)\)$")
# What ends a step's path: its place in its scenario, from 1.
_STEP_PLACE = re.compile(r"^(?P<scenario>.+)/step-(?P<place>[1-9][0-9]*)$")
# What a link's path holds below its story, for each kind of link, as a refusal shows it.
_PATH_BELOW_STORY = {"Story": "", "Scenario": "/scenario", "Step": "/scenario/step-1"}


class StoryLinkWithoutTarget(ValueError):
    """A link to a story, a scenario or a step that names no path: a key alone, ``Story › Scenario``, or a markdown link
    to a file and a heading. No link between knowledge graph nodes is made by matching names or headings, so such a
    link reaches no node and is refused, naming it."""

    def __init__(self, kind: str, written: str) -> None:
        super().__init__(
            f"The {kind.lower()} link {written!r} names no path: write it as a markdown link to the {kind.lower()}'s "
            f"path, [key](#epic/story{_PATH_BELOW_STORY[kind]})"
        )
        self.kind = kind
        self.written = written


SERVED_KINDS = ("Story", "Scenario")
"""What a screen or a control serves on its own: a story or a scenario. A step reaches the UX only in a When→Then pair."""


class StepServedAlone(ValueError):
    """A step given to a screen or a control to serve on its own: a scenario's steps reach the UX only through the
    When→Then pair an interaction carries out, so a lone step is refused, naming it."""

    def __init__(self, kind: str, shown: Any) -> None:
        super().__init__(
            f"A screen or a control serves stories and scenarios, not a {str(kind).lower()} alone ({shown!r}): link the "
            f"When and the Thens that answer it as one interaction's pair, {{\"when\": ..., \"thens\": [...]}}"
        )
        self.kind = kind


class StepPlaceOutOfRange(ValueError):
    """A link to a step at a place the scenario its path names holds no step at: it reaches no step, and is refused,
    naming it and, once the graph reads it, the file and line that write it, so the link is fixed there."""

    def __init__(self, written: str, steps: int, where: str = "") -> None:
        said = f"The step link {written!r} names no step of its scenario, which has {steps}"
        super().__init__(f"{where}: {said}" if where else said)
        self.written = written
        self.steps = steps


class StoryLink:
    """A story, scenario, or step a screen or a control serves.

    Once that Stories node is on the graph of the screen or control the link holds the node itself, so a story renamed
    after it is linked keeps its screens and the formats write its new path. Until then the link holds what the formats
    store: a markdown link whose text is the key (a story by its name, a scenario as ``Story › Scenario``, a step as
    ``Story › Scenario › Step``) and whose target is ``#`` and the node's path (``Node.path``), a step's ending with its
    place in its scenario, ``/step-2``, and an And or But with its place under the step it continues, ``/step-1/step-1``. A link is followed to that exact path, never matched by its key or its words: one
    that names no path is refused (*StoryLinkWithoutTarget*), and one that names no step of the scenario its path names
    (*StepPlaceOutOfRange*).
    """

    def __init__(self, kind: str, key: str = "", node: Optional[Node] = None) -> None:
        self.kind = kind
        self._key = key
        self.node = node
        # The path the association was written with; none for a link made from a node.
        self.target = ""

    @classmethod
    def from_shown(cls, kind: str, shown: Union[Node, str]) -> "StoryLink":
        """A link to the Stories node a screen or control serves, or to what a format read for it: a markdown link whose
        text is the key and whose target is ``#`` and the node's path. Anything else a format reads, a key alone or a
        link to a file's heading, is refused (*StoryLinkWithoutTarget*)."""
        if not isinstance(shown, str):
            return cls(kind, node=shown)
        written = _WRITTEN_LINK.match(shown.strip())
        if written is None:
            raise StoryLinkWithoutTarget(kind, shown)
        link = cls(kind, key=written.group("key").strip())
        link.target = written.group("path")
        return link

    @property
    def key(self) -> str:
        return StoryTree.key_of(self.node) if self.node is not None else self._key

    @property
    def path(self) -> str:
        """The path of the node the link names: the one it was read with, else the path of the node it holds."""
        return self.target or (self.node.path if self.node is not None else "")

    @property
    def step_words(self) -> str:
        """A step's own words, the last part of its key, ``the Customer opens the book list``."""
        return self.key.split(" › ")[-1]

    @property
    def written(self) -> str:
        """The link as the formats write it: a markdown link to the path of the node it names."""
        return f"[{self.key}](#{self.path})"

    def resolved_in(self, story_tree: Optional[StoryTree]) -> Optional[Node]:
        """The node this link names in story_tree; the first node found is held from then on. A graph that reads no
        Stories (no story_tree) names none."""
        if self.node is None and story_tree is not None:
            self.node = self.found_in(story_tree)
        return self.node

    def found_in(self, story_tree: StoryTree) -> Optional[Node]:
        """The node of this link's kind at its exact path in story_tree; none when no node is there. A step whose
        scenario is there but which names no step of it is refused (*StepPlaceOutOfRange*)."""
        found = story_tree.linked_at(self.kind, self.path)
        placed = _STEP_PLACE.match(self.path) if found is None and self.kind == "Step" else None
        scenario = story_tree.linked_at("Scenario", placed.group("scenario")) if placed is not None else None
        if scenario is not None:
            raise StepPlaceOutOfRange(self.written, len(story_tree.written_steps(scenario)))
        return found


# The edges the graph records of an interaction's pair: to its When, to each of its Thens, and from each of those steps
# back to the interaction.
WHEN_STEP = "whenStep"
THEN_STEPS = "thenSteps"
PAIRED_ON = "pairedOn"
# The edge a map kept as the knowledge graph's slice records from a screen or a control to each step it shows.
SHOWS_STEPS = "showsSteps"


class HalfStepPair(ValueError):
    """A When→Then pair that names a When and no Then, or Thens and no When: an interaction is linked to a When
    together with the Thens that answer it, never to one of them alone, so half a pair is refused, naming it."""

    def __init__(self, written: Mapping[str, Any]) -> None:
        missing = "When" if not written.get("when") else "Then"
        super().__init__(
            f"The step pair {dict(written)!r} names no {missing}: link an interaction to one When and the Thens that "
            f"answer it, {{\"when\": \"[key](#epic/story/scenario/step-2)\", \"thens\": [\"[key](#epic/story/scenario/step-3)\"]}}"
        )
        self.written = dict(written)


# The fact an interaction keeps when the pair it writes is no When→Then pair: why, naming its file and line; empty when whole.
STEP_PAIR_BROKEN = "step_pair_broken"


class NoStepPair(ValueError):
    """A pair whose steps are all there but are no When→Then pair: its When is no When, a Then it names does not answer
    that When, or it leaves out a Then that does. An interaction carries out one whole pair, so the graph read is refused,
    naming the interaction's file and line, the pair and why, so the pair is fixed there."""

    def __init__(self, where: str, written: Mapping[str, Any], why: str) -> None:
        super().__init__(f"{where}: the step pair {dict(written)!r} is no When→Then pair: {why}")
        self.written = dict(written)
        self.why = why


class StepPair:
    """One When of a scenario with the Then steps that answer it, an And or But continuing a Then among them: what a UX
    interaction links to. The When is what sets the interaction off, its trigger; the Thens are what it shows, its
    effect. Each step is a *StoryLink* to its path, so a step is followed to its node and never matched by its words; a
    pair that lacks its When or its Thens is refused (*HalfStepPair*)."""

    def __init__(self, when: StoryLink, thens: Iterable[StoryLink]) -> None:
        self.when = when
        self.thens = tuple(thens)

    @classmethod
    def of(cls, when: Union[Node, str], thens: Iterable[Union[Node, str]]) -> "StepPair":
        """The pair of the When step and the Then steps given, each the Stories node or the link a format writes to it."""
        thens = list(thens)
        no_when = isinstance(when, str) and not when.strip()
        if no_when or not thens:
            raise HalfStepPair({"when": "" if no_when else StoryLink.from_shown("Step", when).written, "thens": thens})
        return cls(StoryLink.from_shown("Step", when), [StoryLink.from_shown("Step", then) for then in thens])

    @classmethod
    def from_record(cls, record: Mapping[str, Any]) -> "StepPair":
        """The pair a format writes, ``{"when": link, "thens": [link, ...]}``; half a pair is refused (*HalfStepPair*)."""
        if not record.get("when") or not record.get("thens"):
            raise HalfStepPair(record)
        return cls.of(record["when"], record["thens"])

    @property
    def links(self) -> list[StoryLink]:
        """The When's link, then each Then's."""
        return [self.when, *self.thens]

    def as_record(self) -> dict[str, Any]:
        """The pair as the formats write it: the When's link and each Then's, each a markdown link to the step's path."""
        return {"when": self.when.written, "thens": [then.written for then in self.thens]}


class PairFit:
    """Whether a When and Thens read from an interaction's links are a When→Then pair of their scenario: the When is a
    When, a Then answers it, every Then given answers it, and no Then that answers it is left out. Every read of a UX
    map checks its pairs with it, the plain formats and the graph's slice alike, so a pair a story change broke stops
    the read wherever it is read."""

    def __init__(self, tree: StoryTree) -> None:
        self._tree = tree

    def why_not(self, when: Node, thens: list[Node]) -> str:
        """Why when and thens are no When→Then pair; empty when they are one."""
        if self._tree.step_phase(when) != "when":
            return f"{StoryTree.key_of(when)} is no When"
        answers = self.answers_to(when)
        if not answers:
            return f"{StoryTree.key_of(when)} has no Then that answers it, and a When with no Then is no interaction"
        stray = [StoryTree.key_of(then) for then in thens if not any(then is answer for answer in answers)]
        if stray:
            verb = "is no Then that answers" if len(stray) == 1 else "are no Thens that answer"
            return f"{', '.join(stray)} {verb} {StoryTree.key_of(when)}"
        left_out = [StoryTree.key_of(answer) for answer in answers if not any(answer is then for then in thens)]
        if left_out:
            return f"it leaves out {', '.join(left_out)}, which answers {StoryTree.key_of(when)}: a pair names every Then of its When"
        return ""

    def answers_to(self, when: Node) -> list[Node]:
        """The Then steps that answer when: those its scenario writes after it, an And or But continuing a Then among
        them, up to the scenario's next When."""
        tree = self._tree
        scenario = tree.scenario_of(when)
        if scenario is None:
            return []
        written = tree.written_steps(scenario)
        own = tree.steps(scenario)
        start = next(index for index, step in enumerate(written) if step is when) + 1
        answers: list[Node] = []
        for step in written[start:]:
            phase = tree.step_phase(step)
            if phase == "when" and any(step is held for held in own):
                break
            if phase == "then":
                answers.append(step)
        return answers
