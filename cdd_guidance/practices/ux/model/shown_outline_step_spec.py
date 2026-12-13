"""A step a screen's interaction carries out in its When→Then pair, written as its scenario's path and its place there:
an outline's step whose whole text is an example column (``*And* {nudge}``), chained onto the Then before it, which the
explorer tree hangs under the interaction carrying it out rather than under its scenario; and a step written in no
file, which still has its path, so its link is written."""

import json
import sys
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_empty, contain, end_with, equal, expect  # noqa: E402
from mamba import after, before, description, it  # noqa: E402

import cdd_guidance.practices  # noqa: E402, F401
from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, StepType, Story, StoryMap  # noqa: E402
from cdd_guidance.practices.stories.model.story_tree import StoryTree  # noqa: E402
from cdd_guidance.practices.ux.model.claude_design.nodes import ClaudeDesignUxMap  # noqa: E402
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice  # noqa: E402
from cdd_guidance.practices.ux.model.nodes import Interaction, Screen  # noqa: E402
from cdd_guidance.practices.ux.model.ux_map import UxMap  # noqa: E402
from harness.graph.graph import Graph  # noqa: E402
from space.session.spec_support.spec_folders import SPEC_FOLDERS  # noqa: E402

_STORY_FILE = "story_tests/choose-lines/display-plans/display_plans_story.test.md"
_STORY_MAP = f"# (E) Choose Lines\n## (S) Customer --> [Display Plans](../{_STORY_FILE}#story-display-plans)\n"
_SCENARIOS = """# Story: Display Plans

#### Scenario Outline: See the plan catalog

*Given* the catalog holds {plan}
*When* the **User** opens My Paradise
*Then* My Paradise retrieves the plans
  *And* {displayed}
  *And* {nudge}

#### Examples

| example | plan | displayed | nudge |
| --- | --- | --- | --- |
| Atlas | Atlas | the system displays Atlas | the cart shows the nudge |
"""
_HEADING = "#choose-lines/display-plans/see-the-plan-catalog"
_KEY = "Display Plans › See the plan catalog › "
_WHEN = f"[{_KEY}the **User** opens My Paradise]({_HEADING}/step-2)"
_THENS = [f"[{_KEY}My Paradise retrieves the plans]({_HEADING}/step-3)", f"[{_KEY}{{displayed}}]({_HEADING}/step-3/step-1)",
          f"[{_KEY}{{nudge}}]({_HEADING}/step-3/step-2)"]
_UX_MAP = {"name": "Plans", "screens": [{
    "name": "display-plans", "slug": "display-plans", "state": {"page": "plans"},
    "story_keys": ["[Display Plans](#choose-lines/display-plans)"],
    "interactions": [{"type": "Interaction", "name": "open My Paradise", "trigger": "", "effect": "", "destination": None,
                      "pair": {"when": _WHEN, "thens": _THENS}, "state": {"page": "plans", "nudge": True}}],
    "regions": [],
}]}


def _write(root: Path, relative: str, text: str) -> None:
    (root / relative).parent.mkdir(parents=True, exist_ok=True)
    (root / relative).write_text(text, encoding="utf-8")


def _graph_of(root: Path) -> Graph:
    graph = Graph()
    graph.load_working_copy(str(root), {"stories": str(root), "ux": str(root / "ux")}, force=True)
    return graph


with description("an outline's step whose whole text is an example column, shown on a screen of a UX map kept as the graph's slice") as self:
    with before.all:
        self._folder = SPEC_FOLDERS.temporary()
        root = Path(self._folder.name).resolve()
        _write(root, ".context/story-map.md", _STORY_MAP)
        _write(root, _STORY_FILE, _SCENARIOS)
        _write(root, "ux/ux.json", json.dumps(_UX_MAP, indent=2) + "\n")
        _write(root, "ux/ux.json", UxGraphSlice(_graph_of(root)).text_of("ux.json"))
        self.graph = _graph_of(root)
        self.step = next(node for node in self.graph.practices.named("stories").reading.in_graph.nodes() if node.name == "and {nudge}")
        # The explorer tree hangs the step under the group of Thens the interaction carries out, as a rebuild of the
        # Stories tree that left the chained step unplaced, then of the UX tree, does on pml-web's graph.
        interaction = next(iter(self.graph.practices.named("ux").reading.in_graph.nodes("Interaction")))
        shown = next(child for child in interaction.children if child.is_group and child.name == "thenSteps")
        self.step.tree.leave()
        self.step.tree.populate(shown)
        self.copy = ClaudeDesignUxMap.create().copy_of(UxGraphSlice(self.graph).ux_map_of("ux.json"))

    with after.all:
        self._folder.cleanup()

    with it("should key the step by its story and its scenario, though the explorer tree hangs it under the screen"):
        expect(StoryTree.key_of(self.step)).to(equal(f"{_KEY}{{nudge}}"))

    with it("should be at its place under the scenario it is written in"):
        expect(self.step.path).to(end_with("see-the-plan-catalog/step-3/step-2"))

    with it("should write the step's link as its scenario's path and its place there, among its pair's Thens"):
        expect(self.copy.screens[0].interactions[0].step_pair).to(equal({"when": _WHEN, "thens": _THENS}))

    with it("should name no link it could not write"):
        expect(self.copy.unwritten_links).to(be_empty)


with description("a screen of a map followed from the graph, whose interaction carries out steps written in no file, which still have their paths, copied to another format") as self:
    with before.all:
        graph = Graph()
        story_map = StoryMap(graph=graph)
        epic, story, scenario = Epic("Choose Lines", 0), Story("Display Plans", 0), Scenario("See the plan catalog", 0)
        scenario.steps.append(Step("the User opens My Paradise", StepType.WHEN, 0))
        scenario.steps.append(Step("the plans are listed", StepType.THEN, 1))
        story.scenarios.append(scenario)
        epic.stories.append(story)
        story_map.epics.append(epic)
        when, then = StoryTree.of_graph(graph).steps(graph.practices.named("stories").reading.in_graph.nodes("Scenario")[0])
        # A map followed from the graph's nodes, as a slice is read: its screen on no graph, its interaction holding the
        # steps' nodes.
        ux_map = UxMap.create("Plans")
        screen = Screen("display-plans", 0)
        interaction = Interaction("open My Paradise", 0)
        interaction.pair_with(when, [then])
        screen.append_interaction(interaction)
        ux_map.append_screen(screen)
        self.copy = ClaudeDesignUxMap.create().copy_of(ux_map)

    with it("should copy the screen's interaction with the links to its steps' paths"):
        expect(self.copy.screens[0].interactions[0].step_pair).to(equal({
            "when": "[Display Plans › See the plan catalog › the User opens My Paradise](#choose-lines/display-plans/see-the-plan-catalog/step-1)",
            "thens": ["[Display Plans › See the plan catalog › the plans are listed](#choose-lines/display-plans/see-the-plan-catalog/step-2)"]}))
