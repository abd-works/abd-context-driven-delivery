"""Write the arguments of the second agentic rebuild's calls (card 698ed55ecc93, after the person's four decisions), read
from the real cdd_tool folder, one JSON file per call, numbered in the order they are sent. The agent sends each with
c.sh, so every call is timed and logged; this only spares typing 400 arguments by hand.

What changed from the first rebuild: sections are named by their heading and carry their text; a node type carries
its comments and a practice overlay its header; Python helper modules are made by their own node type.

    python rebuild2.py <args folder>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from cdd_guidance.patterns.cdd_overlay.spike.extraction import OverlayExtraction

_REAL = Path(__file__).resolve().parents[3] / "cdd_tool"
_HELPERS = ("app_typing", "generated_typing", "installer_typing", "story_typing", "tool_files")


def _comment(line: str) -> str:
    return line[1:].removeprefix(" ") if line.startswith("#") else line


def _node_type(practice: str, key: str, kind: dict) -> dict:
    by_name = {field["name"]: field for field in kind["fields"]}
    fields, links = [], []
    for field in kind["fields"]:
        if field["name"] in ("is", "refines", "isGenerated"):
            continue
        line = f"{field['name']}{'?' if field['optional'] else ''}: {field['value']}" + (f"    # {field['meaning']}" if field["meaning"] else "")
        is_link = field["meaning"].startswith(("link:", "owns:")) or (field["value"].rstrip().endswith("]") and not field["value"].startswith("["))
        (links if is_link else fields).append(line)
    arguments = {"node": f"cdd_tool/{practice}", "name": key, "refinesType": by_name.get("is", {}).get("value", ""),
                 "isGenerated": by_name.get("isGenerated", {}).get("value", "false") == "true", "fields": fields, "links": links,
                 "constraints": kind["constraints"], "rules": kind["rules"], "comments": kind.get("comments", [])}
    return {"tool": "cdd-practice-overlay.new_cdd_overlay_node_type", "arguments": {k: v for k, v in arguments.items() if v not in ("", [], None)}}


def _sections(sections: list[dict]) -> tuple[list[dict], list[dict]]:
    """Each section as a new_cdd_overlay_section under the one above it, in the document's order; a heading its parent
    already holds is sent alone, to be refused."""
    edits, alone, stack, held = [], [], [], set()
    for section in sections:
        while stack and stack[-1][0] >= section["level"]:
            stack.pop()
        parent = "/".join(["cdd_tool/cddOverlayDocument", *(heading for _, heading in stack)])
        tool = "cdd-overlay-document.new_cdd_overlay_section" if not stack else "cdd-overlay-section.new_cdd_overlay_section"
        edit = {"tool": tool, "arguments": {"node": parent, "heading": section["heading"], **({"text": section["text"]} if section["text"].strip() else {})}}
        identity = f"{parent}/{section['heading']}"
        (alone if identity in held else edits).append(edit)
        held.add(identity)
        stack.append((section["level"], section["heading"]))
    return edits, alone


def main(out: Path) -> None:
    real = OverlayExtraction.of(_REAL)
    out.mkdir(parents=True, exist_ok=True)
    calls: list[tuple[str, dict]] = [("cdd-overlay.new", {"name": "cdd_tool"})]
    first = [{"tool": "cdd-overlay.new_cdd_overlay_document", "arguments": {"node": "cdd_tool"}},
             {"tool": "cdd-overlay.new_cdd_overlay_pattern_class", "arguments": {"node": "cdd_tool", "name": "CddTool"}},
             {"tool": "cdd-overlay.new_cdd_overlay_reading", "arguments": {"node": "cdd_tool", "name": "CddToolOverlay"}}]
    for practice, held in real["practices"].items():
        first.append({"tool": "cdd-overlay.new_cdd_practice_overlay", "arguments": {
            "node": "cdd_tool", "practice": practice, "schema": "model/schema.yaml", "header": [_comment(line) for line in held["header"]]}})
    first += [{"tool": "cdd-overlay.new_cdd_overlay_python_helper_module", "arguments": {"node": "cdd_tool", "helper": helper}} for helper in _HELPERS]
    calls.append(("graph.batch", {"edits": first}))
    edits, alone = _sections(real["sections"])
    calls.append(("graph.batch", {"edits": edits}))
    calls += [(edit["tool"], edit["arguments"]) for edit in alone]
    for practice, held in real["practices"].items():
        calls.append(("graph.batch", {"edits": [_node_type(practice, key, kind) for key, kind in held["types"].items()]}))
    rules = []
    for rule in real["rule_classes"]:
        practice = rule["file"].split("/")[1]
        rules.append({"tool": "cdd-practice-overlay.new_cdd_overlay_rule", "arguments": {
            "node": f"cdd_tool/{practice}", "name": rule["class"], "slug": rule["slug"],
            "judges": rule["node_types"], "file": Path(rule["file"]).stem}})
    calls.append(("graph.batch", {"edits": rules}))
    for number, (tool, arguments) in enumerate(calls, start=1):
        (out / f"{number:02d}-{tool}.json").write_text(json.dumps(arguments, indent=1, ensure_ascii=False), encoding="utf-8")
    print(len(calls), "calls;", len(edits), "sections in one batch,", len(alone), "sent alone")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
