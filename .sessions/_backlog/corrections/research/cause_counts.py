"""Turn the readers' causes into cause, defect and what was being built (reading/causes.md), and count them.

    python cause_counts.py   -> reading/causes-counted.jsonl, reading/cause-counts.md
"""
from __future__ import annotations
import glob, json, re
from collections import Counter
from pathlib import Path
import card_digests
from category_counts import category_of, person_spoke

HERE = Path(__file__).parent
NOT_TESTED = "Thought it was fine, not tested properly"
# A reader's cause that names what was wrong in the built work is a defect; the cause behind it is that it went out untested.
DEFECT = {"Final result not checked": "Result wrong or missing", "Edge and error cases not tried": "Edge or error case broken",
          "Tests do not prove the claim": "", "Change not carried to every place that holds it": "Change not carried to every place that holds it",
          "Whole read where a part would do": "Whole read where a part would do", "Resources grow without limit": "Resources grow without limit",
          "One bad part fails the whole": "One bad part fails the whole", "new: Long work held inside a shared lock": "Long work held under a shared lock",
          "new: The same behaviour written out by hand": "Same behaviour written per kind", "new: Joined by names or words": "Change not carried to every place that holds it"}
LAYOUT = re.compile(r"draw|layout|diagram|arrow|lane|canvas", re.I)
UI = re.compile(r"panel|board|page|screen|\bUI\b|band|pane|tooltip|icon|button|browser|explorer", re.I)
GUIDANCE = re.compile(r"guidance|brief|rule text|practice text|markdown rule", re.I)


def remapped(reader: dict, tag: dict) -> dict:
    causes, defects = [], []
    for said in reader["cause"]:
        defect = next((name for start, name in DEFECT.items() if said.startswith(start)), None)
        if defect is None:
            causes.append(said)
        else:
            causes.append(NOT_TESTED)
            defects += [defect] if defect else []
    text = " ".join(str(tag.get(k, "")) for k in ("open_code", "evidence", "symptom", "cause"))
    building = "layout" if LAYOUT.search(text) else "UI" if UI.search(text) else "guidance" if GUIDANCE.search(text) else "deterministic tool"
    return {"card": reader["card"], "cause": sorted(set(causes)), "defect": sorted(set(defects)), "building": building, "why": reader.get("why", "")}


def main() -> None:
    tags = {t["card"]: t for f in glob.glob(str(HERE / "reading/tags-0*.jsonl")) for t in map(json.loads, open(f, encoding="utf-8")) }
    readers = [json.loads(line) for f in sorted(glob.glob(str(HERE / "reading/causes-0*.jsonl"))) for line in open(f, encoding="utf-8") if line.strip()]
    runs = card_digests.runs_by_card("2026-12-11")
    rows = [remapped(r, tags.get(r["card"], {})) for r in readers]
    (HERE / "reading/causes-counted.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    cause, defect, building, by_person = Counter(), Counter(), Counter(), Counter()
    pairs = Counter()
    for row in rows:
        spoke = person_spoke(runs.get(row["card"], []))
        building[row["building"]] += 1
        for c in row["cause"]:
            cause[c] += 1; by_person[c] += spoke
            symptoms = tags.get(row["card"], {}).get("symptom") or []
            for s in {category_of(x) for x in (symptoms if isinstance(symptoms, list) else [symptoms])}:
                pairs[(s, c)] += 1
        for d in row["defect"]:
            defect[d] += 1
    out = [f"# Causes, defects and what was being built: {len(rows)} failure cards", "", "| Cause | Cards | With your words |", "|---|---|---|"]
    out += [f"| {c} | {n} | {by_person[c]} |" for c, n in cause.most_common()]
    out += ["", "| Defect in what was built | Cards |", "|---|---|"] + [f"| {d} | {n} |" for d, n in defect.most_common()]
    out += ["", "| Building | Cards |", "|---|---|"] + [f"| {b} | {n} |" for b, n in building.most_common()]
    out += ["", "| Symptom | Cause | Cards |", "|---|---|---|"] + [f"| {s} | {c} | {n} |" for (s, c), n in pairs.most_common(25)]
    (HERE / "reading/cause-counts.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))


if __name__ == "__main__":
    main()
