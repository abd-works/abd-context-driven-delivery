"""One-off: give the thin slice drawio a row for nested sub-epics (### (E) under ## (E)), laying each sub-epic's
column out as one block per nested sub-epic, so every nested header sits over its own stories."""
import re
import sys
import xml.etree.ElementTree as ET

MAP, DRAWIO = sys.argv[1], sys.argv[2]
PITCH, ROW_SHIFT, NESTED_Y, BAR_H, SUB_GAP = 56, 70, 265, 60, 4


def slug(name: str) -> str:
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9]+", "-", name.lower())).strip("-")


def heading_name(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text).strip()
    text = text.split("-->", 1)[1].strip() if "-->" in text else re.sub(r"^\([^)]*\)\s*", "", text)
    link = re.match(r"\[(.*?)\]\(", text)
    return (link.group(1) if link else text).strip()


# story slug -> (sub-epic name, nested sub-epic name or None); nested order per sub-epic
story_place, nested_order = {}, {}
sub = nested = None
for line in open(MAP, encoding="utf-8"):
    m = re.match(r"^(#+) \((E|S)[^)]*\)\s*(.*)$", line.rstrip())
    if not m:
        continue
    depth, kind, name = len(m.group(1)), m.group(2), heading_name(m.group(3))
    if kind == "E":
        if depth == 1:
            sub = nested = None
        elif depth == 2:
            sub, nested = name, None
            nested_order.setdefault(sub, [])
        elif depth == 3 and sub:
            nested = name
            nested_order[sub].append(nested)
        continue
    if sub:
        story_place.setdefault(slug(name), (sub, nested if depth > 3 or nested else None))

tree = ET.parse(DRAWIO)
root = tree.getroot().find(".//root")
cells = list(root)


def geo(cell):
    return cell.find("mxGeometry")


def role(cell):
    return (cell.get("style") or "").split(";")[0]


epics = [c for c in cells if role(c) == "epic"]
subs = [c for c in cells if role(c) == "subepic:0"]
cards = [c for c in cells if role(c) == "increment-story"]
fx = lambda c: float(geo(c).get("x"))
fw = lambda c: float(geo(c).get("width"))
subs.sort(key=fx)
epics.sort(key=fx)

# each card's sub-epic: the header over it now
def sub_of(card):
    x = fx(card)
    for s in subs:
        if fx(s) - 1 <= x < fx(s) + fw(s) + SUB_GAP:
            return s
    raise SystemExit(f"no sub-epic over {card.get('id')}")


offset = min(fx(c) - fx(sub_of(c)) for c in cards)
lane_of = lambda c: c.get("id").split("/")[1]
groups = {}  # sub id -> {group: {lane: [cards]}}
unmatched = 0
for c in sorted(cards, key=fx):
    s = sub_of(c)
    name = s.get("value")
    place = story_place.get(c.get("id").split("/")[-1])
    group = place[1] if place and place[0] == name else None
    if place is None:
        unmatched += 1
    groups.setdefault(s.get("id"), {}).setdefault(group, {}).setdefault(lane_of(c), []).append(c)

x = fx(subs[0])
new_nested = []
sub_x = {}
for s in subs:
    name = s.get("value")
    order = [None] + nested_order.get(name, [])
    by_group = groups.get(s.get("id"), {})
    start = x
    for g in order:
        if g not in by_group:
            continue
        width = max(len(v) for v in by_group[g].values())
        for lane_cards in by_group[g].values():
            for i, c in enumerate(lane_cards):
                geo(c).set("x", str(int(x + offset + i * PITCH)))
        if g is not None:
            new_nested.append((s, g, x, width))
        x += width * PITCH
    if x == start:
        x += PITCH
    geo(s).set("x", str(int(start)))
    geo(s).set("width", str(int(x - start + 2)))
    sub_x[s.get("id")] = (start, x + 2)
    x += SUB_GAP + 2

for e in epics:
    mine = [sub_x[s.get("id")] for s in subs if s.get("id").startswith(e.get("id") + "/")]
    if mine:
        geo(e).set("x", str(int(min(a for a, _ in mine))))
        geo(e).set("width", str(int(max(b for _, b in mine) - min(a for a, _ in mine))))

right = x
for c in cells:
    g = geo(c)
    if g is not None and g.get("y") and float(g.get("y")) >= 255:
        g.set("y", str(int(float(g.get("y")) + ROW_SHIFT)))
    if c.get("id", "").endswith("/bg") and g is not None:
        g.set("width", str(int(right - float(g.get("x")))))

style = subs[0].get("style").replace("subepic:0;", "subepic:1;").replace("fillColor=#d5e8d4", "fillColor=#ebf5e6")
anchor = list(root).index(subs[-1]) + 1
for s, name, nx, width in reversed(new_nested):
    cell = ET.Element("mxCell", {"id": f"{s.get('id')}/{slug(name)}", "value": name, "style": style, "vertex": "1", "parent": "1"})
    ET.SubElement(cell, "mxGeometry", {"x": str(int(nx)), "y": str(NESTED_Y), "width": str(int(width * PITCH - 2)), "height": str(BAR_H), "as": "geometry"})
    root.insert(anchor, cell)

tree.write(DRAWIO, encoding="utf-8", xml_declaration=True)
print(f"nested headers {len(new_nested)}, cards {len(cards)}, unmatched to the map {unmatched}, offset {offset}, right {right}")
