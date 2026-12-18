"""Print the last assistant words before a given line of a transcript, so a person's short message can be read with
what it answered. Usage: python context_before.py <transcript> <line> [<transcript> <line> ...]"""
import gzip, json, sys

args = sys.argv[1:]
for path, line in zip(args[::2], args[1::2]):
    target = int(line)
    opener = gzip.open if path.endswith(".gz") else open
    last = ""
    with opener(path, "rt", encoding="utf-8", errors="replace") as fh:
        for n, raw in enumerate(fh, 1):
            if n >= target:
                break
            if '"assistant"' not in raw[:300]:
                continue
            try:
                rec = json.loads(raw)
            except Exception:
                continue
            for part in rec.get("message", {}).get("content", []) or []:
                if isinstance(part, dict) and part.get("type") == "text" and part["text"].strip():
                    last = f"{n}: " + part["text"].strip()
    print("==", path[-60:], line, "\n", last[:600].replace("\n", " / "))
