"""The person's own messages in every chat transcript dated 2026-12-09..16 that tell the build process it went without
the guidance, the pattern or the rules, each with its transcript and line number. Streams each file line by line.

    python person_words.py <out.jsonl>
"""
from __future__ import annotations
import glob, gzip, json, os, re, sys

PROJECTS = os.path.expanduser(r"~\.claude\projects")
COPIES = os.path.expanduser(r"~\.cdd\transcripts")
WORDS = re.compile(
    r"architecture|\bpattern|generated (client|view)|EditSending|object model|domain object|node tools?|by hand|hand[- ]edit"
    r"|\brules?\b|violation|guidance|validate|how many times|again|told you|I said|keep (ignoring|doing)|ignor|follow"
    r"|\bTDD\b|failing (test|spec)|test first|tier|stub|fake|performance overlay|budget|scanner|bastard|parallel model"
    r"|second model|reminder|every time|never follow|did you follow|why (did|didn't|are) you", re.I)
SKIP = ("<command-", "<system-reminder", "<local-command", "[Request interrupted", "Caveat:", "<task-notification", "This session is being continued")


def files():
    for f in glob.glob(os.path.join(PROJECTS, "*", "*.jsonl")):
        if os.path.getmtime(f) >= 1796000000 - 86400 * 14 or True:
            yield f, f, open
    manifest = os.path.join(COPIES, "manifest.jsonl")
    for line in open(manifest, encoding="utf-8"):
        m = json.loads(line)
        if "agent-" in m["copy"]:
            continue
        if not os.path.exists(m["source"]):
            yield os.path.join(COPIES, m["copy"]), m["source"], gzip.open


def text_of(content):
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        if any(isinstance(p, dict) and p.get("type") == "tool_result" for p in content):
            return ""
        return "\n".join(p.get("text", "") for p in content if isinstance(p, dict) and p.get("type") == "text")
    return ""


def main():
    out = open(sys.argv[1], "w", encoding="utf-8")
    n = 0
    for path, source, opener in files():
        try:
            fh = opener(path, "rt", encoding="utf-8", errors="replace")
        except Exception:
            continue
        with fh:
            for number, line in enumerate(fh, 1):
                if '"type":"user"' not in line[:400] and '"type": "user"' not in line[:400]:
                    continue
                if '"tool_result"' in line[:2000] and '"toolUseResult"' in line:
                    continue
                try:
                    rec = json.loads(line)
                except Exception:
                    continue
                if rec.get("type") != "user" or rec.get("isMeta") or rec.get("isSidechain"):
                    continue
                stamp = rec.get("timestamp", "")[:10]
                if not ("2026-12-09" <= stamp <= "2026-12-16"):
                    continue
                text = text_of(rec.get("message", {}).get("content")).strip()
                if not text or text.startswith(SKIP) or len(text) > 3000:
                    continue
                if WORDS.search(text):
                    out.write(json.dumps({"file": path, "source": source, "line": number, "at": rec.get("timestamp"),
                                          "cwd": rec.get("cwd"), "said": text[:700]}, ensure_ascii=False) + "\n")
                    n += 1
    print(n, "messages")


main()
