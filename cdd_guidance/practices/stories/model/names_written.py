"""NamesWritten. The steps, examples and scenarios of Stories by each name their own text writes as a word, kept between
refreshes and brought up to date from the nodes touched since (*NodesTouched*), so a refresh after a change of the code
finds the few steps that may name what it changed without asking every step of every story: asking each of this
repository's 8,301 steps took 0.04 to 0.33 s of every refresh that reads Stories (card b1c079246c8a)."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Iterable

from harness.graph.nodes_touched import NodeLetGo

from cdd_guidance.practices.clean_engineering.reading.relinked_files import LOOKED_UP_UNREACHED_FACT
from cdd_guidance.practices.stories.model.step_lines import is_markdown
from cdd_guidance.practices.stories.model.story_tree import EXAMPLE_TYPE, STEP_TYPES

if TYPE_CHECKING:
    from harness.graph.graph import Node

    from cdd_guidance.practices.stories.model.story_tree import StoryTree

# A name as code writes one.
_WORD = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
# The name the nodes touched since the index last looked are kept under (*NodesTouched*).
_READER = "names Stories' steps write"
_INDEXED_TYPES = frozenset({*STEP_TYPES, EXAMPLE_TYPE, "Scenario"})


class NamesWritten:
    """Each name the steps, the examples and the scenarios read from code write, with the nodes writing it: a step its
    body, an example and a scenario of a story test the code they were read with, and a step or an example also each
    member name its code looked up and reached nothing by. Made the first time a refresh asks, and from then on kept up
    to date with only the nodes touched since."""

    def __init__(self, tree: "StoryTree") -> None:
        self._tree = tree
        self._in_graph = tree.stories.in_graph
        # The nodes writing each name, by the node's id; none until first asked.
        self._by_name: dict[str, set[int]] | None = None
        # Each node indexed and the names it writes, by its id, to take it out again once touched.
        self._nodes: dict[int, "Node"] = {}
        self._names_of: dict[int, frozenset[str]] = {}

    def steps_writing(self, names: set[str]) -> list["Node"]:
        """Each step whose code may name one of names: every step of a scenario one of whose steps or whose own code
        writes one, and every step of a story one of whose Background steps writes one, since the code that runs before
        a step is taken from those; and each example writing one."""
        if not names:
            return []
        by_name = self._current()
        found: dict[int, "Node"] = {}
        for name in names:
            for key in by_name.get(name, ()):
                self._with_the_steps_after(self._nodes[key], found)
        return list(found.values())

    def steps_of_scenarios(self, scenarios: Iterable["Node"]) -> list["Node"]:
        """Every step written in each of scenarios, in order."""
        return [step for scenario in scenarios for step in self._tree.written_steps(scenario)]

    def _with_the_steps_after(self, node: "Node", found: dict[int, "Node"]) -> None:
        """Add node to found, and the steps whose code before it takes node's: those of its scenario, or every step of
        its story for a step of its Background."""
        found[id(node)] = node
        if node.type == EXAMPLE_TYPE:
            return
        if node.type == "Scenario":
            scenarios = [node]
        else:
            scenario = self._tree.scenario_of(node)
            story = self._tree.story_of(node) if scenario is None else None
            scenarios = [scenario] if scenario is not None else (self._tree.scenarios(story) if story is not None else [])
        for step in self.steps_of_scenarios(scenarios):
            found[id(step)] = step

    def _current(self) -> dict[str, set[int]]:
        """The nodes by the names they write, made from every node the first time and whenever the practice cannot say
        which nodes were touched, else brought up to date with those touched since it last looked."""
        touched = self._in_graph.touched.take(_READER)
        if touched is None or self._by_name is None:
            self._by_name, self._nodes, self._names_of = {}, {}, {}
            for node in self._in_graph.nodes():
                self._index(node)
            return self._by_name
        for key, node in touched.items():
            self._forget(key)
            if not isinstance(node, NodeLetGo) and self._in_graph.node(node.node_id) is node:
                self._index(node)
        return self._by_name

    def _index(self, node: "Node") -> None:
        if node.type not in _INDEXED_TYPES:
            return
        names = frozenset(_WORD.findall(self._text_of(node)))
        unreached = node.data.get(LOOKED_UP_UNREACHED_FACT) or ()
        names |= {str(looked_up).rsplit(".", 1)[-1] for looked_up in unreached}
        key = id(node)
        self._nodes[key] = node
        self._names_of[key] = names
        for name in names:
            self._by_name.setdefault(name, set()).add(key)

    def _forget(self, key: int) -> None:
        for name in self._names_of.pop(key, ()):
            held = self._by_name.get(name)
            if held is not None:
                held.discard(key)
                if not held:
                    del self._by_name[name]
        self._nodes.pop(key, None)

    def _text_of(self, node: "Node") -> str:
        """The text node's code is: a step's body, the code an example or a scenario of a story test was read with."""
        if node.type in STEP_TYPES:
            return str(node.get_fact("body_text") or "")
        source = node.source
        if source is None or (node.type == "Scenario" and is_markdown(source.file or "")):
            return ""
        return source.text or ""
