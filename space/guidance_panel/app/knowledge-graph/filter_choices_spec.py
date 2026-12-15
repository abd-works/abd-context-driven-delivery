"""The filter answers the explorer's tests use: Python's own, recorded in filter-choices.json."""
from importlib import import_module

from expects import equal, expect
from mamba import before, description, it

import cdd_guidance.practices  # noqa: F401 - registers the practices the fixture names with the practice catalogue

# The folder is named for its pane, knowledge-graph, so no import statement can spell it.
_RECORD = import_module("space.guidance_panel.app.knowledge-graph.filter_choices_record")

with description("the filter answers the explorer is tested against"):
    with before.all:
        self.kept = _RECORD.read()

    # A change to Graph.filter_choices changes the answers; run filter_choices_record.py to record them again.
    with it("should be the answers Graph.filter_choices gives the explorer's requests now"):
        expect(self.kept["answers"]).to(equal(_RECORD.recorded(self.kept)["answers"]))
