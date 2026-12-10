"""CDD architecture canvas fixtures: the stories' scenarios and the examples their steps link, bundled for a Claude Design
canvas.

CDD's stories are written as scenario files in markdown (``story_tests/**/*_story.test.md``) and run in Python, so a
canvas, which runs only what its folder holds, cannot run them. The bundle carries what the scenarios hold instead:
each story by its path on the story map (``Node.path``, the kebab case of each name from the top epic down) and each
scenario by its story's path and its own name, as the canvas's explorer asks for them, each outline row by its place, the Whens it
takes, and for each scenario the example rows its steps link by their paths
(``[board leads](#drive-child-windows-from-a-parent/select-parent-ui-to-drive-synchronization/board-leads)``), each under the name of
the table it is written in, as a JavaScript name (``pane layout`` is ``paneLayout``), with an outline row's own values under ``example``. A screen's
``fromFixture`` reads the state a scenario starts from in those rows, never from values typed into the screen.

``CanvasFixtures.load(story, scenario, actions, row)`` answers the examples the scenario's steps link, as far as its
first ``actions`` Whens, so a Then reads the rows its own steps name; ``bindings()`` answers the same rows by name.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, Iterable, List

from harness.annotations.name import Name
from harness.graph.file_lines import long_path

from cdd_guidance.practices.stories.model.markdown.nodes import MarkdownStoryMap

# A step's link to an example row: [its words](#its path on the knowledge graph).
_EXAMPLE_LINK = re.compile(r"\]\(#([^)\s#]+)\)")
_ENTRY = """/* Canvas fixtures for a CDD architecture project, built from its scenario files: generated, never edited. */
var CanvasFixtures = (function () {
  var DATA = __DATA__;
  var bound = {};
  function scenarioOf(story, scenario) {
    var found = (DATA.stories[story] || { scenarios: [] }).scenarios.filter(function (s) { return s.id === scenario; })[0];
    if (!found) throw new Error('Canvas fixtures: no scenario ' + scenario + ' in story ' + story);
    return found;
  }
  function rowsOf(found, actions, row) {
    var named = {};
    found.steps.forEach(function (step, place) {
      if (place >= found.reach[Math.min(actions, found.reach.length - 1)]) return;
      step.examples.forEach(function (id) {
        var example = DATA.examples[id];
        if (example) named[example.name] = example.values;
      });
    });
    if (row >= 0 && found.rows[row]) named.example = found.rows[row];
    return named;
  }
  return {
    stories: function () { return Object.keys(DATA.stories); },
    scenarios: function (story) {
      var out = [];
      ((DATA.stories[story] || {}).scenarios || []).forEach(function (s) {
        if (!s.rows.length) { out.push({ id: s.id, name: s.name, row: -1 }); return; }
        s.rows.forEach(function (values, row) {
          out.push({ id: s.id, name: s.name + ': ' + Object.keys(values).map(function (k) { return values[k]; }).join(' · '), row: row });
        });
      });
      return out;
    },
    load: function (story, scenario, actions, row) {
      bound = rowsOf(scenarioOf(story, scenario), actions || 0, row === undefined ? -1 : row);
      return Promise.resolve(bound);
    },
    bindings: function () { return bound; },
    repositories: function () { return bound; },
    actions: function (story, scenario) { return scenarioOf(story, scenario).reach.length - 1; },
    examples: DATA.examplesByTable,
    pasteFor: function () { return null; },
    canTest: false
  };
})();
"""


class CddCanvasFixtures:
    """Builds ``canvas-fixtures.js`` from a CDD project's scenario files: every story by its path, its scenarios and
    outline rows, and the example rows their steps link."""

    stories_folder = "story_tests"
    scenario_glob = "*_story.test.md"

    def __init__(self, workspace: str | Path) -> None:
        self.workspace = Path(workspace)

    def scenario_files(self) -> List[Path]:
        return sorted((self.workspace / self.stories_folder).rglob(self.scenario_glob))

    def check(self) -> None:
        """Nothing to check: the scenario files are read as they are, and a story with none is left out of the bundle."""

    def build(self, story_paths: Iterable[str], out_file: str | Path) -> Path:
        """Write the bundle to out_file, holding the stories at story_paths that a scenario file writes."""
        data = self.data(story_paths)
        out = Path(out_file)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(_ENTRY.replace("__DATA__", json.dumps(data, ensure_ascii=False)), encoding="utf-8")
        return out

    def data(self, story_paths: Iterable[str]) -> dict:
        """The stories, scenarios and example rows the bundle carries, as JSON: each story at story_paths whose name ends
        its path."""
        wanted: Dict[str, str] = {path.rsplit("/", 1)[-1]: path for path in story_paths}
        stories: Dict[str, dict] = {}
        examples: Dict[str, dict] = {}
        for path in self.scenario_files():
            folder = path.parent.relative_to(self.workspace / "story_tests").as_posix()
            for story in self._stories_of(path):
                self._take_examples(story, f"{folder}/{Name(story.name).kebab}", examples)
                story_path = wanted.get(Name(story.name).kebab)
                if story_path:
                    stories[story_path] = {"name": story.name, "scenarios": [self._scenario(s, story_path) for s in story.scenarios]}
        by_table: Dict[str, List[dict]] = {}
        for example in examples.values():
            by_table.setdefault(example["table"], []).append(example["values"])
        return {"stories": stories, "examples": examples, "examplesByTable": by_table}

    def _stories_of(self, path: Path) -> list:
        relative = path.relative_to(self.workspace).as_posix()
        story_map = MarkdownStoryMap().parse(long_path(path).read_text(encoding="utf-8"), relative)
        return [story for epic in story_map.epics for story in self._stories_under(epic)]

    def _stories_under(self, epic) -> list:
        found = list(epic.stories)
        for inner in getattr(epic, "epics", []) or []:
            found.extend(self._stories_under(inner))
        return found

    def _take_examples(self, story, story_path: str, examples: Dict[str, dict]) -> None:
        """Each example of the story's own Examples table, under its path: the story's path, from the folder of its
        scenarios file under ``story_tests``, and the example's own name, as the steps that link it write it."""
        for example in story._shared_examples().values():
            # an example's value repeats its table's name under the table's own key and under "group"
            value = dict(example.value)
            table = value.get("group") or next(iter(value), "")
            values = {key: text for key, text in value.items() if key not in (table, "group")}
            examples[f"{story_path}/{Name(example.name).kebab}"] = {"table": table, "name": self._script_name(table), "values": values}

    def _scenario(self, scenario, story_path: str) -> dict:
        steps = [{"kind": step._keyword, "examples": _EXAMPLE_LINK.findall(step.markdown_line[2])} for step in self._written_steps(scenario.steps)]
        # reach[n]: how many steps a load past n Whens covers; reach[0] stops at the first When
        whens = [place for place, step in enumerate(steps) if step["kind"] == "When"]
        reach = whens + [len(steps)]
        rows = [self._row_values(example.value) for example in scenario.examples.values()] if scenario.is_outline else []
        return {"id": f"{story_path}/{Name(scenario.name).kebab}", "name": scenario.name, "steps": steps, "reach": reach, "rows": rows}

    def _written_steps(self, steps) -> list:
        """Each step in the order the scenario writes it, an And or a But after the step it continues."""
        written = []
        for step in steps:
            written.append(step)
            written.extend(self._written_steps(step.ands))
        return written

    def _row_values(self, value: dict) -> dict:
        return {key: str(text).replace("`", "") for key, text in value.items() if key != "example"}

    def _script_name(self, table: str) -> str:
        """The name a screen takes the table's row under, as a JavaScript name: "pane layout" is paneLayout."""
        first, *rest = re.findall(r"[A-Za-z0-9]+", table) or ["example"]
        return first.lower() + "".join(word.capitalize() for word in rest)
