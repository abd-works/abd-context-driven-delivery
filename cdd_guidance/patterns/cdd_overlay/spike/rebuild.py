"""Spike (card 7b3f260fdab3): rebuild an overlay from its extraction, calling only the node tools the CDD overlay's
schema gives (SchemaNodeTools, run by PatternNode). What no tool can write is recorded, not written by hand.

    python -m cdd_guidance.patterns.cdd_overlay.spike.rebuild <extraction.json> <scratch folder>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from cdd_guidance.patterns.cdd_overlay.spike.pattern_node import PatternNode, RefusedBySchema
from cdd_guidance.patterns.cdd_overlay.spike.patterned_files import pascal

_TYPE_LINES = {"is", "refines"}


class OverlayRebuild:
    """One overlay written again from what its extraction holds."""

    def __init__(self, root: Path, extraction: dict) -> None:
        self.root = Path(root)
        self.extraction = extraction
        self.nodes = PatternNode.for_cdd_overlay(self.root)
        self.calls: list[str] = []
        self.unwritten: list[str] = []

    def run(self) -> None:
        name = self.extraction["name"]
        self.overlay = self.nodes.create_root("cddOverlay", name)
        self._call("cdd-overlay.new_cdd_overlay_document", self.overlay)
        if f"{name}.py" in self.extraction["files"]:
            self._call("cdd-overlay.new_cdd_overlay_pattern_class", self.overlay, name=pascal(name))
        if "graph_overlay.py" in self.extraction["files"]:
            self._call("cdd-overlay.new_cdd_overlay_reading", self.overlay, name=f"{pascal(name)}Overlay")
        for practice, held in self.extraction["practices"].items():
            self._practice(practice, held)
        self._document()

    def _practice(self, practice: str, held: dict) -> None:
        node = self._call("cdd-overlay.new_cdd_practice_overlay", self.overlay, practice=practice, schema="model/schema.yaml")
        for key, kind in held["types"].items():
            self._node_type(node, practice, key, kind)
        for rule in self.extraction["rule_classes"]:
            if rule["file"].startswith(f"practices/{practice}/"):
                self._call("cdd-practice-overlay.new_cdd_overlay_rule", node, name=rule["class"], slug=rule["slug"], judges=rule["node_types"])

    def _node_type(self, node: str, practice: str, key: str, kind: dict) -> None:
        refines = next((field["value"] for field in kind["fields"] if field["name"] == "is"), "")
        fields, links = [], []
        for field in kind["fields"]:
            if field["name"] in _TYPE_LINES:
                continue
            line = f"{field['name']}{'?' if field['optional'] else ''}: {field['value']}" + (f"    # {field['meaning']}" if field["meaning"] else "")
            (links if self._is_link(field) else fields).append(line)
        arguments = {"name": key, "refinesType": refines, "fields": fields, "links": links, "constraints": kind["constraints"], "rules": kind["rules"]}
        self._call("cdd-practice-overlay.new_cdd_overlay_node_type", node, **{name: value for name, value in arguments.items() if value})
        if kind["comments"]:
            self.unwritten.append(f"{practice}/{key} comments: cddOverlayNodeType declares no comments")

    def _is_link(self, field: dict) -> bool:
        return field["value"].rstrip().endswith("]") and not field["value"].startswith("[") or field["meaning"].startswith(("link:", "owns:"))

    def _document(self) -> None:
        for section in self.extraction["sections"]:
            if section["text"]:
                self.unwritten.append(f"section {section['heading']} text: cddOverlaySection declares no text")
        for rule in self.extraction["rules"]:
            self.unwritten.append(f"rule {rule['slug']} in the document: no node type owns a Shared rules bullet")

    def _call(self, tool: str, node: str, **arguments) -> str:
        self.calls.append(f"{tool} {node} {sorted(arguments)}")
        try:
            return self.nodes.call(tool, node, **arguments)
        except RefusedBySchema as refused:
            self.unwritten.append(f"refused: {refused}")
            return ""


def main(extraction: str, scratch: str) -> None:
    rebuild = OverlayRebuild(Path(scratch), json.loads(Path(extraction).read_text(encoding="utf-8")))
    rebuild.run()
    report = {"calls": rebuild.calls, "unwritten": rebuild.unwritten, "not_filled": rebuild.nodes.not_filled}
    (Path(scratch) / "rebuild-report.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
    print(f"{len(rebuild.calls)} calls, {len(rebuild.unwritten)} unwritten, {len(rebuild.nodes.not_filled)} paths not filled")


if __name__ == "__main__":
    main(*sys.argv[1:3])
