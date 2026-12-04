"""Each practice's ``model/schema.yaml`` is the shape of its model: a field that holds a value (a string, a number, a
boolean) is named as the model and the knowledge graph name it, in snake_case, and a node is named by the identity it
carries in every format, never by a dot path of its names. A relationship to another node keeps the graph's edge kind
(``shownOn``, ``invokes``), which is the graph's own name for it."""

from pathlib import Path

from expects import be_empty, equal, expect
from mamba import description, it

from harness.guidance.schema import VALUE_TYPES, Schema

PRACTICES = Path(__file__).resolve().parent
SCHEMAS = {name: Schema(path.read_text(encoding="utf-8")) for name, path in (
    (practice, PRACTICES / practice / "model" / "schema.yaml") for practice in ("stories", "ux", "bdd"))}


def _value_fields(schema: Schema) -> list[tuple[str, str]]:
    """Each field of each type that holds a value rather than naming another type, with its type."""
    return [(key, name) for key, kind in schema.types.items() for name, value in kind.fields
            if value and set(value.strip("[]").replace("|", " ").split()) <= VALUE_TYPES]


with description("the schemas of the Stories, UX and BDD practices"):
    with it("should name every value a node holds as the model does, in snake_case"):
        camel = [(practice, key, name) for practice, schema in SCHEMAS.items() for key, name in _value_fields(schema)
                 if name != name.lower()]
        expect(camel).to(be_empty)

    with it("should name no node by a dot path"):
        dotted = [(practice, key) for practice, schema in SCHEMAS.items() for key, kind in schema.types.items()
                  if kind.field("id") == "dotPath"]
        expect(dotted).to(be_empty)

    with it("should give each node its name and order under the model's names"):
        old = [(practice, key, name) for practice, schema in SCHEMAS.items() for key, kind in schema.types.items()
               for name, _value in kind.fields if name == "order" or (name == "text" and (practice, key) != ("stories", "step"))]
        expect(old).to(be_empty)

    with it("should hold a story's backgrounds as a list, as the model does"):
        expect(SCHEMAS["stories"].types["story"].field("background")).to(equal("[background]"))
