"""Spike (card 7b3f260fdab3): read what an overlay's folder holds, in the terms of the CDD overlay's own schema
(cdd_overlay/practices/clean_engineering/model/schema.yaml): its files, its document's sections, each practice
overlay's node types with their fields, where: lines, rules and comments, and its rules. Thrown away with the spike;
what it shows the schema reader misses is in the card's report."""

from __future__ import annotations

import re
from pathlib import Path

from harness.guidance.schema import Schema

_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*$")
_RULE_BULLET = re.compile(r"^- \*\*`([a-z0-9-]+)`\*\*\s*[—-]\s*(.*)$")
_TYPE_HEADER = re.compile(r"^([A-Za-z]\w*):\s*$")
_RULE_CLASS = re.compile(r"^class (\w+)\(PracticeGraphRule\):\s*$")
_SLUG = re.compile(r'^\s+slug = "([^"]+)"')
_NODE_TYPES = re.compile(r"^\s+node_types = \(([^)]*)\)")


class OverlayExtraction:
    """What one overlay folder holds, as plain data a rebuild is fed from and a comparison reads."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    @classmethod
    def of(cls, folder: Path) -> dict:
        return cls(Path(folder)).as_data()

    def as_data(self) -> dict:
        document = self.folder / f"{self.folder.name}.md"
        text = document.read_text(encoding="utf-8") if document.is_file() else ""
        return {
            "name": self.folder.name,
            "files": self.files(),
            "sections": self.sections(text),
            "rules": self.document_rules(text),
            "practices": self.practices(),
            "rule_classes": self.rule_classes(),
        }

    def files(self) -> list[str]:
        return sorted(path.relative_to(self.folder).as_posix() for path in self.folder.rglob("*") if path.is_file() and "__pycache__" not in path.parts)

    def sections(self, text: str) -> list[dict]:
        """Each heading outside a code fence, with the text under it up to the next heading."""
        sections: list[dict] = []
        fenced = False
        for line in text.splitlines():
            fenced = fenced != line.startswith("```")
            heading = None if fenced or line.startswith("```") else _HEADING.match(line)
            if heading:
                sections.append({"level": len(heading.group(1)), "heading": heading.group(2), "text": ""})
            elif sections:
                sections[-1]["text"] += line + "\n"
        for section in sections:
            section["text"] = section["text"].strip("\n")
        return sections

    def document_rules(self, text: str) -> list[dict]:
        """Each rule bullet under ## Shared rules, with the ### heading it is grouped under."""
        rules: list[dict] = []
        shared, group = False, ""
        for line in text.splitlines():
            heading = _HEADING.match(line)
            if heading and len(heading.group(1)) == 2:
                shared = heading.group(2) == "Shared rules"
            elif heading and shared:
                group = heading.group(2)
            bullet = _RULE_BULLET.match(line) if shared else None
            if bullet:
                rules.append({"slug": bullet.group(1), "text": bullet.group(2), "group": group})
        return rules

    def practices(self) -> dict:
        found: dict = {}
        for schema_file in sorted(self.folder.glob("practices/*/model/schema.yaml")):
            practice = schema_file.parents[1].name
            text = schema_file.read_text(encoding="utf-8")
            found[practice] = {"header": self._header(text), "types": self._types(Schema(text), self._blocks(text))}
        return found

    def _header(self, text: str) -> list[str]:
        lines = []
        for line in text.splitlines():
            if not line.startswith("#"):
                break
            lines.append(line)
        return lines

    def _blocks(self, text: str) -> dict[str, dict[str, list[str]]]:
        """What the schema reader keeps nowhere: each type's where: lines (continuations joined) and its comment lines."""
        blocks: dict[str, dict[str, list[str]]] = {}
        current, in_where = "", False
        for line in text.splitlines():
            header = _TYPE_HEADER.match(line)
            if header:
                current, in_where = header.group(1), False
                blocks[current] = {"constraints": [], "comments": []}
                continue
            if not current or not line.strip():
                continue
            stripped = line.strip()
            if stripped.startswith("#"):
                blocks[current]["comments"].append(stripped.lstrip("# ").rstrip())
            elif stripped in ("where:", "rules:"):
                in_where = stripped == "where:"
            elif in_where and stripped.startswith("- "):
                blocks[current]["constraints"].append(stripped[2:])
            elif in_where and len(line) - len(line.lstrip()) > 4 and blocks[current]["constraints"]:
                blocks[current]["constraints"][-1] += " " + stripped
            elif not line.startswith("    "):
                in_where = False
        return blocks

    def _types(self, schema: Schema, blocks: dict) -> dict:
        types: dict = {}
        for key, kind in schema.types.items():
            cardinality = {relationship.name: relationship.cardinality for relationship in kind.relationships}
            fields = []
            for name, value in kind.fields:
                counted = f"{value} [{cardinality[name]}]" if cardinality.get(name) else value
                fields.append({"name": name, "value": counted, "optional": name in kind.optional, "meaning": kind.meanings.get(name, "")})
            types[key] = {"fields": fields, "rules": list(kind.rules), **blocks.get(key, {"constraints": [], "comments": []})}
        return types

    def rule_classes(self) -> list[dict]:
        found: list[dict] = []
        for path in sorted(self.folder.glob("practices/*/rules/*.py")) + sorted(self.folder.glob("rules/*.py")):
            if path.name.endswith("_spec.py"):
                continue
            for line in path.read_text(encoding="utf-8").splitlines():
                cls, slug, node_types = _RULE_CLASS.match(line), _SLUG.match(line), _NODE_TYPES.match(line)
                if cls:
                    found.append({"class": cls.group(1), "file": path.relative_to(self.folder).as_posix(), "slug": "", "node_types": []})
                elif slug and found and not found[-1]["slug"]:
                    found[-1]["slug"] = slug.group(1)
                elif node_types and found:
                    found[-1]["node_types"] = re.findall(r'"(\w+)"', node_types.group(1))
        return found
