"""Heavy spec: a large story map's stories opened one after another in the Knowledge Graph, each held open as the page
keeps it, and the trees the page reads again after them, each within the time a person waits (card d0a4d2f67de2).

On the dev lane on 2026-12-19, with this repository's story map open and the stories a person had opened held,
session.graph_branch took over 10 s 24 times, at worst 64.5 s, and session.graph_trees 647.6 s once: every read waited
behind the graph's one hold while a read found a file changed and built again under it. Opening a story reads only its
own scenarios file (*SessionExplorer* ``graph_branch``), so the hundredth story held open must open as fast as the first,
and the trees, which answer every node held open, must still answer at once. This spec builds a generated story project
of the size that showed it and holds the session to those targets in process, where the dev lane's figures were taken
on the cdd server."""
import shutil
import sys
import time
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from expects import be_below, equal, expect
from mamba import after, before, context, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from harness.git.git import Git
from harness.guidance.practice_catalogue import PRACTICE_CATALOGUE
from space.session import Sessions
from space.session.spec_support.spec_folders import SPEC_FOLDERS
from space.session.spec_support.throwaway_project import ExampleHome

PRACTICE_CATALOGUE.create_all()

# Dataset a-story-map-of-300-stories-1200-scenarios: one epic of 60 sub-epics, each of 5 stories of 4 scenarios, each
# sub-epic's scenarios in one file under story_tests, as this repository keeps them.
SUB_EPICS = 60
STORIES_IN_A_SUB_EPIC = 5
SCENARIOS_IN_A_STORY = 4
# The most a person waits for a node to open (Render Practice Graph In Practice Explorer, 'A node opens at once with
# every file of a large project listed'), the same for the last story opened as for the first.
NODE_OPENS_SECONDS = 1.0
# The most a person waits for the trees the Knowledge Graph reads again, every story held open among them.
TREES_SECONDS = 1.0
PAGE = "knowledge-graph"


def _story_project() -> Path:
    """A git project whose story map holds SUB_EPICS sub-epics of stories, with a scenarios file for each sub-epic."""
    repo = Path(SPEC_FOLDERS.made(prefix="stories-held-open-"))
    story_map = ["# (E) Show Boards"]
    for sub in range(SUB_EPICS):
        story_map.append(f"## (E) Sub Epic {sub}")
        scenarios = [f"# Sub-epic: Sub Epic {sub}\n"]
        for story in range(STORIES_IN_A_SUB_EPIC):
            story_map.append(f"### (S) Person --> Story {sub} {story}")
            scenarios.append(f"## Story: Story {sub} {story}\n")
            for scenario in range(SCENARIOS_IN_A_STORY):
                scenarios.append(f"#### Scenario: Scenario {sub} {story} {scenario}\n\n*Given* a thing {scenario}\n"
                                 f"*When* the Person acts {scenario}\n*Then* it answers {scenario}\n")
        folder = repo / "story_tests" / "show-boards" / f"sub-epic-{sub}"
        folder.mkdir(parents=True)
        (folder / f"sub_epic_{sub}_story.test.md").write_text("\n".join(scenarios), encoding="utf-8", newline="\n")
    (repo / ".context").mkdir()
    (repo / ".context" / "story-map.md").write_text("\n".join(story_map) + "\n", encoding="utf-8", newline="\n")
    git = Git(repo)
    git.run("init", "-q")
    git.run("add", "-A")
    git.run("-c", "user.name=spec", "-c", "user.email=spec@example.invalid", "commit", "-q", "-m", "story map")
    return repo


def _session_of_stories(repo: Path):
    """A session working on the whole project with only Stories on."""
    Sessions(repo).switch("boards", repo, create=True)
    session = Sessions(repo).current()
    for key, practice in session.own_practices.items():
        if key != "stories":
            practice.enable(False)
    return session


def _timed(read):
    started = time.perf_counter()
    answer = read()
    return answer, time.perf_counter() - started


with description("a large story map's stories, opened one after another in the Knowledge Graph and held open") as self:
    with before.all:
        self.home = ExampleHome()
        self.repo = _story_project()
        self.session = _session_of_stories(self.repo)
        self.session.session_graph.current()
        self.session.sessions.answers.begin()
        self.session.graph_trees()

    with after.all:
        shutil.rmtree(self.repo, ignore_errors=True)
        self.home.close()

    with context("once every sub-epic is open"):
        with before.all:
            epic = self.session.graph_trees().trees[0]
            self.session.graph_branch(epic.node.node_id, opened_on=PAGE)
            subs = self.session.graph_branch(epic.node.node_id).children
            self.stories = [story for sub in subs for story in self.session.graph_branch(sub.node.node_id, opened_on=PAGE).children]
            self.opens = [_timed(lambda: self.session.graph_branch(story.node.node_id, opened_on=PAGE))[1] for story in self.stories]
            self.trees, self.trees_seconds = _timed(lambda: self.session.graph_trees().trees)

        with it("should hold every story of the map"):
            expect(len(self.stories)).to(equal(SUB_EPICS * STORIES_IN_A_SUB_EPIC))

        with it("should open the first story within the time a person waits"):
            expect(self.opens[0]).to(be_below(NODE_OPENS_SECONDS))

        with it("should open the last story, every other held open, within the time a person waits"):
            expect(self.opens[-1]).to(be_below(NODE_OPENS_SECONDS))

        with it("should open no story slower than a person waits"):
            expect(max(self.opens)).to(be_below(NODE_OPENS_SECONDS))

        with it("should answer the trees, every story held open, within the time a person waits"):
            expect(self.trees_seconds).to(be_below(TREES_SECONDS))
