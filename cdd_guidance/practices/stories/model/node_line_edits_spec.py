"""An edit of a story map written at the lines of the nodes it changed, which the knowledge graph gives each node."""

from expects import equal, expect
from mamba import context, description, it

from cdd_guidance.practices.stories.model.node_line_edits import NodeLineEdits

_BEFORE = "# (E) Check Out <!-- id:ep-aaaaaa -->\n## (S) Shopper --> Pay For Order <!-- id:st-bbbbbb -->\n"
_RENAMED = "# (E) Check Out <!-- id:ep-aaaaaa -->\n## (S) Shopper --> Pay For Basket <!-- id:st-bbbbbb -->\n"
_FILE = "# (E) Check Out <!-- id:ep-aaaaaa -->\n\n\n## (S) Shopper --> Pay For Order <!-- id:st-bbbbbb -->\r\n"
_LINES = {"ep-aaaaaa": 1, "st-bbbbbb": 4}


with description("an edit of a story map written at its nodes' own lines"):
    with context("that renames a story"):
        with it("should write the story's line at the line the graph gives it, keeping every other line and its ending"):
            expect(NodeLineEdits(_BEFORE, _RENAMED, _LINES).applied_to(_FILE)).to(equal(_FILE.replace("Pay For Order", "Pay For Basket")))

    with context("that adds a line no node owned"):
        with it("should answer none"):
            added = _RENAMED + "## (S) Shopper --> Cancel Order\n"
            expect(NodeLineEdits(_BEFORE, added, _LINES).applied_to(_FILE)).to(equal(None))

    with context("whose node the file no longer holds at the line the graph gives it"):
        with it("should answer none"):
            expect(NodeLineEdits(_BEFORE, _RENAMED, {**_LINES, "st-bbbbbb": 2}).applied_to(_FILE)).to(equal(None))

    with context("that changes a line carrying no identity"):
        with it("should answer none"):
            before, after = _BEFORE + "Words a person wrote.\n", _BEFORE + "Other words.\n"
            expect(NodeLineEdits(before, after, _LINES).applied_to(_FILE + "Words a person wrote.\n")).to(equal(None))
