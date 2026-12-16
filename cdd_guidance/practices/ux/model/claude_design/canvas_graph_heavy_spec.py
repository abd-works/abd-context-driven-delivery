"""Heavy mamba spec: this repository's design canvas, drawn from its whole knowledge graph, carries its graph in a file an
artifact can publish (card 3c1f8a1a79d6). The canvas carried the whole graph, 75 MB, so versions 5 and 6 were published
without it and the story explorer's class cards could not open. The graph is the main session's saved graph, copied so
nothing of the session's is written, opened by names with every file opened as it reads now (``opened_whole``)."""

import shutil
from pathlib import Path

from expects import be_below, expect
from mamba import after, before, description, it

import cdd_guidance.patterns  # noqa: F401 - registers the patterns the saved graph overlays
import cdd_guidance.practices  # noqa: F401 - registers the practices the saved graph holds
from cdd_guidance.patterns.cdd_architecture.cdd_architecture import CddArchitecture
from cdd_guidance.practices.ux.model.claude_design.canvas_graph import GRAPH_SCRIPT
from cdd_guidance.practices.ux.model.claude_design.project_story_canvas import ProjectStoryCanvas
from harness.graph.graph import Graph
from harness.graph.saved_graph import GRAPH_FILE_NAME
from harness.graph.spec_support import opened_whole
from space.session.spec_support.spec_folders import SPEC_FOLDERS

_REPO = Path(__file__).resolve().parents[5]
_UX_ROOT = _REPO / "harness" / ".context" / "ux"
# The most an artifact takes in one file.
_PUBLISH_LIMIT = 32 * 1024 * 1024


with description("this repository's design canvas, drawn from its whole knowledge graph") as self:
    with before.all:
        self.kept = Path(SPEC_FOLDERS.made(prefix="canvas-graph-"))
        saved = _REPO / ".sessions" / "main" / GRAPH_FILE_NAME
        if saved.is_file():
            shutil.copy(saved, self.kept / GRAPH_FILE_NAME)
        graph = Graph()
        graph.kept_in = self.kept
        opened_whole(graph, _REPO)
        canvas = ProjectStoryCanvas(project_root=_REPO, ux_root=_UX_ROOT, stories_root=_REPO, graph=graph,
                                    fixtures=CddArchitecture().canvas_fixtures(_REPO))
        self.script = canvas.drawn(canvas.ux_map()).files()[f"project/{GRAPH_SCRIPT}"]

    with after.all:
        shutil.rmtree(self.kept, ignore_errors=True)

    with it("should carry its graph in a file under the 32 MiB an artifact publishes"):
        expect(len(self.script.encode("utf-8"))).to(be_below(_PUBLISH_LIMIT))
