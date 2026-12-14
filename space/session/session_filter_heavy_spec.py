"""The session's filter asks its real knowledge graph whether a path is a node's: a throwaway project's story map read into
the session's graph, a sub-epic's path kept in an area, and a story's name refused (CDR 0007 of harness/graph). The unit
examples in session_filter_spec.py fake the graph at *GraphNodePaths*; this crosses it."""
import json

from expects import contain, equal, expect, raise_error
from mamba import after, before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices the session's graph reads with
from space.session import Sessions
from space.session.session_filter import NotANodePathError
from space.session.spec_support.throwaway_project import ThrowawayProject

_STORY_MAP = """\
# (E) Sell Books

## (E) Take Orders

### (S) Customer --> Place Order
"""
_TAKE_ORDERS = "sell-books/take-orders"


with description("the areas of a session whose graph holds a story map") as self:
    with before.all:
        self.project = ThrowawayProject()
        (self.project.root / ".context").mkdir()
        (self.project.root / ".context" / "story-map.md").write_text(_STORY_MAP, encoding="utf-8")
        self.session = Sessions(self.project.root).current()
        self.session.session_graph.current()
        self.session.filter.set("primary_area_of_change", "stories", [_TAKE_ORDERS])

    with after.all:
        self.session.session_graph.let_go()
        self.project.close()

    with it("should keep a sub-epic's path the graph holds"):
        saved = json.loads(self.session.session_file.read_text(encoding="utf-8"))
        expect(saved["filter"]).to(equal({"primary_area_of_change": {"stories": [_TAKE_ORDERS]}}))

    with it("should refuse a story's name, which no node is at"):
        expect(lambda: self.session.filter.add("areas_impacted", "stories", ["Place Order"])).to(raise_error(NotANodePathError, contain("Place Order")))
