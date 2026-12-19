"""Spike (card 7b3f260fdab3): a rebuilt overlay compared with the real one, part by part."""

from expects import equal, expect
from mamba import before, description, it

from cdd_guidance.patterns.cdd_overlay.spike.comparison import OverlayComparison


def _type(fields, constraints=(), rules=(), comments=()):
    return {"fields": [{"name": name, "value": value, "optional": False, "meaning": ""} for name, value in fields],
            "constraints": list(constraints), "rules": list(rules), "comments": list(comments)}


_REAL = {
    "files": ["demo.md", "demo.py"],
    "sections": [{"level": 2, "heading": "Overview", "text": "Demo."}, {"level": 3, "heading": "Example", "text": ""}],
    "rules": [{"slug": "one", "text": "", "group": "A"}],
    "practices": {"ce": {"header": [], "types": {
        "a": _type([("name", "string"), ("b", "bee [1]")], ["x"], ["one"], ["seen"]),
        "c": _type([("name", "string")]),
    }}},
    "rule_classes": [{"class": "One", "file": "practices/ce/rules/one.py", "slug": "one", "node_types": ["A"]}],
}
_REBUILT = {
    "files": ["demo.md", "extra.py"],
    "sections": [{"level": 2, "heading": "Overview", "text": ""}],
    "rules": [],
    "practices": {"ce": {"header": [], "types": {"a": _type([("b", "bee [1]"), ("name", "string")], ["x"], ["one"])}}},
    "rule_classes": [{"class": "One", "file": "practices/ce/rules/rules.py", "slug": "one", "node_types": ["A"]}],
}

with description("a rebuilt overlay compared with the real one"):
    with before.all:
        self.table = OverlayComparison(_REAL, _REBUILT).table()

    with it("should name files matched, missing and extra"):
        expect(self.table["files"]).to(equal({"matched": ["demo.md"], "missing": ["demo.py"], "different": [], "extra": ["extra.py"]}))

    with it("should call a section whose text differs different, and one not rebuilt missing"):
        expect(self.table["sections"]).to(equal({"matched": [], "missing": ["### Example"], "different": ["## Overview: text"], "extra": []}))

    with it("should say what differs in a node type"):
        expect(self.table["schema types"]["different"]).to(equal(["ce/a: field order, comments"]))

    with it("should call a node type not rebuilt missing"):
        expect(self.table["schema types"]["missing"]).to(equal(["ce/c"]))

    with it("should call a rule class written to another file different"):
        expect(self.table["rule classes"]["different"]).to(equal(["one: file"]))

    with it("should call a document rule not written missing"):
        expect(self.table["document rules"]["missing"]).to(equal(["one"]))
