"""The Performance overlay's graph rules on a real graph of a throwaway git repository: a Then step holding a target,
read through the working-copy build with the overlay recording the target and the measured facts the repository keeps
for it, as a live load does. Heavy, because the overlay asks real git which commits the facts belong to."""
import json
import shutil
from pathlib import Path

from expects import contain, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices and the Performance overlay
from cdd_guidance.practices.performance.rules import BY_SLUG
from cdd_guidance.practices.stories.stories import Stories
from harness.git.git import Git
from harness.graph.rule_fixture import RuleFixture
from harness.installation.data_class import data_of
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_MAP = """---
fidelity: [discovery]
artifact: [story-map]
format: md
---

# Story Map — CDD

# (E) Edit Story Map

## (E) Change Stories

### (S) Agent --> [Rename Story](../story_tests/edit-story-map/change-stories/change_stories_story.test.md)
"""

_SCENARIOS = """---
fidelity: [scenarios]
artifact: [story-scenarios]
format: md
---

## Story: Rename Story

#### Scenario: Rename a story

*Given* the story map holds the story Rename Story
*When* the agent renames the story
*Then* the story is renamed on the map {target}
"""

_SCENARIOS_FILE = "story_tests/edit-story-map/change-stories/change_stories_story.test.md"


def _repository() -> tuple[Path, str]:
    """A throwaway git repository with one commit, and that commit."""
    folder = Path(SPEC_FOLDERS.made(prefix="performance-graph-"))
    git = Git(folder)
    git.run("init", "-q")
    (folder / "README.md").write_text("throwaway\n", encoding="utf-8")
    git.run("add", "README.md")
    git.run("-c", "user.name=spec", "-c", "user.email=spec@example.invalid", "commit", "-q", "-m", "one")
    return folder, git.run("rev-parse", "HEAD")


def _graph(folder: Path, target: str, facts: list[dict] | None = None, commit: str = "") -> RuleFixture:
    files = {".context/story-map.md": _MAP, _SCENARIOS_FILE: _SCENARIOS.format(target=target)}
    if facts:
        files[f".context/measured-facts/{commit}.jsonl"] = "".join(json.dumps(fact) + "\n" for fact in facts)
    return RuleFixture(Stories, files, within=folder)


def _fact(path: str, commit: str, figure: float, limit: float, raised_by: str | None = None) -> dict:
    return {"node": path, "type": "speed", "figure": figure, "unit": "s", "commit": commit, "target_limit": limit,
            "raised_by": raised_by, "product": "cdd-knowledge-graph", "dataset": "cdd-story-map"}


def _said(fixture: RuleFixture, node_type: str) -> list[str]:
    """What graph.return_nodes answers for each metric of the nodes of node_type that have any."""
    found = fixture.practice.reading.graph.return_nodes({"practices": ["stories"], "types": [node_type], "relationships": ["metrics"]})
    return [metric["said"] for node in found for metric in data_of(node)["metrics"]]


def _then(fixture: RuleFixture):
    return next(iter(fixture.practice.reading.in_graph.nodes("Then")))


TARGET = "(target: speed at most 0.3 s on dataset cdd-story-map)"

with description("a Then step holding a speed target") as self:
    with before.each:
        self.folder, self.commit = _repository()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should hold the target the step writes"):
        fixture = _graph(self.folder, TARGET)
        expect(_then(fixture).get_fact("performance_target")["wording"]).to(equal("speed at most 0.3 s on dataset cdd-story-map"))

    with it("should be reported when it names no dataset"):
        fixture = _graph(self.folder, "(target: speed at most 0.3 s)")
        expect(fixture.hits(BY_SLUG["target-names-its-dataset"])).to(equal(
            ["Its speed target names no dataset to measure on: write `(target: speed at most 0.3 s on dataset <name>)`."]))

    with it("should be reported when no budget test recorded it"):
        fixture = _graph(self.folder, TARGET)
        expect(fixture.hits(BY_SLUG["target-has-budget-test"])[0]).to(contain("No budget test has recorded its target"))

    with context("whose fact on the head commit is past it"):
        with it("should be reported naming the figure, the limit and the commit"):
            path = _then(_graph(self.folder, TARGET)).path
            fixture = _graph(self.folder, TARGET, [_fact(path, self.commit, 2.8, 0.3)], self.commit)
            expect(fixture.hits(BY_SLUG["latest-measurement-meets-target"])[0]).to(contain(f"2.8 s on {self.commit} misses by 2.5 s"))

    with context("whose fact on the head commit is within it"):
        with it("should not be reported"):
            path = _then(_graph(self.folder, TARGET)).path
            fixture = _graph(self.folder, TARGET, [_fact(path, self.commit, 0.17, 0.3)], self.commit)
            expect(fixture.hits(BY_SLUG["latest-measurement-meets-target"]) + fixture.hits(BY_SLUG["target-has-budget-test"])).to(equal([]))

    with context("with a fact recorded for it, and one for its scenario, which holds no target"):
        with before.each:
            path = _then(_graph(self.folder, TARGET)).path
            self.scenario = path.rpartition("/")[0]
            self.fixture = _graph(self.folder, TARGET, [_fact(path, self.commit, 0.17, 0.5), _fact(self.scenario, self.commit, 1.2, 2.0)], self.commit)

        with it("should show the figure against the limit the step writes now"):
            expect(_said(self.fixture, "Then")).to(equal([f"speed in s of cdd-knowledge-graph on dataset cdd-story-map, measured on commit {self.commit[:9]}: 0.17, limit 0.3"]))

        with it("should show the scenario's own figure, though it holds no target"):
            expect(_said(self.fixture, "Scenario")).to(equal([f"speed in s of cdd-knowledge-graph on dataset cdd-story-map, measured on commit {self.commit[:9]}: 1.2, limit 2"]))

        with it("should be found by a filter that asks for the nodes with metrics"):
            found = self.fixture.practice.reading.graph.return_nodes({"practices": ["stories"], "relationships": ["metrics"]})
            expect(sorted({data_of(node)["node"]["type"] for node in found})).to(equal(["Scenario", "Then"]))

    with context("whose facts git cannot place, its commits unreadable"):
        with before.each:
            path = _then(_graph(self.folder, TARGET)).path
            self.objects = self.folder / ".git" / "objects"
            self.objects.rename(self.folder / ".git" / "objects-away")
            self.fixture = _graph(self.folder, TARGET, [_fact(path, self.commit, 0.17, 0.3)], self.commit)

        with it("should be read, and reported as a target whose measured facts cannot be read"):
            expect(self.fixture.hits(BY_SLUG["latest-measurement-meets-target"])[0]).to(contain("Its measured facts cannot be read"))

        with it("should hold its measured fact once git answers again"):
            (self.folder / ".git" / "objects-away").rename(self.objects)
            self.fixture.practice.reading.graph.reads.refresh([str(self.fixture.root / ".context/story-map.md")], apart=False)
            expect([_then(self.fixture).get_fact("latest_measurement")["figure"], self.fixture.hits(BY_SLUG["latest-measurement-meets-target"])]).to(equal([0.17, []]))

    with context("raised past the limit its fact was measured against"):
        with it("should be reported when no person's word is recorded"):
            raised = "(target: speed at most 0.5 s on dataset cdd-story-map)"
            path = _then(_graph(self.folder, raised)).path
            fixture = _graph(self.folder, raised, [_fact(path, self.commit, 0.17, 0.3)], self.commit)
            expect(fixture.hits(BY_SLUG["budget-raised-only-by-person"])[0]).to(contain("its limit went from 0.3 s to 0.5 s"))


with description("an operation whose doc comment holds a memory target") as self:
    with before.each:
        self.folder, self.commit = _repository()

    with after.each:
        shutil.rmtree(self.folder, ignore_errors=True)

    with it("should hold the target its doc comment writes"):
        from cdd_guidance.practices.clean_engineering.clean_engineering import CleanEngineering

        code = ('class GraphWorker:\n    def edit(self, story: str) -> str:\n        """Edit one story.\n\n'
                '        Target: memory at most 6 MB on dataset twenty-story-edits\n        """\n        return story\n')
        fixture = RuleFixture(CleanEngineering, {"graph_worker.py": code}, within=self.folder)
        edit = next(node for node in fixture.practice.reading.in_graph.nodes("Operation") if node.name == "edit")
        expect(edit.get_fact("performance_target")["wording"]).to(equal("memory at most 6 MB on dataset twenty-story-edits"))
