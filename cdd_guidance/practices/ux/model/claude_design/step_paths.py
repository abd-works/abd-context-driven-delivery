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

# A step's place in its scenario at the end of its path, /step-2, and an And's under it, /step-2/step-1.
_STEP_PLACE = re.compile(r"(?:/step-\d+)+$")
# The tables of a page's script keyed by path, each written as JSON on one line: the scenarios' Givens and the steps'.
_GIVENS, _STEPS = "GIVEN_ACTIONS", "STEP_ACTIONS"
# The table of a page's script that holds the path of each act's When, as the render writes it.
_PATHS = "STEP_PATHS"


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
        interactions = [interaction for holder in holders for interaction in holder.interactions if interaction.step_pair is not None]
        steps: Dict[str, str] = {}
        for interaction in interactions:
            for act in _acts_of(interaction):
                steps.setdefault(act, interaction.step_pair.when.path)
        linked = [link.path for interaction in interactions for link in interaction.step_pair.links]
        served = [StoryLink.from_shown("Scenario", key).path for holder in holders for key in holder.shows_scenarios]
        return cls(steps, [_STEP_PLACE.sub("", path) for path in [*linked, *served] if path])

    def line(self, text: str) -> str:
        """The script line that holds the paths of the acts whose steps text keys actions by: ``const STEP_PATHS = {...};``."""
        keyed = set(_keys(text, _STEPS))
        return f"const {_PATHS} = " + json.dumps({act: path for act, path in sorted(self.steps.items()) if path in keyed}, ensure_ascii=False) + ";"

    def written_into(self, text: str) -> str:
        """text with its tables keyed by the paths the UX map links now (``_rekeyed``) and its step paths line written
        from them; text as it is when its script holds no step paths line."""
        if not _table_line(_PATHS).search(text):
            return text
        rekeyed = self._rekeyed(text)
        line = self.line(rekeyed)
        return _table_line(_PATHS).sub(lambda _: line, rekeyed, count=1)

    def _rekeyed(self, text: str) -> str:
        """text with each key its step paths line gave an act's When, where the UX map now links that When by another
        path, as a story renamed or moved leaves it, moved to the new path: the step's actions to the When's new path,
        and the Givens of its scenario to the new scenario's path."""
        moved = {held: self.steps[act] for act, held in _table(text, _PATHS).items() if self.steps.get(act, held) != held}
        scenarios = {_STEP_PLACE.sub("", held): _STEP_PLACE.sub("", now) for held, now in moved.items()}
        return _with_keys(_with_keys(text, _STEPS, moved), _GIVENS, scenarios)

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


def _table(text: str, table: str) -> Dict[str, object]:
    """text's table written as JSON on one line, ``const STEP_ACTIONS = {...};``; empty when it holds none."""
    found = _table_line(table).search(text)
    return json.loads(found.group(1)) if found else {}


def _keys(text: str, table: str) -> List[str]:
    """The keys of text's table (``_table``)."""
    return list(_table(text, table))


def _with_keys(text: str, table: str, moved: Mapping[str, str]) -> str:
    """text with each key of its table that moved names under the key moved gives it, in its place; text as it is when
    no key moves."""
    held = _table(text, table)
    if not any(key in moved for key in held):
        return text
    line = f"const {table} = " + json.dumps({moved.get(key, key): value for key, value in held.items()}, ensure_ascii=False) + ";"
    return _table_line(table).sub(lambda _: line, text, count=1)


def _table_line(table: str) -> re.Pattern:
    """The line of a page's script that holds table, written as JSON on one line."""
    return re.compile(rf"^const {table} = (.*);$", re.M)
