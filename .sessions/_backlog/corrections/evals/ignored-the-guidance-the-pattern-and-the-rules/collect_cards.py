"""Every queue card seen in either checkout's sessions in 2026-12-09..16, with the files it was seen in, and the
commits that name it. Writes cards.json in the scratch folder given.

    python collect_cards.py <bodies dump> <out.json>
"""
from __future__ import annotations
import glob, json, os, re, sys
from collections import defaultdict

ROOTS = [r"C:\dev\abd-cdd-graph-fixes\.sessions", r"C:\dev\abd-context-driven-delivery\.sessions"]
STAMP = re.compile(r"(2026\d{4})T")


def queue_files():
    for root in ROOTS:
        for pattern in ("*/queue-archive/*.json", "_complete/*/queue-archive/*.json", "*/latest-prompt-queue.json",
                        "*/*.prompt-queue.json", "_complete/*/latest-prompt-queue.json", "_complete/*/*.prompt-queue.json"):
            yield from glob.glob(os.path.join(root, pattern))


def day_of(path):
    m = STAMP.search(os.path.basename(path))
    if m:
        d = m.group(1)
        return f"{d[:4]}-{d[4:6]}-{d[6:]}"
    import datetime
    return datetime.datetime.fromtimestamp(os.path.getmtime(path)).strftime("%Y-%m-%d")


def commits_by_card(bodies):
    found = defaultdict(list)
    for part in open(bodies, encoding="utf-8", errors="replace").read().split("\x01")[1:]:
        head, _, body = part.partition("\n")
        sha, date = head.split()[0], head.split()[1][:10]
        for card in set(re.findall(r"\b[0-9a-f]{12}\b", body)):
            found[card].append((sha, date, body.split("\n")[0][:200]))
    return found


def main():
    commits = commits_by_card(sys.argv[1])
    cards = {}
    for f in queue_files():
        try:
            held = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        prompts = held.get("prompts", []) if isinstance(held, dict) else held
        if not isinstance(prompts, list):
            continue
        day = day_of(f)
        for c in prompts:
            if not isinstance(c, dict) or "id" not in c:
                continue
            e = cards.setdefault(c["id"], {"id": c["id"], "days": set(), "files": set()})
            e["days"].add(day)
            e["files"].add(f)
            # keep the latest, fullest version of the card
            if len(json.dumps(c)) >= len(json.dumps(e.get("card", {}))):
                e["card"] = c
    out = []
    for cid, e in cards.items():
        cs = commits.get(cid, [])
        days = sorted(e["days"] | {d for _, d, _ in cs})
        if not any("2026-12-09" <= d <= "2026-12-16" for d in days):
            continue
        c = e["card"]
        out.append({"id": cid, "title": c.get("title", ""), "text": c.get("text", ""), "steps": c.get("steps", []),
                    "is_done": c.get("is_done"), "robot": c.get("robot"), "about": c.get("about"),
                    "days": days, "files": sorted(e["files"])[:3], "commits": cs})
    json.dump(out, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
    print(len(out), "cards in the window")


main()
