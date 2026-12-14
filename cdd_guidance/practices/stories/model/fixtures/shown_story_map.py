"""A story map read into a knowledge graph beside a UX map, so its stories are shown on screens, drawn from the graph.

The folder holds ``story-map.md`` and the UX map ``ux/ux.json`` with its design canvas at ``ux/design-canvas/version-1``.
Select Sim is shown on three screens: Select Sim Screen, whose prototype the canvas holds; Pick Plan, whose prototype
it does not; and Far Screen, whose prototype is a file outside the folder. Activate Sim is shown on none.
"""

from __future__ import annotations

from pathlib import Path

from harness.graph.rule_fixture import RuleFixture
from space.session.spec_support.spec_folders import SPEC_FOLDERS

from cdd_guidance.practices.stories.model.graph_story_map import GraphStoryMap
from cdd_guidance.practices.stories.stories import Stories
from cdd_guidance.practices.ux.model.json.nodes import JsonUxMap
from cdd_guidance.practices.ux.model.nodes import Screen
from cdd_guidance.practices.ux.model.ux_map import UxMap
from cdd_guidance.practices.ux.ux import Ux

SHOWN_MAP = """# (E) Onboard A Customer
## (E) Get Sim
### (S) Customer --> Select Sim
### (S) Customer --> Activate Sim
"""

MAP_FILE = "story-map.md"
UX_MAP = "ux/ux.json"
PORTED_SCREEN = "ux/design-canvas/version-1/project/screens/select-sim.dc.html"
# A file beside the folder, which Far Screen's prototype leads to from the canvas's project folder, five folders down.
OUTSIDE_SCREEN = "elsewhere/far.dc.html"
# Each screen's link to Select Sim, a markdown link to the story's path on the map.
SELECT_SIM = "[Select Sim](#onboard-a-customer/get-sim/select-sim)"
_SCREENS = (
    ("Select Sim Screen", "screens/select-sim.dc.html"),
    ("Pick Plan", "screens/pick-plan.dc.html"),
    ("Far Screen", f"../../../../../{OUTSIDE_SCREEN}"),
)


def _ux_map_text() -> str:
    """The UX map showing Select Sim on each screen, as its JSON file writes it."""
    ux_map = UxMap.create()
    for order, (name, prototype) in enumerate(_SCREENS):
        screen = Screen(name, order)
        screen.prototype = prototype
        screen.show_story(SELECT_SIM)
        ux_map.screens.append(screen)
    return JsonUxMap.create().render(ux_map)


class ShownStoryMap:
    """SHOWN_MAP and its UX map read into one knowledge graph in a folder of their own (``root``), and the story map
    the graph's Stories nodes hold (``story_map``), each story carrying the screens its node is shown on."""

    def __init__(self) -> None:
        # Far Screen's file sits beside the folder, so the folder is made in one of the fixture's own, which takes the
        # file with it: beside a folder made in the temporary folder, it was left there by every run.
        self._beside = SPEC_FOLDERS.temporary(prefix="shown-map-")
        files = {MAP_FILE: SHOWN_MAP, UX_MAP: _ux_map_text(), PORTED_SCREEN: "<div></div>\n"}
        self._fixture = RuleFixture(Stories, files, beside=(Ux,), within=Path(self._beside.name))
        self.root = self._fixture.root
        outside = self.root.parent / OUTSIDE_SCREEN
        outside.parent.mkdir(parents=True, exist_ok=True)
        outside.write_text("<div></div>\n", encoding="utf-8")
        tree = self._fixture.practice.reading.story_tree
        self.story_map = GraphStoryMap(tree, [self.root / MAP_FILE], self.root).story_map()

    def close(self) -> None:
        """Remove the folder, and Far Screen's file beside the story map's folder in it."""
        self._beside.cleanup()
