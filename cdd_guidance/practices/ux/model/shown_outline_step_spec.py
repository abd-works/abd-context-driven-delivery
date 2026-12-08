"""A step a screen shows, written by the story canvas as its scenario's path and its place
there: an outline's step whose whole text is an example column (``*And* {nudge}``), chained onto the step before it,
which the explorer tree hangs under the screen showing it rather than under its scenario. A link that truly cannot be
written never stops the copy of the map: it is left out and named in a warning; a step written in no file still has its
path, so its link is written."""

import json
import sys
import tempfile
from pathlib import Path

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

from expects import be_empty, contain, end_with, equal, expect  # noqa: E402
from mamba import after, before, description, it  # noqa: E402

import cdd_guidance.practices  # noqa: E402, F401
from cdd_guidance.practices.stories.model.story_map import Epic, Scenario, Step, Story, StoryMap  # noqa: E402
from cdd_guidance.practices.stories.model.story_tree import StoryTree  # noqa: E402
from cdd_guidance.practices.ux.model.claude_design.nodes import ClaudeDesignUxMap  # noqa: E402
from cdd_guidance.practices.ux.model.graph_slice import UxGraphSlice  # noqa: E402
from cdd_guidance.practices.ux.model.nodes import Screen  # noqa: E402
from cdd_guidance.practices.ux.model.ux_map import UxMap  # noqa: E402
from harness.graph.graph import Graph  # noqa: E402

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
_UX_MAP = {"name": "Plans", "screens": [{
    "name": "display-plans", "slug": "display-plans", "state": {"page": "plans"},
    "story_keys": ["[Display Plans](#choose-lines/display-plans)"],
    "step_keys": [f"[{_KEY}{{nudge}}]({_HEADING}/step-3/step-2)"],
    "step_states": [{"step": f"[{_KEY}{{nudge}}]({_HEADING}/step-3/step-2)", "state": {"page": "plans", "nudge": True}}],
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
        self._folder = tempfile.TemporaryDirectory()
        root = Path(self._folder.name).resolve()
        _write(root, ".context/story-map.md", _STORY_MAP)
        _write(root, _STORY_FILE, _SCENARIOS)
        _write(root, "ux/ux.json", json.dumps(_UX_MAP, indent=2) + "\n")
        _write(root, "ux/ux.json", UxGraphSlice(_graph_of(root)).text_of("ux.json"))
        self.graph = _graph_of(root)
        self.step = next(node for node in self.graph.practices.named("stories").reading.in_graph.nodes() if node.name == "and {nudge}")
        # The explorer tree hangs the step under the group of steps the screen shows, as a rebuild of the Stories tree
        # that left the chained step unplaced, then of the UX tree, does on pml-web's graph.
        screen = next(iter(self.graph.practices.named("ux").reading.in_graph.nodes("Screen")))
        shown = next(child for child in screen.children if child.is_group and child.name == "showsSteps")
        self.step.tree.leave()
        self.step.tree.populate(shown)
        self.copy = ClaudeDesignUxMap.create().copy_of(UxGraphSlice(self.graph).ux_map_of("ux.json"))

    with after.all:
        self._folder.cleanup()

    with it("should key the step by its story and its scenario, though the explorer tree hangs it under the screen"):
        expect(StoryTree.key_of(self.step)).to(equal(f"{_KEY}{{nudge}}"))

    with it("should be at its place under the scenario it is written in"):
        expect(self.step.path).to(end_with("see-the-plan-catalog/step-3/step-2"))

    with it("should write the step's link as its scenario's path and its place there"):
        expect([link.written for link in self.copy.screens[0].links_of("Step")]).to(equal([f"[{_KEY}{{nudge}}]({_HEADING}/step-3/step-2)"]))

    with it("should name no link it could not write"):
        expect(self.copy.unwritten_links).to(be_empty)


with description("a screen of a map followed from the graph, showing a step written in no file, which still has its path, copied to another format") as self:
    with before.all:
        graph = Graph()
        story_map = StoryMap(graph=graph)
        epic, story, scenario = Epic("Choose Lines", 0), Story("Display Plans", 0), Scenario("See the plan catalog", 0)
        scenario.steps.append(Step("the User opens My Paradise"))
        story.scenarios.append(scenario)
        epic.stories.append(story)
        story_map.epics.append(epic)
        step = StoryTree.of_graph(graph).steps(graph.practices.named("stories").reading.in_graph.nodes("Scenario")[0])[0]
        # A map followed from the graph's nodes, as a slice is read: its screen on no graph, holding the step's node.
        ux_map = UxMap.create("Plans")
        screen = Screen("display-plans", 0)
        screen.show_step(step)
        ux_map.append_screen(screen)
        self.copy = ClaudeDesignUxMap.create().copy_of(ux_map)

    with it("should copy the screen with the link to the step's path"):
        expect([link.written for link in self.copy.screens[0].links_of("Step")]).to(equal([
            "[Display Plans › See the plan catalog › the User opens My Paradise](#choose-lines/display-plans/see-the-plan-catalog/step-1)"]))

    with it("should name no link it could not write"):
        expect(self.copy.unwritten_links).to(be_empty)
