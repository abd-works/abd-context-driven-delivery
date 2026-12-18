"""Give each failure in failures.jsonl the group of its cause, write the group back on each line,
and print each group's count, first and last time, and one message word for word.

Run after extract_failures.py. The groups are those of triage.md; a failure no rule places is "G99".
"""
import collections
import json
import re
from pathlib import Path

HERE = Path(__file__).parent
FILE = HERE / "failures.jsonl"

TEMPLATE = "{boundedContext}"


def group_of(e):
    kind, err, msg, tool = e["kind"], e["error"], e["message"], e["tool"]
    if kind == "over-limit":
        if tool == "(server memory)":
            return "G21"
        cause = (re.search(r"cause: (.*)$", msg) or [None, ""])[1]
        if "nothing else running" in cause:
            return "G20"
        own = f"the work of {tool}"
        if cause.startswith(own) or "running Python on a cdd server thread" in msg:
            return "G19"
        return "G18"
    if kind == "slow-call-not-told" or err == "ChatNotConnectedError":
        return "G06"
    if err == "PermissionError" or err == "ChatStateFileHeld":
        return "G01"
    if err in ("ToolNotEnrolled", "AppNotRegistered", "ServedCodeLacks", "ChangeLogUnreadable", "ToolsetsDoNotImport"):
        return "G02"
    if err in ("ToolCallStopped", "ServerStopping"):
        return "G03"
    if err in ("BrokenResourceError",) or (err == "RuntimeError" and "ASGI" in msg):
        return "G04"
    if kind == "tool-refused":
        return "G05"
    if TEMPLATE in msg and err in ("PersistentNodeNotFound", "MemberNotOnClass", "MemberNotRedeclarable"):
        return "G08"
    if err == "KeyError" and "'path'" in msg:
        return "G09"
    if err in ("PersistentNodeNotFound", "StoryNodeNotFound", "MemberNotOnClass"):
        return "G07"
    if err == "TypeError" and "unexpected keyword argument" in msg:
        return "G10"
    if err in ("CddGuidanceUnknown", "UnknownGuidance", "UnknownPractice", "NotAStageError", "FixStateUnknownError") \
            or (err == "RecipeLineFailed" and "UnknownRule" in msg):
        return "G11"
    if err in ("TitleTooLongError", "BacklogItemNotFoundError"):
        return "G12"
    if err in ("PromptNotQueued", "StepNotPlanned", "DecisionNotWaiting", "RobotNotFound", "ChatNotKnown",
               "ChatIdNotAnId", "HumanStepIsThePersons", "ParentMovesWithChildrenError"):
        return "G13"
    if err in ("EditWaitsInChangeLog", "RunNotFound", "LookupError", "ChangeNotDiscarded", "OwnLinesNotWritten",
               "StoryMapEditRefused", "FileChangedSinceReadError"):
        return "G14"
    if err in ("IndexError", "AttributeError", "NoMemberWritten", "GraphBuildFailed", "RenderFailed", "FileNotFoundError",
               "LaneCallFailed") or (err == "KeyError" and "node_type" in msg) or (err == "TypeError"):
        return "G15"
    if err in ("MemberNotRedeclarable", "ClassPartNotEditable", "NodeNotAddable", "LinkNotWritable",
               "StoryLinkWithoutTarget", "E2eReviewRefused", "SavedGraphOutdated"):
        return "G16"
    if err in ("UnknownSessionError", "SessionNotFoundError"):
        return "G17"
    return "G99"


def seconds(e):
    m = re.search(r": ([\d.]+) s, past", e["message"])
    return float(m.group(1)) if m else 0.0


def main():
    events = [json.loads(line) for line in FILE.read_text(encoding="utf-8").splitlines() if line.strip()]
    groups = collections.defaultdict(list)
    for e in events:
        e["group"] = group_of(e)
        groups[e["group"]].append(e)
    FILE.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in events), encoding="utf-8")
    print(f"{len(events)} failures")
    for g in sorted(groups):
        es = groups[g]
        slow = sum(seconds(e) >= 10 for e in es)
        tools = collections.Counter(e["tool"] for e in es).most_common(5)
        print(f"{g}: {len(es)} (10 s or more: {slow}) first {es[0]['at_or_after']} last {es[-1]['at_or_after']} "
              f"line {es[0]['line']} tools {tools}")
        print(f"     {es[0]['error']}: {es[0]['message'][:240]}")


if __name__ == "__main__":
    main()
