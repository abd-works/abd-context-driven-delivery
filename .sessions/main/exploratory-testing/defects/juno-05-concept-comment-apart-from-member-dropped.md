# juno-05 (question): A `concept:` comment set apart from its member by a blank line is dropped silently, and the rest of the class's grouping goes with it

- **Charter:** 3. **Tester:** Juno.
- **Story:** Check A Class's Members Are Gathered By Concept; no scenario covers code whose concept comment stands apart from the member.
- **Module and class:** `cdd_guidance/practices/clean_engineering/model/concepts.py`, `concept_above` (stops at the first line that is not a comment, decorator or doc comment, so a blank line ends the search).
- **Severity:** question (wrong result if code is meant to keep every concept a person wrote).

## Steps

```python
class Parcel:
    """A parcel."""

    def __init__(self, id: str) -> None:
        self.id = id

    def name(self) -> str:
        return ""

    # concept: Weighing

    def weigh(self) -> int:
        return 0

    # concept: Labelling
    def print_label(self) -> str:
        return ""
```

Read it with `PythonCleanEngineeringModel().parse(code)`, then `CleanEngineering(fidelity="model").render("markdown", code, source="python")` (`C:\dev\_et\release-2\juno\work\codeedges.py`, case C4).

## Expected (question)

Either Weighing groups `weigh` (a blank line under a heading comment is ordinary Python layout), or the reader reports a concept comment that names no member, as the markdown card does ("Concept ... groups no member").

## Actual

- Read: only `Labelling` (groups `print_label`); `weigh` serves no concept; the `# concept: Weighing` line is in no node.
- Because the class now has one concept, the markdown is written with no concept lines at all (`----`, `name`, `weigh`, `print_label`), so Labelling is lost too.
- Validate sees nothing: the graph has no Weighing concept to report, and a single Labelling concept is only written in code.

## Tier that should catch it

Unit: `concepts.py` `concept_above` has no example with a blank line between the comment and the member.
