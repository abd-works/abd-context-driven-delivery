"""The paths of the When steps a ported page's acts carry out: written by the render into the page's script from the
UX map, so the page keys the actions it scripts for a step (``STEP_ACTIONS``) by that step's path, and for a scenario's
Givens (``GIVEN_ACTIONS``) by the scenario's path, and the acts its screens hand it reach them through the UX map's links,
which the node tools keep current on a rename or a move."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Sequence

from cdd_guidance.practices.ux.model.claude_design.script_line import ScriptLine
from cdd_guidance.practices.ux.model.nodes import Interaction, ServesStories
from cdd_guidance.practices.ux.model.story_link import StoryLink
from cdd_guidance.practices.ux.model.ux_map import UxMap

# The line of a page's script that holds the paths, as the render writes it.
_PATHS_LINE = re.compile(r"^const STEP_PATHS = .*;$", re.M)
# A step's place in its scenario at the end of its path, /step-2, and an And's under it, /step-2/step-1.
_STEP_PLACE = re.compile(r"(?:/step-\d+)+$")
# The tables of a page's script keyed by path, each written as JSON on one line: the scenarios' Givens and the steps'.
_GIVENS, _STEPS = "GIVEN_ACTIONS", "STEP_ACTIONS"


class StepPaths(ScriptLine):
    """Each act an interaction of the UX map keeps, its own or an outline row's, by the path of the When step that
    interaction carries out (*steps*), and the path of each scenario a screen, a control or an interaction of the map
    links (*scenarios*)."""

    def __init__(self, steps: Mapping[str, str], scenarios: Iterable[str]) -> None:
        self.steps = dict(steps)
        self.scenarios = set(scenarios)

    @classmethod
    def from_map(cls, ux_map: UxMap) -> "StepPaths":
        """The paths ux_map's screens and controls link, read from each interaction's When and each scenario served."""
        holders: List[ServesStories] = [holder for screen in ux_map.screens
                                        for holder in (screen, *(control for region in screen.regions for control in region.controls))]
        interactions = [interaction for holder in holders for interaction in holder.interactions if interaction.pair is not None]
        steps: Dict[str, str] = {}
        for interaction in interactions:
            for act in _acts_of(interaction):
                steps.setdefault(act, interaction.pair.when.path)
        linked = [link.path for interaction in interactions for link in interaction.pair.links]
        served = [StoryLink.from_shown("Scenario", key).path for holder in holders for key in holder.scenario_keys]
        return cls(steps, [_STEP_PLACE.sub("", path) for path in [*linked, *served] if path])

    def line(self, text: str) -> str:
        """The script line that holds the paths of the acts whose steps text keys actions by: ``const STEP_PATHS = {...};``."""
        keyed = set(_keys(text, _STEPS))
        return "const STEP_PATHS = " + json.dumps({act: path for act, path in sorted(self.steps.items()) if path in keyed}, ensure_ascii=False) + ";"

    def written_into(self, text: str) -> str:
        if not _PATHS_LINE.search(text):
            return text
        line = self.line(text)
        return _PATHS_LINE.sub(lambda _: line, text, count=1)

    def stale_in(self, text: str) -> List[str]:
        """Each key of text's tables that the UX map no longer links, by its table: a scenario no screen links, or a
        step no interaction carries out, as a story renamed or moved leaves the page's keys behind."""
        reached = set(self.steps.values())
        return [*(f"{_GIVENS} {path}" for path in _keys(text, _GIVENS) if path not in self.scenarios),
                *(f"{_STEPS} {path}" for path in _keys(text, _STEPS) if path not in reached)]

    def stale_in_pages(self, copies: Sequence[Path]) -> List[str]:
        """Each stale key (``stale_in``) of each canvas page of copies, named with its page."""
        return [f"{page.name} keys {stale}, which the UX map no longer links"
                for page in self.pages_of(copies) for stale in self.stale_in(page.read_text(encoding="utf-8"))]


def _acts_of(interaction: Interaction) -> List[str]:
    """The act the interaction keeps, then each its outline rows keep; none for a state that names no act."""
    states = [interaction.state or {}, *interaction.example_states.values()]
    return [state["act"] for state in states if isinstance(state, Mapping) and isinstance(state.get("act"), str)]


def _keys(text: str, table: str) -> List[str]:
    """The keys of text's table written as JSON on one line, ``const STEP_ACTIONS = {...};``; none when it holds none."""
    found = re.search(rf"^const {table} = (.*);$", text, re.M)
    return list(json.loads(found.group(1))) if found else []
