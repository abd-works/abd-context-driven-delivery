"""A node's lines written again from what its format's adapter renders of it before an edit and after it (RenderedOver):
only the lines the edit changed are written, each over the line of the file that writes it, so a person's own words
for every other line stay."""

from expects import be_below, be_none, equal, expect
from mamba import before, context, description, it

import time

from harness.graph.rendered_over import RenderedOver

# A class card as a person wrote it: a description with a link the adapter's render spells otherwise.
HELD = ["## ChangeLog", "", "The record, see [ChangeLog](#changelog).", "", "+ last_position: int", "----", "+ append(change: NodeChange): NodeChange", ""]
# The same card as the adapter renders it from the model.
BEFORE = ["## ChangeLog", "", "The record.", "", "------", "+ last_position: int", "----", "+ append(change: NodeChange): NodeChange", ""]


def _written(after: list[str]) -> list[str] | None:
    """HELD with each change RenderedOver finds from BEFORE to after written over its lines, as a node's lines write it."""
    changes = RenderedOver(BEFORE, HELD).changes(after)
    if changes is None:
        return None
    lines = list(HELD)
    for start, end, written in changes:
        lines[start:end] = written
    return lines


with description("a node's lines written again from its adapter's render"):
    with context("that an edit changes one line the file writes as the render does"):
        with before.all:
            after = [line.replace("+ append(", "+ add(") for line in BEFORE]
            self.patched = _written(after)

        with it("should write the changed line over the file's line and keep every other line as the person wrote it"):
            expect(self.patched).to(equal([line.replace("+ append(", "+ add(") for line in HELD]))

    with context("that an edit takes a line out"):
        with before.all:
            self.patched = _written([line for line in BEFORE if line != "+ last_position: int"])

        with it("should take the line out of the file alone"):
            expect(self.patched).to(equal([line for line in HELD if line != "+ last_position: int"]))

    with context("that an edit takes out a stretch holding a line the file never wrote"):
        with before.all:
            self.patched = _written([line for line in BEFORE if line not in ("------", "+ last_position: int")])

        with it("should take out of the file the lines it writes of that stretch, every other line as it was"):
            expect(self.patched).to(equal([line for line in HELD if line != "+ last_position: int"]))

    with context("that an edit writes over a stretch holding a line the file never wrote"):
        with before.all:
            self.patched = _written([*BEFORE[:4], "+ first_position: int", *BEFORE[6:]])

        with it("should write the stretch over the lines the file writes of it, every other line as it was"):
            expect(self.patched).to(equal([*HELD[:4], "+ first_position: int", *HELD[5:]]))

    with context("that an edit takes out only a line the file never wrote"):
        with before.all:
            self.patched = _written([line for line in BEFORE if line != "------"])

        with it("should leave the file as it was"):
            expect(self.patched).to(equal(HELD))

    with context("that an edit puts a line in above a line the file writes"):
        with before.all:
            after = BEFORE[:5] + ["+ first_position: int"] + BEFORE[5:]
            self.patched = _written(after)

        with it("should put the line in before that line of the file"):
            expect(self.patched).to(equal(HELD[:4] + ["+ first_position: int"] + HELD[4:]))

    # A card the file ends on its description, which the render follows with blank lines the file never wrote.
    with context("that an edit puts lines in after blank lines the file never wrote, at the end of the node"):
        with before.all:
            held = ["## NodeChange", "", "One edit to the model."]
            rendered = [*held, "", ""]
            changes = RenderedOver(rendered, held).changes([*held, "", "------", "+ position: int", "----", ""])
            self.patched = None if changes is None else [line for start, end, written in changes for line in [*held[:start], *written, *held[end:]]]

        with it("should put the lines in after the node's last line the file writes, with the blank line the render puts between"):
            expect(self.patched).to(equal(["## NodeChange", "", "One edit to the model.", "", "------", "+ position: int", "----"]))

    with context("that an edit changes a line the file writes nowhere"):
        with before.all:
            self.patched = _written([line.replace("------", "======") for line in BEFORE])

        with it("should write nothing"):
            expect(self.patched).to(be_none)


# A describe's lines as a person wrote them and as the adapter renders them: two blocks parted by a blank line.
BLOCKS = ["with description('the log'):", "    with context('that is empty'):", "        pass", "", "    with context('that is full'):", "        pass"]


def _moved_in_file(held: list[str]) -> list[str]:
    """held, the two blocks as a person wrote them, with the second moved before the first as the file holds them."""
    after = [BLOCKS[0], *BLOCKS[4:6], "", *BLOCKS[1:3]]
    rendered = RenderedOver(BLOCKS, held)
    moved = rendered.moved(after)
    once_moved = rendered.once_moved(moved, rendered.in_file(moved))
    lines = once_moved.held
    for start, end, written in once_moved.changes(after):
        lines[start:end] = written
    return lines


with description("a node's lines rendered with one stretch of them moved"):
    with context("that moves a block before another, the blank line between them written apart"):
        with before.all:
            self.after = [BLOCKS[0], *BLOCKS[4:6], "", *BLOCKS[1:3]]
            self.rendered = RenderedOver(BLOCKS, BLOCKS)
            self.moved = self.rendered.moved(self.after)

        with it("should find the block moved, without its blank line"):
            expect(self.moved).to(equal((4, 6, 1)))

        with it("should give the lines as the move alone writes them"):
            expect(self.rendered.moved_before(self.moved)).to(equal([BLOCKS[0], *BLOCKS[4:6], *BLOCKS[1:4]]))

    with context("that a person wrote otherwise among the lines it moves"):
        with it("should move the person's own lines"):
            held = [*BLOCKS[:5], "        pass  # nothing is left out"]
            expect(_moved_in_file(held)).to(equal([held[0], *held[4:6], "", *held[1:3]]))

    with context("that holds a line of the person's the render never writes"):
        with it("should move that line with the lines around it"):
            held = [*BLOCKS[:5], "        # a full log", *BLOCKS[5:], "        # and no more"]
            expect(_moved_in_file(held)).to(equal([held[0], *held[4:8], "", *held[1:3]]))

    with context("that a person wrote otherwise among the lines it passes"):
        with it("should leave the lines it passes as the person wrote them"):
            held = [BLOCKS[0], "    with context('that holds nothing'):", *BLOCKS[2:]]
            expect(_moved_in_file(held)).to(equal([held[0], *held[4:6], "", *held[1:3]]))

    with context("that moves past a line changed in the same edit"):
        with it("should put the person's own lines in, never the render's words for them"):
            rendered = ["# Shop", "", "## Order", "", "------", "+ total: Money", "", "## Payment", "", "======", ""]
            held = [*rendered[:9], "+ amount: int", ""]
            lines = list(held)
            for start, end, written in RenderedOver(rendered, held).changes(["# Shop", "", *rendered[7:], "## Order", "", "------", "+ sum: Money", ""]):
                lines[start:end] = written
            expect(lines).to(equal(["# Shop", "", "## Payment", "", "+ amount: int", "", "## Order", "", "------", "+ sum: Money", ""]))

    with context("that changes a line besides"):
        with it("should find no move"):
            expect(RenderedOver(BLOCKS, BLOCKS).moved([BLOCKS[0], *BLOCKS[4:6], "", BLOCKS[1], "        return"])).to(be_none)


# Issue #205: graph.batch held the cdd server's interpreter for 60 s comparing a node's whole render with its file's
# lines, line by line against every other line, three times for one edit, on a node thousands of lines long.
_STORIES = [line for number in range(700) for line in (f"### Story {number}", "", "As a person I want things.", "", "- [ ] step", "- [ ] step", "")]
# The longest an edit of one line of such a node may take to be found, well inside a node edit's second.
_EDIT_FOUND_SECONDS = 0.05


def _seconds_to_find(after: list[str]) -> float:
    """How long finding the move and the changes from _STORIES to after takes, on a file a person worded otherwise near
    its top."""
    held = list(_STORIES)
    held[2] = "As a person I want things, in my own words."
    started = time.perf_counter()
    rendered = RenderedOver(_STORIES, held)
    rendered.moved(after)
    rendered.changes(after)
    return time.perf_counter() - started


with description("a node's lines thousands long written again from its adapter's render"):
    with context("that an edit changes one line near the end"):
        with before.all:
            self.after = list(_STORIES)
            self.after[-3] = "- [ ] another step"

        with it("should find the change written over the file's own line"):
            held = list(_STORIES)
            held[2] = "As a person I want things, in my own words."
            expect(RenderedOver(_STORIES, held).changes(self.after)).to(equal([(len(_STORIES) - 3, len(_STORIES) - 2, ["- [ ] another step"])]))

        with it("should find it within the time a node edit has for it"):
            expect(_seconds_to_find(self.after)).to(be_below(_EDIT_FOUND_SECONDS))
