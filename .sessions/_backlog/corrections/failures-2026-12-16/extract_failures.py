"""Stream ~/.cdd/server.log from 2026-12-15 on and write one failure per line to failures.jsonl.

Lines of the log mostly carry no time; each failure takes the time of the last
timestamped line above it ("at or after"). Usage: python extract_failures.py [log] [out]
"""
import json, re, sys
from pathlib import Path

LOG = Path(sys.argv[1] if len(sys.argv) > 1 else Path.home() / ".cdd" / "server.log")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else Path(__file__).with_name("failures.jsonl"))
START = "2026-12-15"

PREFIX = re.compile(r"^(?:(?:ERROR|WARNING|INFO):[\w.]+:)")
TS = re.compile(r"^(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ) ")
TOOL = re.compile(r"MCP tool (\S+) (failed|refused)( after its caller stopped waiting)?: (.*)")
LANE = re.compile(r"LaneCallFailed: (\S+) failed on the (\w+) lane: (\w+): (.*)")
ERRNAME = re.compile(r"^([A-Za-z_][\w.]*?(?:Error|Exception|Failed|Found|Unknown|Stopped|Stopping|Enrolled|Registered|Class|Unreadable|Log|Movable|Long|[A-Z]\w+)):\s?(.*)")
UNTOLD = re.compile(r"could not tell anybody of a limit passed: (.*)")
LIMIT = re.compile(r"over a limit, with no message sent: (.*)")
EXC_LINE = re.compile(r"^([A-Za-z_][\w.]*(?:Error|Exception|Group|Failed|NotFound|Unknown|Stopped)[\w]*)(?::\s?(.*))?$")
FILEPAT = re.compile(r"((?:[A-Za-z]:)?[\w./\\-]+\.(?:py|md|json|ts|tsx|drawio|whiteboard))")

def file_named(text):
    m = FILEPAT.search(text)
    return m.group(1) if m else ""

def main():
    started = False
    ts = ""
    lineno = 0
    events = []
    recent = []          # last few (tool, message) to drop a line logged twice
    prev_was_tool = False
    in_tb = False
    tb_owned = False
    with LOG.open("rb") as f:          # binary, so a lone carriage return does not split a line
        for raw in f:
            lineno += 1
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            m = TS.match(line)
            if m:
                if not started and m.group(1).startswith(START):
                    started = True
                ts = m.group(1)
            if not started:
                continue
            body = PREFIX.sub("", line)
            if m:
                body = body[len(m.group(0)):]
            t = TOOL.search(body)
            if t:
                tool, verb, late, rest = t.groups()
                lane = ""
                l = LANE.match(rest)
                if l:
                    _, lane, err, msg = l.groups()
                else:
                    e = ERRNAME.match(rest)
                    err, msg = (e.group(1), e.group(2)) if e else ("(refusal)" if verb == "refused" else "?", rest)
                key = (tool, err, msg[:200])
                if any(k == key and lineno - n <= 3 for k, n in recent):   # one failure logged twice
                    prev_was_tool = True
                    continue
                recent = (recent + [(key, lineno)])[-4:]
                events.append(dict(at_or_after=ts, line=lineno, kind="tool-" + verb, tool=tool,
                                   late=bool(late), lane=lane, error=err, message=msg[:300],
                                   file=file_named(msg)))
                prev_was_tool = True
                continue
            un = UNTOLD.search(body)
            if un:
                text = un.group(1)
                events.append(dict(at_or_after=ts, line=lineno, kind="slow-call-not-told", tool=text.split(" ", 1)[0].rstrip(":"),
                                   late=False, lane="", error="ChatNotConnectedError", message=text[:300], file=""))
                prev_was_tool = True      # the traceback below it is this notice's
                continue
            lm = LIMIT.search(body)
            if lm:
                text = lm.group(1)
                tool = text.split(" ", 1)[0].rstrip(":")
                if text.startswith("the cdd server's memory"):
                    tool = "(server memory)"
                events.append(dict(at_or_after=ts, line=lineno, kind="over-limit", tool=tool, late=False,
                                   lane="", error="OverLimit", message=text[:300], file=""))
                prev_was_tool = False
                continue
            if body.startswith("Traceback (most recent call last)") or "Exception Group Traceback" in body:
                if not in_tb:
                    tb_owned = prev_was_tool
                in_tb = True
                continue
            if in_tb and not line.startswith((" ", "\t", "|", "+")) and line.strip():
                e = EXC_LINE.match(line.strip())
                if e and not body.startswith(("During handling", "The above exception")):
                    if not tb_owned:
                        events.append(dict(at_or_after=ts, line=lineno, kind="traceback", tool="", late=False,
                                           lane="", error=e.group(1).split(".")[-1],
                                           message=(e.group(2) or "")[:300], file=file_named(e.group(2) or "")))
                    in_tb = False
                    prev_was_tool = False
                continue
            if line.strip():
                prev_was_tool = False
    with OUT.open("w", encoding="utf-8") as o:
        for ev in events:
            o.write(json.dumps(ev, ensure_ascii=False) + "\n")
    print(f"{len(events)} failures from line where {START} starts; written to {OUT}")

if __name__ == "__main__":
    main()
