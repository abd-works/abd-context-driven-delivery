from mamba import description, context, it
from expects import equal, expect

from cdd_guidance.practices.bdd.model.realization import RealizationSpec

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

        with it("should end a describe at the last line of what it holds"):
            expect(RealizationSpec(DOCUMENT).spec.descriptions[0].end_line).to(equal(15))

    with context("with no title"):
        with it("should leave the spec unnamed, at the first line"):
            untitled = RealizationSpec(DOCUMENT.split("\n", 1)[1])
            expect((untitled.spec.name, untitled.title_line)).to(equal(("", 1)))
