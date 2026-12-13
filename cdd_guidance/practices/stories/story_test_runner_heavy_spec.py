"""A story test run through the story_test runner, whose scenarios each build a graph in its kept worker, counted as the
story test process's own child processes (card 4eeb9d1d1fcc): no story test closed the throwaway projects its scenarios
opened, so a run kept one worker for each scenario until the process ended, 53 at once for write_node_edit_to_markdown,
about 2.6 GB. The runner enters ``story_tests/story_fixtures.py`` around each scenario, which closes them."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

from expects import equal, expect
from mamba import after, before, context, description, it
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPOSITORY = Path(__file__).resolve().parents[3]
_RUNNER = _REPOSITORY / "cdd_guidance" / "practices" / "stories" / "templates" / "py"
_FIXTURES = _REPOSITORY / "story_tests" / "story_fixtures.py"
_SCENARIOS_BUILDING = 3

_STORY_HEAD = '''from __future__ import annotations

import json
from pathlib import Path

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.agent_tools.tool_call import ToolCall
from space.session import Sessions
from space.session.spec_support.kept_workers import KeptWorkers
from space.session.spec_support.throwaway_project import ThrowawayProject
from story_test import given, scenario, story, then

COUNTS = Path(__file__).with_name("kept.json")


def record_kept_workers() -> None:
    counts = json.loads(COUNTS.read_text(encoding="utf-8")) if COUNTS.exists() else []
    COUNTS.write_text(json.dumps(counts + [KeptWorkers().running()]), encoding="utf-8")


def build_graph_in_its_worker() -> None:
    project = ThrowawayProject()
    (project.root / ".git").mkdir()
    session = project.root / ".sessions" / "kept-workers"
    session.mkdir(parents=True)
    (session / "session.json").write_text(json.dumps({"name": "kept-workers"}), encoding="utf-8")
    code = project.root / "shop" / "cart.py"
    code.parent.mkdir(parents=True)
    code.write_text("class Cart:\\n    def total(self) -> int:\\n        return 1\\n", encoding="utf-8")
    sessions = Sessions.of_project(project.root)
    sessions.switch("kept-workers", project.root, create=True)
    for key, practice in sessions.current().own_practices.items():
        if key != "clean_engineering":
            practice.enable(False)
    ToolCall({}, project.root).session.graph.reads.refresh([str(code)], apart=True)


with story("Build graphs in their workers"):
'''

_SCENARIO_BUILDING = '''    with scenario("Build graph {number}"):
        with given("a project whose graph was built in its kept worker"):
            build_graph_in_its_worker()
        with then("the scenario's kept workers run"):
            record_kept_workers()
'''

_SCENARIO_AFTER = '''    with scenario("After the others"):
        with given("no project of its own"):
            pass
        with then("no kept worker runs"):
            record_kept_workers()
'''


def _story_test(folder: Path) -> Path:
    """A story test under folder, beside a copy of the story_tests tree's shared fixtures, whose scenarios each build a
    graph in its kept worker and record the workers running, then one more scenario that builds none and records them."""
    shutil.copyfile(_FIXTURES, folder / "story_fixtures.py")
    story_file = folder / "build_graphs_story.test.py"
    scenarios = "".join(_SCENARIO_BUILDING.format(number=number) for number in range(1, _SCENARIOS_BUILDING + 1))
    story_file.write_text(_STORY_HEAD + scenarios + _SCENARIO_AFTER, encoding="utf-8")
    return story_file


def _run(story_file: Path) -> subprocess.CompletedProcess:
    environment = dict(os.environ, PYTHONUTF8="1", PYTHONPATH=os.pathsep.join([str(_RUNNER), str(_REPOSITORY)]))
    return subprocess.run(
        [sys.executable, "-m", "story_test", str(story_file)],
        cwd=_REPOSITORY, env=environment, capture_output=True, text=True, timeout=600,
    )


with description("a story test run through the story_test runner"):
    with context("whose scenarios each build a graph in its kept worker, under the story_tests tree's shared fixtures"):
        with before.all:
            self.folder = Path(SPEC_FOLDERS.made(prefix="story-run-"))
            self.run = _run(_story_test(self.folder))
            counts = self.folder / "kept.json"
            self.counts = json.loads(counts.read_text(encoding="utf-8")) if counts.exists() else []

        with after.all:
            shutil.rmtree(self.folder, ignore_errors=True)

        with it("passes every scenario"):
            failed = "" if self.run.returncode == 0 else (self.run.stdout + self.run.stderr)[-3000:]
            expect(failed).to(equal(""))

        with it("runs one kept worker in each scenario, its own, and none once the scenarios that built graphs end"):
            expect(self.counts).to(equal([1] * _SCENARIOS_BUILDING + [0]))
