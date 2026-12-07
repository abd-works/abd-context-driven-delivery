"""Heavy spec for GrillContext: an answer written beside a session graph that builds the whole working copy for real."""

import tempfile
from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.actions.grill_context.grill_context import GrillContext
from harness.graph.graph import Graph
from space.session import Sessions
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue


with description("GrillContext toolset"):
    with context("write_grill_answer tool"):
        with before.each:
            self.tmp = tempfile.TemporaryDirectory()
            self.root = Path(self.tmp.name)
            session = Sessions(self.root).named("main")
            session.workpath = self.root
            self.gc = GrillContext(session)

        # Issue #140 (card d774c781981d): an answer written while the session's graph held the whole working copy waited
        # on a refresh of grill-answers.md, a file no practice reads, behind other calls' whole builds. The graph is
        # built for real here, which takes over a second, so the example is heavy.
        with context("in a session whose graph holds the whole working copy"):
            with it("should not refresh the graph with grill-answers.md, which no practice reads"):
                (self.root / ".context").mkdir()
                (self.root / ".context" / "story-map.md").write_text("# (E) Place Order\n\n### (S) Customer --> Browse Catalog\n", encoding="utf-8")
                self.gc.session.graph.current()
                refreshed = []
                with patch.object(Graph, "refresh", lambda graph, paths, call=None: refreshed.append(paths)):
                    self.gc.write_grill_answer(heading="Why", body="Because the graph reads it whole.")
                expect(refreshed).to(equal([]))
