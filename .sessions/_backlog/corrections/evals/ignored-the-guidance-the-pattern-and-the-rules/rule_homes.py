"""Which practice, pattern overlay or practice overlay each rule name in the violation data belongs to, found by where
the rule name is written under cdd_guidance (its markdown first, then its rules code). Also lists the rules each
pattern and overlay defines, so a reader can see whether any of them ever appear in the violation data.

    python rule_homes.py <out.json>
"""
from __future__ import annotations
import glob, json, os, re, sys

REPO = r"C:\dev\abd-cdd-graph-fixes"
RESEARCH = os.path.join(REPO, r".sessions\_backlog\corrections\research")
OVERLAYS = {"tdd": "practice overlay", "performance": "practice overlay"}
PATTERNS = {"cdd_architecture", "cdd_claude_mod", "lern_domain_driven", "mern_domain_driven", "oss_portal_domain_driven"}


def homes():
    texts = {}
    for base in ("practices", "patterns"):
        for d in glob.glob(os.path.join(REPO, "cdd_guidance", base, "*")):
            if not os.path.isdir(d) or os.path.basename(d).startswith(("_", ".")):
                continue
            body = []
            for f in glob.glob(os.path.join(d, "**", "*.md"), recursive=True) + glob.glob(os.path.join(d, "**", "rules", "*.py"), recursive=True):
                if "_examples" in f or "spec" in os.path.basename(f):
                    continue
                body.append(open(f, encoding="utf-8", errors="replace").read())
            texts[os.path.basename(d)] = "\n".join(body)
    return texts


def kind(home):
    return "pattern overlay" if home in PATTERNS else OVERLAYS.get(home, "practice")


def main():
    texts = homes()
    names = set()
    for f in ("graph-deltas.jsonl", "card-outcomes.jsonl"):
        for line in open(os.path.join(RESEARCH, f), encoding="utf-8"):
            names |= set(json.loads(line).get("violations_by_rule", {}))
    found = {}
    for name in sorted(names):
        own = [h for h, t in texts.items() if re.search(r"`" + re.escape(name) + r"`|\b" + re.escape(name) + r"\b", t)]
        # prefer the home whose markdown names it in bold, the way a rule is declared
        bold = [h for h in own if f"**`{name}`**" in texts[h] or re.search(r"^#+ .*" + re.escape(name), texts[h], re.M)]
        home = (bold or own or ["(not found)"])[0]
        found[name] = {"home": home, "kind": kind(home) if home != "(not found)" else "unknown", "also_named_in": own}
    declared = {h: sorted(set(re.findall(r"\*\*`([a-z0-9]+(?:-[a-z0-9]+)+)`\*\*", texts[h])))
                for h in list(PATTERNS) + list(OVERLAYS) if h in texts}
    json.dump({"rules_in_violation_data": found, "declared_by_pattern_and_overlays": declared}, open(sys.argv[1], "w"), indent=1)
    from collections import Counter
    print(Counter(v["kind"] for v in found.values()), Counter(v["home"] for v in found.values()))
    for h, rs in declared.items():
        print(h, len(rs), "declared;", len(set(rs) & names), "in violation data:", sorted(set(rs) & names))


main()
