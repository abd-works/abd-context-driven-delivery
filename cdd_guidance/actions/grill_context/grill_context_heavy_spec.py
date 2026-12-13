"""GrillContext's write_grill_answer against a session graph read whole from a real working copy: a whole read of every
practice's roots is a real graph build, so it runs in the heavy tier. Its wiring, a write refreshing the graph only when
a practice may read it, is held at the unit tier with fakes in harness/guidance_actions/guidance_actions_spec.py."""

from pathlib import Path
from unittest.mock import patch

from expects import equal, expect
from mamba import after, before, context, description, it

from cdd_guidance.actions.grill_context.grill_context import GrillContext
from harness.graph.graph import Graph
from space.session import Session, Sessions
import cdd_guidance.practices  # noqa: F401 - registers the practices with the practice catalogue
from space.session.spec_support.spec_folders import SPEC_FOLDERS


def _session_at(folder: Path) -> Session:
    """A session that works in folder and keeps no log."""
    session = Sessions(folder).named("main")
    session.workpath = Path(folder)
    return session


with description("GrillContext writing an answer") as self:
    # Issue #140 (card d774c781981d): an answer written while the session's graph held the whole working copy waited
    # on a refresh of grill-answers.md, a file no practice reads, behind other calls' whole builds.
    with context("in a session whose graph holds the whole working copy"):
        with before.each:
            self.tmp = SPEC_FOLDERS.temporary()
            self.root = Path(self.tmp.name)
            (self.root / ".context").mkdir()
            (self.root / ".context" / "story-map.md").write_text("# (E) Place Order\n\n### (S) Customer --> Browse Catalog\n", encoding="utf-8")
            self.gc = GrillContext(_session_at(self.root))
            self.gc.session.graph.current()

        with after.each:
            self.tmp.cleanup()

        with it("should not refresh the graph with grill-answers.md, which no practice reads"):
            refreshed = []
            with patch.object(Graph, "refresh", lambda graph, paths, call=None: refreshed.append(paths)):
                self.gc.write_grill_answer(heading="Why", body="Because the graph reads it whole.")
            expect(refreshed).to(equal([]))
