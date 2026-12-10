from mamba import description, context, it
from expects import equal, expect

from cdd_guidance.practices.bdd.model.realization import RealizationBlocks, RealizationSpec

DOCUMENT = """# BDD Realization — change log

Fidelity: realization

## behavior driven development:

<!-- spec: harness/graph/change_log_spec.py -->

### the change log a graph keeps its edits in

#### that an edit is appended

```
-> ChangeLog.append(change)
it should give the change the next position
```
"""


# Two describes whose contexts and observations write the same names, so only where each is read places it.
_SAME_NAMES = """# BDD Realization — twice

## behavior driven development:

### a cart

#### that holds a book

```
it should hold a book
```

### a basket

#### that holds a book

```
it should hold a book
```
"""


# A realization whose `it` is written on its own line, outside any fence.
_LOOSE_IT = """# BDD Realization — loose

## behavior driven development:

### a cart

it should start empty
"""


with description("the spec a BDD realization document holds"):
    with context("with a title and a describe tree in headings"):
        with it("should name the spec as its title writes it"):
            expect(RealizationSpec(DOCUMENT).spec.name).to(equal("change log"))

        with it("should place the spec at its title's line"):
            expect(RealizationSpec(DOCUMENT).title_line).to(equal(1))

        with it("should read the spec comment as no describe"):
            expect([item.name for item in RealizationSpec(DOCUMENT).spec.descriptions]).to(equal(["the change log a graph keeps its edits in"]))

        with it("should place each describe at the heading that writes it"):
            description_ = RealizationSpec(DOCUMENT).spec.descriptions[0]
            expect((description_.line, description_.contexts[0].line)).to(equal((9, 11)))

        with it("should place each observation at the line in its fence that writes it"):
            observation = RealizationSpec(DOCUMENT).spec.descriptions[0].contexts[0].observations[0]
            expect((observation.line, observation.end_line)).to(equal((15, 15)))

        with it("should place each node at the line that writes it, though an earlier line writes the same name"):
            twice = RealizationSpec(_SAME_NAMES).spec.descriptions
            placed = [(each.line, each.contexts[0].line, each.contexts[0].observations[0].line) for each in twice]
            expect(placed).to(equal([(5, 7, 10), (13, 15, 18)]))

        with it("should place an it written outside a fence at its line"):
            loose = RealizationSpec(_LOOSE_IT).spec.descriptions[0]
            expect((loose.observations[0].name, loose.observations[0].line)).to(equal(("should start empty", 7)))

        with it("should end a context at the fence that closes its last it, not at the next heading"):
            twice = RealizationSpec(_SAME_NAMES).spec.descriptions[0]
            expect(twice.contexts[0].end_line).to(equal(11))

        with it("should end a describe at the last line of what it holds, its fences closed"):
            expect(RealizationSpec(DOCUMENT).spec.descriptions[0].end_line).to(equal(16))

    with context("with no title"):
        with it("should leave the spec unnamed, at the first line"):
            untitled = RealizationSpec(DOCUMENT.split("\n", 1)[1])
            expect((untitled.spec.name, untitled.title_line)).to(equal(("", 1)))

with description("a block of a BDD realization document read standing alone"):
    with context("that is a context under its heading"):
        with it("should read the block at its lines counted from its heading"):
            lines = DOCUMENT.splitlines()[10:16]
            block = RealizationBlocks().block_read(lines)
            expect((block.name, block.line, block.end_line, block.observations[0].line)).to(equal(("that an edit is appended", 1, 6, 5)))

        with it("should render the block at the level it was read at, as a render of the whole document writes it"):
            lines = DOCUMENT.splitlines()[10:16]
            block = RealizationBlocks().block_read(lines)
            expect(block.read_in.block_rendered(block)).to(equal(lines))

        with it("should render an it added to it in a fence of its own"):
            lines = DOCUMENT.splitlines()[10:16]
            block = RealizationBlocks().block_read(lines)
            block.add_child("it", "should flush the change")
            expect(block.read_in.block_rendered(block)[len(lines):]).to(equal(["", "```", "it should flush the change", "```"]))

    with context("that is a context read at the line of its file its heading is on"):
        with it("should place the block and what it holds at their lines of the file"):
            block = RealizationBlocks().block_read(DOCUMENT.splitlines()[10:16], 11)
            expect((block.line, block.end_line, block.observations[0].line)).to(equal((11, 16, 15)))

    with context("that is an it read at the line of its file it is on"):
        with it("should place it at that line"):
            observation = RealizationBlocks().block_read(["it should give the change the next position"], 15)
            expect((observation.line, observation.end_line)).to(equal((15, 15)))

    with context("that is an it in a fence"):
        with it("should read and render it as its own line"):
            observation = RealizationBlocks().block_read(["it should give the change the next position"])
            observation.name = "should number the change"
            expect(observation.read_in.block_rendered(observation)).to(equal(["it should number the change"]))

    with context("that is the whole spec from its title"):
        with it("should render the spec under its title"):
            spec = RealizationBlocks().spec_read(DOCUMENT.splitlines())
            spec.name = "graph change log"
            expect(spec.read_in.block_rendered(spec)[0]).to(equal("# BDD Realization — graph change log"))
