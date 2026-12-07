"""One-off (2026-12-07): gather the Guidance Panel's common operations into one epic,
# (E) Interact With Generated Content Using Guidance Panel, as the person approved in chat.

Each new story either keeps an existing story (its identity, actor, link and text, under the new name) or is new.
Every story it replaces leaves its old place; the new story notes it, with the link to its scenarios, so the
scenarios can be moved in after. Sub-epics left empty are removed."""
import random
import re
import string
import sys

MAP = sys.argv[1]
lines = open(MAP, encoding="utf-8").read().split("\n")
HEAD = re.compile(r"^(#+) \((E|S)[^)]*\)\s*(.*)$")


def name_of(text):
    text = re.sub(r"<!--.*?-->", "", text).strip()
    text = text.split("-->", 1)[1].strip() if "-->" in text else re.sub(r"^\([^)]*\)\s*", "", text)
    link = re.match(r"\[(.*?)\]\((.*?)\)", text)
    return (link.group(1) if link else text).strip(), (link.group(2) if link else None)


def heads():
    for i, line in enumerate(lines):
        m = HEAD.match(line)
        if m:
            yield i, len(m.group(1)), m.group(2), m.group(3)


def block_end(i):
    for j in range(i + 1, len(lines)):
        if HEAD.match(lines[j]):
            return j
    return len(lines)


def find(kind, name):
    found = [(i, d, rest) for i, d, k, rest in heads() if k == kind and name_of(rest)[0] == name]
    if len(found) != 1:
        raise SystemExit(f"{kind} {name!r}: {len(found)} matches")
    return found[0]


used = set(re.findall(r"id:([a-z]{2}-[a-z0-9]{6})", "\n".join(lines)))


def new_id(prefix):
    while True:
        candidate = prefix + "-" + "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(6))
        if candidate not in used:
            used.add(candidate)
            return candidate


def take_story(name):
    """The story's heading parts and body, cut from the map."""
    i, _, rest = find("S", name)
    end = block_end(i)
    body = lines[i + 1:end]
    full = lines[i]
    actor = re.match(r"^#+ \(S[^)]*\)\s*(.*?)\s*-->", full)
    ident = re.search(r"<!-- id:(st-[a-z0-9]{6}) -->", rest).group(1)
    _, link = name_of(rest)
    del lines[i:end]
    while body and not body[-1].strip():
        body.pop()
    while body and not body[0].strip():
        body.pop(0)
    kind = re.match(r"^#+ \((S[^)]*)\)", full).group(1)
    return {"actor": actor.group(1) if actor else "Person", "id": ident, "link": link, "body": body, "kind": kind}


def take_epic_intro(ident):
    for i, _, k, rest in heads():
        if k == "E" and f"id:{ident}" in rest:
            end = block_end(i)
            body = [l for l in lines[i + 1:end]]
            del lines[i:end]
            return [l for l in body if l.strip()]
    raise SystemExit(f"no epic {ident}")


# (sub-epic, [nested sub-epic, ]story) -> kept story name or None, replaced story names
S = [
    ("Work In A Session", "Choose And Hand Off Session", [
        ("Display Session Branch And Worktree", "Display Session Branch And Worktree In Guidance Panel", ["Display Session Card"]),
        ("Switch Session", "Switch Session From Guidance Panel", ["Switch Session", "Open Session"]),
        ("Create Session", "Create Session From Guidance Panel", ["Create New Session"]),
        ("Add Ticket", "Add Ticket From Guidance Panel", ["Add Backlog Item From Chat Bar"]),
        ("Restrict Actions To Active Session", "Restrict Guidance Panel Actions To Active Session", ["Restrict Actions To Active Session"]),
        ("Hand Off Session", None, ["Write Session Handoff", "Display Latest Session Handoff", "Write Ticket Handoff"]),
    ]),
    ("Work In A Session", "Sync Session Branch With Git", [
        ("Commit Work", "Commit Work From Chat Bar", []),
        ("Push Work", "Push Work From Chat Bar", []),
        ("Push Session To Main", "Push Session To Main From Chat Bar", []),
        ("Pull Latest", "Pull Latest From Chat Bar", []),
    ]),
    ("Filter All UIs By Stage And Fidelity", None, [
        ("Toggle Stages", "Toggle Stages In Guidance Panel", ["Display Stage Strip", "Display Stage Fidelities"]),
        ("Toggle Fidelities", None, ["Select Fidelity", "Select Several Fidelities"]),
        ("Show Only Chosen Stages And Fidelities In Every Open UI", "Filter Fidelity Format And Practice Across All UIs", []),
    ]),
    ("Filter All UIs By Practice And Pattern", None, [
        ("Toggle Practices And Patterns", "Toggle Practices And Patterns In Guidance Panel",
         ["Choose Session Practices", "List Available Patterns", "Choose Ticket Practices", "Select Pattern Overlays For Session",
          "Apply Pattern Overlays In Files App", "Select Guidance On The Session"]),
        ("Show Only Chosen Practices And Patterns In Every Open UI", "Sync Filters With Practice Explorer And Other Open UIs", []),
    ]),
    ("Filter All UIs By Format", None, [
        ("Toggle Formats", "Toggle Formats In Guidance Panel", ["Choose Format", "Choose Action And Formats", "Pick Whiteboard Format Chip"]),
        ("Keep Chosen Formats Across Actions", "Keep Chosen Formats Across Actions In A Fidelity", []),
        ("Show Only Chosen Formats In Every Open UI", None, []),
    ]),
    ("Filter All UIs By Rules And Violations", None, [
        ("Toggle Rules And Violations", "Toggle Rules And Violations In Guidance Panel", ["Browse Files Without Reading Rules", "Filter Callouts Like The Graph"]),
        ("Count Violations", None, ["Count Session Violations From Live Graph", "Count Fidelity Violations From Live Graph", "Display Violations Band"]),
        ("Open Violations Window", "Open Violations Window From Guidance Panel", ["Open Validation Report From Violation Count"]),
    ]),
    ("Send Work To Chat", None, [
        ("Choose Chat For Messages", "Choose Chat For Guidance Panel Messages", []),
        ("Send To Chat Directly Or To Prompt First", "Send Fixes Directly Or To Prompt First", ["Fill Prompt With Fidelity Action", "Send Tile Action To Chat"]),
        ("Add File Or Selection To Chat Context", "Add File Or Selection To Chat Context", []),
    ]),
    ("Show And Fix Errors", None, [
        ("Display Error In Every UI", "Show And Fix Errors The Same Way In Every Window", ["Copy Load Failure For Agent"]),
        ("Send Error To Chat To Fix", None, ["Send Failure To Be Fixed", "Debug A Failure From Chat Bar", "Report Refused Story Map Edit To Chat"]),
        ("Fix Error Automatically In Chat", None, []),
    ]),
    ("Open UIs And Keep CDD Running", None, [
        ("Open Any UI", "Open Any Window From Guidance Panel",
         ["Open Board From Chat", "Open App From Health Panel", "Open Editor App From App Status Row", "Open App On The Chat's Session And Lane",
          "Open Story UI On Ticket Scope", "Open Stories File In Story UI Editor", "Invoke Story Explorer In Session Context",
          "Invoke Claude Design Story Explorer From Chat Bar"]),
        ("Reconnect And Restart CDD", None, ["Reconnect CDD Server", "Restart Parts From Chat Bar", "Reconnect CDD Server From Board", "Reload Everything With One Button"]),
        ("Update CDD", "Update CDD From Guidance Panel", ["Update CDD From Chat Bar", "Display CDD Version Badge"]),
    ]),
    ("Put Guidance Panel On Every UI", None, [
        ("Put Guidance Panel On Chat Bar", None, []),
        ("Put Guidance Panel On Board", None, []),
        ("Put Guidance Panel On Story UI", None, []),
        ("Put Guidance Panel On File Explorer And Content Viewer", None, []),
        ("Put Guidance Panel On Story Explorer", None, []),
        ("Put Guidance Panel On KG App", None, []),
        ("Refactor Every Window Head Onto The Guidance Panel", "Refactor Every Window Head Onto The Guidance Panel", []),
        ("Refactor Error Display And Fixes Into One Errors Package", "Refactor Error Display And Fixes Into One Errors Package", []),
    ]),
]

# Cut the kept stories first (the new-panel copies of a name win over the old app story of the same name).
kept, replaced = {}, {}
for _, _, stories in S:
    for new, keep, _ in stories:
        if keep:
            kept[new] = take_story(keep)
for _, _, stories in S:
    for new, _, gone in stories:
        replaced[new] = [(g, take_story(g)) for g in gone]

intros = {i: take_epic_intro(i) for i in ("ep-kmspdu", "ep-hmgyn3", "ep-qod73h")}

# Remove sub-epics the moves left with nothing under them.
changed = True
while changed:
    changed = False
    hs = list(heads())
    for n, (i, d, k, rest) in enumerate(hs):
        if k != "E" or d == 1:
            continue
        nxt = hs[n + 1] if n + 1 < len(hs) else None
        if nxt is None or nxt[1] <= d:
            print("removed empty sub-epic:", name_of(rest)[0])
            del lines[i:block_end(i)]
            changed = True
            break


def story_lines(depth, new, story, gone):
    out = []
    if story:
        title = f"[{new}]({story['link']})" if story["link"] else new
        out.append(f"{'#' * depth} ({story['kind']}) {story['actor']} --> {title} <!-- id:{story['id']} -->")
        out.append("")
        body = [re.sub(r"\s*Replaces [^.]*\.", "", l) if l.startswith("Requested") else l for l in story["body"]]
        out += [l for l in body]
        if body:
            out.append("")
    else:
        out += [f"{'#' * depth} (S) Person --> {new} <!-- id:{new_id('st')} -->", ""]
    if gone:
        notes = []
        for g, s in gone:
            notes.append(f"[{g}]({s['link']})" if s["link"] else g)
        out += ["Replaces " + ", ".join(notes) + "; their scenarios move here, with the panel's details as scenarios (2026-12-07).", ""]
    return out


new = ["# (E) Interact With Generated Content Using Guidance Panel <!-- id:" + new_id("ep") + " -->", ""]
new += intros["ep-kmspdu"] + [""]
new += ["The panel gathers the operations every window shared, each written once: choosing the session, filtering every open window by stage, fidelity, practice, pattern, format and rules, sending work to a chat, showing and fixing errors, and opening the other windows. A choice made in one window's panel updates what every open window shows (2026-12-07).", ""]
written_sub = set()
for sub, nested, stories in S:
    if sub not in written_sub:
        new += [f"## (E) {sub} <!-- id:{new_id('ep')} -->", ""]
        written_sub.add(sub)
    depth = 3
    if nested:
        new += [f"### (E) {nested} <!-- id:{new_id('ep')} -->", ""]
        depth = 4
    for name, _, _ in stories:
        new += story_lines(depth, name, kept.get(name), replaced[name])

at = next(i for i, d, k, rest in heads() if d == 1 and name_of(rest)[0] == "Review Generated Work In File Windows")
lines[at:at] = new
open(MAP, "w", encoding="utf-8").write("\n".join(lines))
print("written; new epic at line", at + 1)
for n in kept.values():
    pass
