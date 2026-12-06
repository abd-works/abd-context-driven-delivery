# juno-04: A member under an empty `//` line, between two groups, ends up in a different place in every format

- **Charter:** 3 (members that fit no concept: "between two groups"). **Tester:** Juno.
- **Story:** Check A Class's Members Are Gathered By Concept; no scenario covers a member a person sets apart between two groups.
- **Module and class:** `markdown/class_card.py` `_read_sections` (an empty `//` makes a concept named `""` through `OoadClass.concept_named`); `concepts.py` `ConceptComments` / `concept_in` / `carried` (code writes `# concept: ` and reads the empty name as "no name", so the member carries the concept above it); `json/json_class_model.py` (writes it as no concept).
- **Severity:** wrong result (one card, five different answers; two formats crash).

## Steps

`C:\dev\_et\release-2\juno\work\model\m2-model.md`:

```
### **Route** <<Entity>>

- **Stops.** The Route visits stops.
- **Timing.** The Route takes time.

+ Route(van: str)
------

// Stops
+ stops: list[str]
+ add_stop(stop: str): None

//
+ driver: str

// Timing
+ minutes: int
```

Render it markdown -> X -> markdown for X in markdown, drawio, whiteboard, json, python, typescript (`C:\dev\_et\release-2\juno\work\mdedges.py`, case M2), and validate it (`validate.py model/m2-model.md`).

## Expected

One answer everywhere. Either an empty `//` ends the group above, so `driver` serves no concept (and is written with the class's identity, first), or it is refused / reported as a concept with no name. Guidance (model) names each concept "as its bullet names the responsibility"; a concept with no name is no responsibility.

## Actual

| Where | `driver` ends up |
|---|---|
| markdown read / graph | concept named `''` (empty), alone |
| markdown -> markdown | kept under the bare `//` |
| draw.io, whiteboard -> markdown | render fails: `AttributeError: 'Concept' object has no attribute 'release'` (juno-01) |
| JSON -> markdown | no concept, moved to the top of the card before `// Stops` |
| Python, TypeScript -> markdown | under `// Stops`, between `stops` and `add_stop` (the code writes `# concept: ` and the reader carries Stops over it) |
| validate | only a judge candidate: "Concept '' of 'Route' is named by none of its class's responsibilities" - no error for a concept without a name |

## Tier that should catch it

Unit: `concepts.py` has no spec for an empty concept name, and `class_model_trip_spec.py` has no member outside every group except before the first concept.
