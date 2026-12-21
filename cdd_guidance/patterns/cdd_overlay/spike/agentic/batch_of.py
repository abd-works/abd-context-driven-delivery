"""Write the graph.batch arguments for one practice overlay's node types, from the reading of the real schema (real.json).
The agent's decisions, against the scripted run:
- isGenerated goes in its own argument, never as a field line, because the template writes it on a line of its own.
- is and refines are left to refinesType: the template writes both; where the real refines differs from is, the
  difference is listed (no argument writes refines alone).
- a field whose meaning starts link:/owns: or whose value counts its far end ([...]) is a link; every other is a field.
- rules and where: lines are passed as written.
- the "recognised by" comments have no argument; they are written by hand afterwards and listed.

    python batch_of.py <practice> <rules file stem or ->
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).parent

if __name__ == "__main__":
    real = json.loads((HERE / "real.json").read_text(encoding="utf-8"))
    practice = sys.argv[1]
    node = f"cdd_tool/{practice}"
    edits, notes = [], []
    for key, kind in real["practices"][practice]["types"].items():
        by_name = {field["name"]: field for field in kind["fields"]}
        refines_type = by_name.get("is", {}).get("value", "")
        written_refines = by_name.get("refines", {}).get("value", "").split(" [")[0]
        if written_refines and written_refines != refines_type:
            notes.append(f"{key}: refines {written_refines!r} differs from is {refines_type!r}")
        generated = by_name.get("isGenerated", {}).get("value", "false") == "true"
        fields, links = [], []
        for field in kind["fields"]:
            if field["name"] in ("is", "refines", "isGenerated"):
                continue
            line = f"{field['name']}{'?' if field['optional'] else ''}: {field['value']}" + (f"    # {field['meaning']}" if field["meaning"] else "")
            is_link = field["meaning"].startswith(("link:", "owns:")) or (field["value"].rstrip().endswith("]") and not field["value"].startswith("["))
            (links if is_link else fields).append(line)
        arguments = {"node": node, "name": key, "refinesType": refines_type, "isGenerated": generated, "fields": fields,
                     "links": links, "constraints": kind["constraints"], "rules": kind["rules"]}
        edits.append({"tool": "cdd-practice-overlay.new_cdd_overlay_node_type", "arguments": {k: v for k, v in arguments.items() if v not in ("", [], None)}})
    (HERE / "args" / f"types-{practice}.json").write_text(json.dumps({"edits": edits}, indent=1), encoding="utf-8")
    print(len(edits), "node types;", *notes, sep="\n")
