"""Spike (card 7b3f260fdab3): compare a rebuilt overlay's extraction with the real one's, as matched, missing,
different and extra, for its files, document sections, schema node types, rule classes, document rules and templates.

    python -m cdd_guidance.patterns.cdd_overlay.spike.comparison <real folder> <rebuilt folder>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from cdd_guidance.patterns.cdd_overlay.spike.extraction import OverlayExtraction


def _empty() -> dict:
    return {"matched": [], "missing": [], "different": [], "extra": []}


class OverlayComparison:
    def __init__(self, real: dict, rebuilt: dict) -> None:
        self.real = real
        self.rebuilt = rebuilt

    def table(self) -> dict:
        return {
            "files": self._keyed({name: name for name in self.real["files"]}, {name: name for name in self.rebuilt["files"]}, lambda a, b: []),
            "templates": self._keyed(self._templates(self.real), self._templates(self.rebuilt), lambda a, b: []),
            "sections": self._keyed(self._sections(self.real), self._sections(self.rebuilt), self._section_differs),
            "schema types": self._keyed(self._types(self.real), self._types(self.rebuilt), self._type_differs),
            "rule classes": self._keyed(self._by_slug(self.real["rule_classes"]), self._by_slug(self.rebuilt["rule_classes"]), self._rule_differs),
            "document rules": self._keyed(self._by_slug(self.real["rules"]), self._by_slug(self.rebuilt["rules"]), self._doc_rule_differs),
        }

    def _keyed(self, real: dict, rebuilt: dict, differs) -> dict:
        table = _empty()
        for key, held in real.items():
            if key not in rebuilt:
                table["missing"].append(key)
                continue
            what = differs(held, rebuilt[key])
            table["different" if what else "matched"].append(f"{key}: {', '.join(what)}" if what else key)
        table["extra"] = [key for key in rebuilt if key not in real]
        return table

    def _templates(self, extraction: dict) -> dict:
        return {name: name for name in extraction["files"] if name.startswith("templates/")}

    def _sections(self, extraction: dict) -> dict:
        return {f"{'#' * section['level']} {section['heading']}": section for section in extraction["sections"]}

    def _section_differs(self, real: dict, rebuilt: dict) -> list[str]:
        return ["text"] if real["text"].strip() != rebuilt["text"].strip() else []

    def _types(self, extraction: dict) -> dict:
        return {f"{practice}/{key}": kind for practice, held in extraction["practices"].items() for key, kind in held["types"].items()}

    def _type_differs(self, real: dict, rebuilt: dict) -> list[str]:
        what: list[str] = []
        real_fields = [tuple(sorted(field.items())) for field in real["fields"]]
        rebuilt_fields = [tuple(sorted(field.items())) for field in rebuilt["fields"]]
        if sorted(real_fields) != sorted(rebuilt_fields):
            what.append("fields")
        elif real_fields != rebuilt_fields:
            what.append("field order")
        what += [part for part in ("constraints", "rules", "comments") if real[part] != rebuilt[part]]
        return what

    def _by_slug(self, rules: list[dict]) -> dict:
        return {rule["slug"]: rule for rule in rules}

    def _rule_differs(self, real: dict, rebuilt: dict) -> list[str]:
        return [part for part in ("class", "file", "node_types") if real[part] != rebuilt[part]]

    def _doc_rule_differs(self, real: dict, rebuilt: dict) -> list[str]:
        return [part for part in ("text", "group") if real[part] != rebuilt[part]]


def main(real: str, rebuilt: str) -> None:
    table = OverlayComparison(OverlayExtraction.of(Path(real)), OverlayExtraction.of(Path(rebuilt))).table()
    out = Path(rebuilt).parent / "comparison.json"
    out.write_text(json.dumps(table, indent=1), encoding="utf-8")
    for part, held in table.items():
        print(f"{part}: " + ", ".join(f"{kind} {len(items)}" for kind, items in held.items()))


if __name__ == "__main__":
    main(*sys.argv[1:3])
