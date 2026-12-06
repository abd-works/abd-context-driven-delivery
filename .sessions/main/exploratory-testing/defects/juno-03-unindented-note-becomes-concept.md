# juno-03: A note written at the start of a line on a card with no concepts turns into a concept, and code, JSON and the graph regroup the class around it

- **Charter:** 3 (concept groups survive every format; the person's case "a model with no concepts at all"). **Tester:** Juno.
- **Story:** Check A Class's Members Are Gathered By Concept; no scenario covers a card written before grouping existed whose `//` notes are not indented.
- **Module and class:** `cdd_guidance/practices/clean_engineering/model/markdown/class_card.py`, `_names_a_concept` (any line starting `//` at column 0) and `ClassCard.read_into` (one such line switches the whole card to `_read_sections`).
- **Severity:** wrong result (the class's members are regrouped and its notes lost from their members on every code and JSON render; the graph holds invented concepts).

## Steps

`C:\dev\_et\release-2\juno\work\model\legacy-notes-model.md`, a card a person wrote before concepts, notes under the member but not set in with a tab:

```
### **Payment** <<Entity>>

- **Authorising.** The Payment authorises itself.

+ Payment(amount: int)
------
+ amount: int
// in cents
+ authorised: bool
----
+ authorise(): bool
// an amount of zero is refused
+ refund(): None
```

1. `MarkdownCleanEngineeringModel().parse(md)` and look at Payment's concepts.
2. `CleanEngineering(fidelity="model").render("python", md, source="markdown")`, then back to markdown (same for `typescript`, `json`).
3. Validate with `gather-members-by-concept` (`C:\dev\_et\release-2\juno\work\validate.py model/legacy-notes-model.md`).

## Expected

Payment has no concepts; `// in cents` stays a note on `amount`, `// an amount of zero is refused` a note on `authorise`, and the `----` between properties and operations stays. Guidance (model): "The members a class writes before its first concept are its identity"; the class card's own notes are "set in under the member above it", and a class written before grouping existed should read as it did.

## Actual

- Read: concepts `in cents` (groups `authorised`, `authorise`) and `an amount of zero is refused` (groups `refund`); neither note is on its member any more.
- Python / TypeScript / JSON back to markdown:

```
+ amount: int

// in cents
+ authorised: bool
+ authorise(): bool

// an amount of zero is refused
+ refund(): None
```

  The `----` is gone, `authorise()` moved under the "in cents" heading, and the generated code carries `# concept: in cents` above `authorised` and `authorise`.
- Validate: the class passes; each invented concept is only listed as a judge candidate ("named by none of its class's responsibilities").
- Markdown, draw.io and whiteboard trips keep the text only because they carry the markdown document along.

## Tier that should catch it

Unit: `class_card` and `class_model_trip_spec.py` specs only use tab-set notes; no spec reads a pre-concept card with a column-0 `//` line.
