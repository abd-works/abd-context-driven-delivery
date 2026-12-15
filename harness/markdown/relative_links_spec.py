"""The relative links of a markdown document whose folder, or a folder it links into, is moved."""
from expects import equal, expect
from mamba import context, description, it

from harness.markdown.relative_links import relative_links_moved

# A document of notes/week linking the folder beside it, its own anchor, an address and a file above.
_TEXT = "[plan](../plans/plan.md#goal) [here](#top) [site](https://example.com/plans/plan.md) [index](../index.md)\n"


with description("the relative links of a markdown document"):
    with context("moved to a folder a level deeper"):
        with it("should lead each to the file it led to, and leave anchors and addresses as they are"):
            moved, _rewritten = relative_links_moved(_TEXT, "notes/week", "notes/past/week", "notes/week", "notes/past/week")
            expect(moved).to(equal("[plan](../../plans/plan.md#goal) [here](#top) [site](https://example.com/plans/plan.md) [index](../../index.md)\n"))

    with context("staying where it is while a folder it links into is moved"):
        with it("should lead there, and answer each target it rewrote"):
            moved, rewritten = relative_links_moved(_TEXT, "notes/week", "notes/week", "notes/plans", "notes/old/plans")
            expect((moved.split(" ")[0], rewritten)).to(equal(("[plan](../old/plans/plan.md#goal)", {"../plans/plan.md": "../old/plans/plan.md"})))

    with context("moved with a file beside it that it links to"):
        with it("should keep the link as a person wrote it"):
            moved, rewritten = relative_links_moved("[plan](./plan.md)\n", "notes/week", "past/week", "notes/week", "past/week")
            expect((moved, rewritten)).to(equal(("[plan](./plan.md)\n", {})))
