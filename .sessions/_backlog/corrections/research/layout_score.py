"""Cheap layout scores from draw.io (mxGraph) XML and .whiteboard JSON. Usage: python layout_score.py <file>..."""
import base64, json, math, re, sys, urllib.parse, zlib
from xml.etree import ElementTree as ET
from collections import defaultdict


def pages(path):
    root = ET.parse(path).getroot()
    for d in root.iter("diagram"):
        model = d.find("mxGraphModel")
        if model is None and (d.text or "").strip():
            raw = base64.b64decode(d.text.strip())
            xml = urllib.parse.unquote(zlib.decompress(raw, -15).decode("utf-8"))
            model = ET.fromstring(xml)
        if model is not None:
            yield d.get("name") or d.get("id"), model


def cells(model):
    out = {}
    for el in model.iter():
        if el.tag in ("UserObject", "object"):
            c = el.find("mxCell")
            if c is None:
                continue
            cid = el.get("id")
            out[cid] = (c, el.get("label") or el.get("value") or "")
        elif el.tag == "mxCell" and el.get("id"):
            out[el.get("id")] = (el, el.get("value") or "")
    return out


def style_of(c):
    s = {}
    for part in (c.get("style") or "").split(";"):
        if "=" in part:
            k, v = part.split("=", 1)
            s[k] = v
        elif part:
            s[part] = "1"
    return s


def score_drawio_page(model):
    cs = cells(model)
    geo, parent, verts, edges = {}, {}, {}, {}
    for cid, (c, label) in cs.items():
        parent[cid] = c.get("parent")
        g = c.find("mxGeometry")
        if c.get("vertex") == "1" and g is not None:
            geo[cid] = (float(g.get("x", 0)), float(g.get("y", 0)), float(g.get("width", 0)), float(g.get("height", 0)))
        elif c.get("edge") == "1":
            edges[cid] = c
    absb = {}

    def absolute(cid, depth=0):
        if cid in absb:
            return absb[cid]
        x, y, w, h = geo[cid]
        p = parent.get(cid)
        if p in geo and depth < 50:
            px, py, _, _ = absolute(p, depth + 1)
            x, y = x + px, y + py
        absb[cid] = (x, y, w, h)
        return absb[cid]

    for cid in geo:
        absolute(cid)
    # Vertices that matter: skip zero-size and pure-text labels inside a parent vertex (card rows).
    for cid, b in absb.items():
        c = cs[cid][0]
        st = style_of(c)
        if b[2] <= 0 or b[3] <= 0:
            continue
        verts[cid] = b

    def ancestors(cid):
        out = set()
        p = parent.get(cid)
        while p in geo:
            out.add(p)
            p = parent.get(p)
        return out

    anc = {cid: ancestors(cid) for cid in verts}

    def contains(a, b, slack=1):
        return a[0] - slack <= b[0] and a[1] - slack <= b[1] and a[0] + a[2] + slack >= b[0] + b[2] and a[1] + a[3] + slack >= b[1] + b[3]

    # top-level-ish shapes: those whose parent is not a vertex (cards, containers); child rows of a card are skipped
    tops = [cid for cid in verts if not (parent.get(cid) in geo and not style_of(cs[parent[cid]][0]).get("swimlane") and not style_of(cs[parent[cid]][0]).get("container"))]
    tops = [cid for cid in verts if parent.get(cid) not in verts or "swimlane" in (cs[parent[cid]][0].get("style") or "") or "container=1" in (cs[parent[cid]][0].get("style") or "") or "group" in (cs[parent[cid]][0].get("style") or "")]
    # overlaps between shapes neither of which contains the other
    overlaps = 0
    overlap_area = 0.0
    items = sorted(tops, key=lambda c: verts[c][0])
    for i, a in enumerate(items):
        ax, ay, aw, ah = verts[a]
        for b in items[i + 1:]:
            bx, by, bw, bh = verts[b]
            if bx >= ax + aw:
                break
            ix = min(ax + aw, bx + bw) - max(ax, bx)
            iy = min(ay + ah, by + bh) - max(ay, by)
            if ix > 1 and iy > 1 and not contains(verts[a], verts[b]) and not contains(verts[b], verts[a]):
                overlaps += 1
                overlap_area += ix * iy

    def center(b):
        return (b[0] + b[2] / 2, b[1] + b[3] / 2)

    def anchor(b, st, pre):
        if pre + "X" in st and pre + "Y" in st:
            try:
                return (b[0] + float(st[pre + "X"]) * b[2], b[1] + float(st[pre + "Y"]) * b[3])
            except ValueError:
                pass
        return center(b)

    paths = {}
    for eid, c in edges.items():
        st = style_of(c)
        s, t = c.get("source"), c.get("target")
        g = c.find("mxGeometry")
        pts = []
        if g is not None:
            for p in g.iter("mxPoint"):
                if p.get("as") == "sourcePoint" and s not in absb:
                    pts.insert(0, (float(p.get("x", 0)), float(p.get("y", 0))))
            arr = g.find("Array")
            way = [(float(p.get("x", 0)), float(p.get("y", 0))) for p in arr.iter("mxPoint")] if arr is not None else []
        else:
            way = []
        start = anchor(absb[s], st, "exit") if s in absb else (pts[0] if pts else None)
        end = None
        if t in absb:
            end = anchor(absb[t], st, "entry")
        elif g is not None:
            for p in g.iter("mxPoint"):
                if p.get("as") == "targetPoint":
                    end = (float(p.get("x", 0)), float(p.get("y", 0)))
        if start is None or end is None:
            continue
        # waypoints of an edge inside a container are relative to the edge's parent
        p = parent.get(eid)
        if p in absb:
            way = [(x + absb[p][0], y + absb[p][1]) for x, y in way]
        pts_all = [start] + way + [end]
        if st.get("edgeStyle", "").startswith("orthogonal") or st.get("edgeStyle") == "elbowEdgeStyle":
            vexit = st.get("exitY") in ("0", "1", "0.0", "1.0")
            ventry = st.get("entryY") in ("0", "1", "0.0", "1.0")
            out = [pts_all[0]]
            n = len(pts_all)
            for i in range(1, n):
                a, b = out[-1], pts_all[i]
                if abs(a[0] - b[0]) > 0.5 and abs(a[1] - b[1]) > 0.5:
                    if i == n - 1:
                        corner = (b[0], a[1]) if ventry else (a[0], b[1])
                    elif i == 1:
                        corner = (a[0], b[1]) if vexit else (b[0], a[1])
                    else:
                        corner = (b[0], a[1])
                    out.append(corner)
                out.append(b)
            pts_all = out
        paths[eid] = (s, t, pts_all, len(way))

    def segs(path):
        return [(path[i], path[i + 1]) for i in range(len(path) - 1)]

    def cross(p1, p2, p3, p4):
        def o(a, b, c):
            v = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            return 0 if abs(v) < 1e-9 else (1 if v > 0 else -1)
        if p1 in (p3, p4) or p2 in (p3, p4):
            return False
        return o(p1, p2, p3) * o(p1, p2, p4) < 0 and o(p3, p4, p1) * o(p3, p4, p2) < 0

    def seg_hits_box(a, b, box, inset=2):
        x0, y0, x1, y1 = box[0] + inset, box[1] + inset, box[0] + box[2] - inset, box[1] + box[3] - inset
        if x1 <= x0 or y1 <= y0:
            return False
        # Liang-Barsky clip
        dx, dy = b[0] - a[0], b[1] - a[1]
        t0, t1 = 0.0, 1.0
        for p, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
            if p == 0:
                if q < 0:
                    return False
            else:
                r = q / p
                if p < 0:
                    t0 = max(t0, r)
                else:
                    t1 = min(t1, r)
                if t0 > t1:
                    return False
        return t1 - t0 > 1e-6

    eids = list(paths)
    crossings = 0
    collinear = 0
    for i, e1 in enumerate(eids):
        s1 = segs(paths[e1][2])
        for e2 in eids[i + 1:]:
            for a in s1:
                for b in segs(paths[e2][2]):
                    if cross(a[0], a[1], b[0], b[1]):
                        crossings += 1
                    # collinear overlap > 10px on axis-aligned runs
                    if a[0][0] == a[1][0] == b[0][0] == b[1][0]:
                        lo = max(min(a[0][1], a[1][1]), min(b[0][1], b[1][1])); hi = min(max(a[0][1], a[1][1]), max(b[0][1], b[1][1]))
                        if hi - lo > 10: collinear += 1
                    elif a[0][1] == a[1][1] == b[0][1] == b[1][1]:
                        lo = max(min(a[0][0], a[1][0]), min(b[0][0], b[1][0])); hi = min(max(a[0][0], a[1][0]), max(b[0][0], b[1][0]))
                        if hi - lo > 10: collinear += 1
    through = 0
    for eid, (s, t, path, _) in paths.items():
        skip = {s, t} | anc.get(s, set()) | anc.get(t, set())
        for cid in tops:
            if cid in skip:
                continue
            b = verts[cid]
            # skip containers that hold the edge's ends
            if (s in absb and contains(b, absb[s])) or (t in absb and contains(b, absb[t])):
                continue
            if any(seg_hits_box(a, c, b) for a, c in segs(path)):
                through += 1
    reentry = 0
    for eid, (s, t, path, _) in paths.items():
        ss = segs(path)
        mids = ss[1:-1]
        for end_id in (s, t):
            if end_id in absb and any(seg_hits_box(a, c, absb[end_id], inset=4) for a, c in mids):
                reentry += 1
    lengths = [sum(math.dist(p[i], p[i + 1]) for i in range(len(p) - 1)) for _, _, p, _ in paths.values()]
    bends = sum(max(len(p) - 2, 0) for _, _, p, _ in paths.values())
    if verts:
        xs = [b[0] for b in verts.values()] + [b[0] + b[2] for b in verts.values()]
        ys = [b[1] for b in verts.values()] + [b[1] + b[3] for b in verts.values()]
        W, H = max(xs) - min(xs), max(ys) - min(ys)
    else:
        W = H = 0
    mean = sum(lengths) / len(lengths) if lengths else 0
    cv = (math.sqrt(sum((l - mean) ** 2 for l in lengths) / len(lengths)) / mean) if lengths and mean else 0
    return dict(shapes=len(tops), edges=len(paths), node_overlaps=overlaps, overlap_area=round(overlap_area),
                edge_crossings=crossings, edge_collinear_runs=collinear, edges_through_shapes=through, edges_reentering_own_card=reentry,
                bends=bends, bends_per_edge=round(bends / len(paths), 2) if paths else 0,
                width=round(W), height=round(H), aspect=round(W / H, 2) if H else 0,
                edge_len_mean=round(mean), edge_len_cv=round(cv, 2))


def score_whiteboard(path):
    d = json.load(open(path, encoding="utf-8"))
    els = d["elements"]
    shapes = {k: e for k, e in els.items() if all(n in e for n in ("x", "y", "w", "h"))}
    kinds = defaultdict(int)
    for e in els.values():
        kinds[e.get("type")] += 1
    def contains(a, b):
        return a["x"] <= b["x"] and a["y"] <= b["y"] and a["x"] + a["w"] >= b["x"] + b["w"] and a["y"] + a["h"] >= b["y"] + b["h"]
    items = sorted(shapes.values(), key=lambda e: e["x"])
    ov = 0
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if b["x"] >= a["x"] + a["w"]:
                break
            ix = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            iy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if ix > 1 and iy > 1 and not contains(a, b) and not contains(b, a):
                ov += 1
    xs = [e["x"] for e in items] + [e["x"] + e["w"] for e in items]
    ys = [e["y"] for e in items] + [e["y"] + e["h"] for e in items]
    W, H = (max(xs) - min(xs), max(ys) - min(ys)) if items else (0, 0)
    return dict(kinds=dict(kinds), shapes=len(items), node_overlaps=ov, width=round(W), height=round(H), aspect=round(W / H, 2) if H else 0)


if __name__ == "__main__":
    for f in sys.argv[1:]:
        if f.endswith(".whiteboard"):
            print(f, json.dumps(score_whiteboard(f)))
            continue
        for name, model in pages(f):
            print(f, "|", name, json.dumps(score_drawio_page(model)))
