"""A node's lines written again from what its format's adapter renders of it before an edit and after it (RenderedOver):
only the lines the edit changed are written, each over the line of the file that writes it, so a person's own words
for every other line stay."""

from expects import be_none, equal, expect
from mamba import before, context, description, it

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

    with context("that an edit changes a line the file writes nowhere"):
        with before.all:
            self.patched = _written([line.replace("------", "======") for line in BEFORE])

        with it("should write nothing"):
            expect(self.patched).to(be_none)
