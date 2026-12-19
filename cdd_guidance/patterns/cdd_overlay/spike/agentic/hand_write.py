"""Write by hand what no served tool writes, into the rebuilt cdd_tool, and list each item with its size. The tool-written
files are kept first in tool-only/, so the comparison can say which lines the tools wrote.

    python hand_write.py <real overlay folder>
"""

import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).parent
REAL = Path(sys.argv[1])
REBUILT = HERE / "project" / "cdd_guidance" / "patterns" / "cdd_tool"
TOOL_ONLY = HERE / "tool-only"

if __name__ == "__main__":
    real = json.loads((HERE / "real.json").read_text(encoding="utf-8"))
    items: list[dict] = []

    if not TOOL_ONLY.exists():
        shutil.copytree(REBUILT, TOOL_ONLY)
    shutil.rmtree(REBUILT)
    shutil.copytree(TOOL_ONLY, REBUILT)


    def hand(kind: str, where: str, lines: int, why: str) -> None:
        items.append({"kind": kind, "where": where, "lines": lines, "why": why})


    # 1. Schema headers and each node type's "recognised by" comments: cddPracticeOverlay's template writes a generic header,
    #    and cddOverlayNodeType declares no comments.
    for practice, held in real["practices"].items():
        path = REBUILT / "practices" / practice / "model" / "schema.yaml"
        text = path.read_text(encoding="utf-8")
        body = text[text.index("\n\n"):] if "\n\n" in text else ""
        text = "\n".join(held["header"]) + "\n" + body
        hand("schema header comment", f"practices/{practice}/model/schema.yaml", len(held["header"]), "no tool edits a practice overlay's header")
        for key, kind in held["types"].items():
            if kind["comments"]:
                comment = "".join(f"  # {line}\n" for line in kind["comments"])
                text = re.sub(rf"^{key}:\n", lambda match: match.group(0) + comment, text, count=1, flags=re.M)
                hand("node type comment", f"practices/{practice}/model/schema.yaml {key}", len(kind["comments"]), "cddOverlayNodeType declares no comments")
        path.write_text(text, encoding="utf-8")

    # 2. The document: cdd-overlay-document.new_cdd_overlay_section refuses a second section (NodeAlreadyHeld) and takes no
    #    text, so every section's text and every Shared rules bullet is written by hand.
    (REBUILT / "cdd_tool.md").write_text((REAL / "cdd_tool.md").read_text(encoding="utf-8"), encoding="utf-8")
    for section in real["sections"]:
        hand("document section", f"cdd_tool.md ## {section['heading']}", section["text"].count("\n") + 1 if section["text"] else 0, "the section tool refuses a second section and takes no text")
    for rule in real["rules"]:
        hand("document rule bullet", f"cdd_tool.md {rule['slug']}", 1, "no node type owns a Shared rules bullet's text")

    # 3. Python the templates leave as a scaffold (imports, docstrings, members, bodies, the RULES tuple): no served tool
    #    writes a member or a body; Clean Engineering's tools would, but this server does not serve them.
    for name in ("cdd_tool.py", "graph_overlay.py", "practices/clean_engineering/rules/tool_rules.py", "practices/stories/rules/__init__.py"):
        written = (REBUILT / name).read_text(encoding="utf-8").splitlines()
        source = (REAL / name).read_text(encoding="utf-8").splitlines()
        (REBUILT / name).write_text((REAL / name).read_text(encoding="utf-8"), encoding="utf-8")
        kept = sum(1 for line in written if line.strip() and line in source)
        hand("python members and bodies", name, len([l for l in source if l.strip()]) - kept, f"the template wrote {len([l for l in written if l.strip()])} lines, {kept} kept as written")

    # 4. Files no node type of the cdd_overlay schema covers.
    for name in real["files"]:
        if not (REBUILT / name).exists():
            (REBUILT / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(REAL / name, REBUILT / name)
            hand("file no node type covers", name, len((REAL / name).read_text(encoding="utf-8").splitlines()), "the cdd_overlay schema has no node type for it")

    (HERE / "hand-written.json").write_text(json.dumps(items, indent=1), encoding="utf-8")
    by_kind: dict[str, list[int]] = {}
    for item in items:
        by_kind.setdefault(item["kind"], []).append(item["lines"])
    for kind, lines in by_kind.items():
        print(f"{kind}: {len(lines)} items, {sum(lines)} lines")
