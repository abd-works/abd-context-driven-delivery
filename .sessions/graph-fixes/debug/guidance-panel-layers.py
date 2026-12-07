"""Draw the Guidance Panel's rules and master panel in the three layers of cdd-architecture, on a grid:
one row for each domain object, its application view on the left, the generated type-safe client in the middle,
the Python object on the right, so every call runs straight across its row and every containment straight down."""
import sys
from xml.sax.saxutils import escape

OUT = sys.argv[1]
PY, GEN, VIEW, PAGE = "#d5e8d4", "#dae8fc", "#fff2cc", "#ffe6cc"
STROKE = {PY: "#82b366", GEN: "#6c8ebf", VIEW: "#d6b656", PAGE: "#d79b00"}
COL_GAP, ROW_GAP, TOP = 90, 70, 110


class Page:
    def __init__(self, name, columns, lanes):
        self.name, self.columns, self.lanes = name, columns, lanes  # lanes: (title, note, fill, [columns])
        self.boxes, self.edges = {}, []

    def box(self, key, col, row, name, stereo, fields, ops, fill):
        rows = ([f"<i>«{escape(stereo)}»</i>"] if stereo else []) + [f"<b>{escape(name)}</b>"]
        value = "<div style='text-align:center'>" + "<br>".join(rows) + "</div>"
        if fields:
            value += "<hr>" + "<br>".join(escape(f) for f in fields)
        if ops:
            value += "<hr>" + "<br>".join(escape(o) for o in ops)
        lines = [name, stereo or "", *fields, *ops]
        w = int(6.4 * max(len(l) for l in lines) + 30)
        h = 22 + 16 * (len(rows) + len(fields) + len(ops)) + (12 if fields else 0) + (12 if ops else 0)
        self.boxes[key] = dict(col=col, row=row, value=value, w=w, h=h, fill=fill)

    def edge(self, src, dst, label, kind, ports=""):
        self.edges.append((src, dst, label, kind, ports))

    def xml(self, pid):
        widths = {c: max([b["w"] for b in self.boxes.values() if b["col"] == c] or [200]) for c in self.columns}
        nrows = max(b["row"] for b in self.boxes.values()) + 1
        heights = [max([b["h"] for b in self.boxes.values() if b["row"] == r] or [40]) for r in range(nrows)]
        xs, x = {}, 40
        for c in self.columns:
            xs[c] = x
            x += widths[c] + COL_GAP
        ys, y = [], TOP
        for h in heights:
            ys.append(y)
            y += h + ROW_GAP
        bottom = y
        cells = []
        for i, (title, note, fill, cols) in enumerate(self.lanes):
            lx = xs[cols[0]] - 25
            lw = xs[cols[-1]] + widths[cols[-1]] + 25 - lx
            label = f"<b style='font-size:15px'>{escape(title)}</b><br><i>{escape(note)}</i>"
            cells.append(f'<mxCell id="lane{i}" value="{escape(label)}" style="rounded=1;arcSize=1;whiteSpace=wrap;html=1;verticalAlign=top;'
                         f'fillColor={fill};opacity=30;strokeColor={STROKE[fill]};dashed=1;" vertex="1" parent="1">'
                         f'<mxGeometry x="{lx}" y="20" width="{lw}" height="{bottom - 20}" as="geometry"/></mxCell>')
        for key, b in self.boxes.items():
            cells.append(f'<mxCell id="{key}" value="{escape(b["value"])}" style="rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;'
                         f'spacingLeft=6;fontSize=11;fillColor={b["fill"]};strokeColor={STROKE[b["fill"]]};" vertex="1" parent="1">'
                         f'<mxGeometry x="{xs[b["col"]]}" y="{ys[b["row"]]}" width="{widths[b["col"]]}" height="{heights[b["row"]]}" as="geometry"/></mxCell>')
        styles = {
            "call": "endArrow=open;endFill=0;dashed=1;",
            "extends": "endArrow=block;endFill=0;endSize=12;",
            "owns": "startArrow=diamondThin;startFill=1;startSize=14;endArrow=open;endFill=0;",
            "holds": "endArrow=open;endFill=0;",
            "mcp": "endArrow=open;endFill=0;strokeWidth=2;strokeColor=#b85450;fontColor=#b85450;",
        }
        for i, (src, dst, label, kind, ports) in enumerate(self.edges):
            cells.append(f'<mxCell id="e{i}" value="{escape(label)}" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontSize=10;'
                         f'labelBackgroundColor=#ffffff;{styles[kind]}{ports}" edge="1" parent="1" source="{src}" target="{dst}">'
                         f'<mxGeometry relative="1" as="geometry"/></mxCell>')
        return (f'<diagram id="{pid}" name="{escape(self.name)}"><mxGraphModel grid="1" gridSize="10" page="0"><root>'
                f'<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(cells) + "</root></mxGraphModel></diagram>")


def across(y=0.5):
    return f"exitX=1;exitY={y};entryX=0;entryY={y};"


def down(x=0.5):
    return f"exitX={x};exitY=1;entryX={x};entryY=0;"


def up(x=0.5):
    return f"exitX={x};exitY=0;entryX={x};entryY=1;"


# ---------------------------------------------------------------- page 1: Rules and RulesCollection
p = Page("Rules and RulesCollection", ["V", "C", "P1", "P2"], [
    ("Application views", "space/guidance_panel/app/ · written by hand once, started from the generated view, kept", VIEW, ["V"]),
    ("Generated type-safe client", "written by the installer from the Python, never edited · calls the object's own MCP tool", GEN, ["C"]),
    ("Python domain", "harness/guidance · every rule, decision and piece of state", PY, ["P1", "P2"]),
])
p.box("reading", "P1", 0, "PracticeReading", "", ["+ graph: the session's knowledge graph"], ["+ show_rules(slugs_off)", "+ violations_of(rules): int"], PY)
p.box("guidance", "P2", 0, "Guidance", "AgentToolSet", ["+ name: str"], ["+ rules(): RulesCollection"], PY)
p.box("app", "C", 1, "AppClientGenerated", "generated client", ["+ name · status"], ["+ open()  MCP app.open", "   opens the Violations window,", "   which shows the full report"], GEN)
p.box("practice", "P1", 1, "PracticeGuidance : Guidance", "", ["+ fidelities: GuidanceCollection", "+ reading: PracticeReading", "+ rules_off: set[str]  (this session)"],
      ["+ rules(): RulesCollection  (shared rules)", "+ turn_rules(slugs, is_on)", "   → reading.show_rules"], PY)
p.box("fidelity", "P2", 1, "FidelityGuidance : Guidance", "", ["+ name: str"], ["+ rules(): RulesCollection  (its own rules)"], PY)
p.box("rules-view", "V", 2, "RulesCollectionView", "application view", ["+ client: RulesCollectionClientGenerated", "+ violations: AppClientGenerated"],
      ["+ render(): Element", "   useRulesCollection(client)", "   Rules switch → client.turnOn(isOn)", "   count → violations.open()", "   one RuleView per rule",
       "   started from RulesCollectionViewGenerated"], VIEW)
p.box("rules-client", "C", 2, "RulesCollectionClientGenerated", "generated client", ["+ practiceKey · fidelityName", "+ rules: RuleData[]", "+ isOn: boolean", "+ violationCount: number"],
      ["+ turnOn(isOn): this"], GEN)
p.box("rules", "P1", 2, "RulesCollection", "@language_adapter · @identity(session, practice, fidelity)",
      ["+ practice_key · fidelity_name  @data_field", "+ rules: list[Rule]  @data_field", "+ is_on: bool  @data_field", "+ violation_count: int  @data_field"],
      ["+ turn_on(is_on)  @mcp rules-collection.turn_on", "   → owner practice.turn_rules", "+ inject_rules(payload)  skips rules off"], PY)
p.box("rule-view", "V", 3, "RuleView", "application view", ["+ client: RuleClientGenerated"],
      ["+ render(): Element", "   useRule(client)", "   switch → client.turnOn(isOn)", "   started from RuleViewGenerated"], VIEW)
p.box("rule-client", "C", 3, "RuleClientGenerated", "generated client", ["+ slug · body", "+ isOn: boolean"], ["+ turnOn(isOn): this"], GEN)
p.box("rule", "P1", 3, "Rule", "@language_adapter · @identity(session, practice, fidelity, slug)",
      ["+ slug · body  @data_field", "+ is_on: bool  @data_field"], ["+ turn_on(is_on)  @mcp rule.turn_on", "   → practice.turn_rules"], PY)

p.edge("rules-view", "rules-client", "holds", "holds", across(0.3))
p.edge("rules-client", "rules", "MCP rules-collection.turn_on", "mcp", across(0.3))
p.edge("rule-view", "rule-client", "holds", "holds", across(0.3))
p.edge("rule-client", "rule", "MCP rule.turn_on", "mcp", across(0.3))
p.edge("rules-view", "rule-view", "one per rule", "owns", down(0.3))
p.edge("rules-view", "app", "count opens", "call", "exitX=0.8;exitY=0;entryX=0;entryY=0.5;")
p.edge("practice", "reading", "reading", "owns", up(0.3))
p.edge("practice", "guidance", "", "extends", "exitX=1;exitY=0.15;entryX=0.2;entryY=1;")
p.edge("fidelity", "guidance", "", "extends", up(0.7))
p.edge("practice", "fidelity", "fidelities", "owns", across(0.6))
p.edge("practice", "rules", "rules (shared)", "owns", down(0.3))
p.edge("fidelity", "rules", "rules (its own)", "owns", "exitX=0.5;exitY=1;entryX=1;entryY=0.5;")
p.edge("rules", "rule", "rules", "owns", down(0.3))
page1 = p

# ---------------------------------------------------------------- page 2: Guidance Panel (master)
q = Page("Guidance Panel (master)", ["V0", "V1", "CP", "C", "P"], [
    ("Application views", "space/guidance_panel/app/ and each package's app/ · written by hand once, kept", VIEW, ["V0", "V1", "CP"]),
    ("Generated type-safe clients", "written by the installer from the Python, never edited", GEN, ["C"]),
    ("Python domain", "space/session · space/session/practices · harness/guidance", PY, ["P"]),
])
q.box("panelview", "V0", 0, "GuidancePanelView", "application view · the master panel", ["+ panel: GuidancePanel"],
      ["+ render(): session, git, guidance selection,", "   chat, apps, version, then the failures"], VIEW)
q.box("panel", "V1", 0, "GuidancePanel", "application", ["+ window: PanelWindow (kind, title)", "+ session: SessionClientGenerated", "+ guidance: GuidanceSelectionClient", "+ windows: WindowsClientGenerated"],
      ["+ open(): joins the hub, starts following", "+ close(): leaves the hub"], VIEW)
q.box("windows", "CP", 0, "WindowsClientGenerated", "generated client", [], ["+ join · leave  MCP windows.join / leave", "+ publish(topic, payload)  MCP windows.publish", "   selection: nodeIds, files", "   filter: node_types, relationships, overlays"], GEN)
q.box("session-client", "C", 0, "SessionClientGenerated", "generated client", ["+ name · branch · worktree"], ["+ guidanceSelection(): GuidanceSelectionData"], GEN)
q.box("session", "P", 0, "Session", "@language_adapter · @identity(session_file)", ["+ name · branch · worktree  @data_field"], ["+ guidance_selection()  @mcp"], PY)

q.box("sel-view", "V1", 1, "GuidanceSelectionView", "application view", ["+ selection: GuidanceSelectionClient"], ["+ render(): one view per practice", "   and pattern, stage, format group"], VIEW)
q.box("sel-page", "CP", 1, "GuidanceSelectionClient", "application · page-only subclass", ["+ window: PanelWindow"], ["+ follow(): after(version) while the window is open", "   publishes nothing: every window reads", "   the selection from the session"], PAGE)
q.box("sel-client", "C", 1, "GuidanceSelectionClientGenerated", "generated client", ["+ version", "+ stages · practices · formats"], ["+ after(version): this"], GEN)
q.box("selection", "P", 1, "GuidanceSelection", "@language_adapter · @identity(session)", ["+ version  @data_field", "+ practices: list[PracticeSessionOutput]  @data_field"], ["+ after(version)  @mcp guidance-selection.after"], PY)

q.box("pso-view", "V1", 2, "PracticeSessionOutputView", "application view", ["+ client: PracticeSessionOutputClientGenerated"], ["+ render(): dot → client.enable", "   one FidelitySessionOutputView per fidelity", "   RulesCollectionView (shared rules)"], VIEW)
q.box("pso-client", "C", 2, "PracticeSessionOutputClientGenerated", "generated client", ["+ name · colour · enabled", "+ fidelityOutputs · rules"], ["+ enable(isEnabled): this"], GEN)
q.box("pso", "P", 2, "PracticeSessionOutput", "@language_adapter · @identity(session_file, name)", ["+ enabled  @data_field", "+ fidelity_outputs  @data_field", "+ rules: RulesCollection  @data_field"], ["+ enable(is_enabled)  @mcp practice-session-output.enable"], PY)

q.box("fso-view", "V1", 3, "FidelitySessionOutputView", "application view", ["+ client: FidelitySessionOutputClientGenerated"], ["+ render(): button → client.select", "   RulesCollectionView (its own rules)"], VIEW)
q.box("fso-client", "C", 3, "FidelitySessionOutputClientGenerated", "generated client", ["+ name · isEnabled · rules"], ["+ select(isSelected): this"], GEN)
q.box("fso", "P", 3, "FidelitySessionOutput", "@language_adapter · @identity(session_file, practice_name, name)", ["+ is_enabled  @data_field", "+ rules: RulesCollection  @data_field"], ["+ select(is_selected)  @mcp fidelity-session-output.select"], PY)

q.box("rules-view", "V1", 4, "RulesCollectionView", "application view · see the Rules page", ["+ client: RulesCollectionClientGenerated"], ["+ render(): switch, count, one RuleView per rule"], VIEW)
q.box("rules-client", "C", 4, "RulesCollectionClientGenerated", "generated client", ["+ rules · isOn · violationCount"], ["+ turnOn(isOn): this"], GEN)
q.box("rules", "P", 4, "RulesCollection", "see the Rules page", ["+ rules: list[Rule]  @data_field"], ["+ turn_on(is_on)  @mcp rules-collection.turn_on"], PY)

q.edge("panelview", "panel", "panel", "holds", across(0.3))
q.edge("panel", "windows", "windows", "holds", across(0.3))
q.edge("panel", "session-client", "session", "holds", "exitX=0.5;exitY=0;entryX=0.5;entryY=0;")
q.edge("panel", "sel-page", "guidance", "holds", "exitX=1;exitY=0.85;entryX=0;entryY=0.2;")
q.edge("panelview", "sel-view", "draws", "owns", "exitX=0.85;exitY=1;entryX=0;entryY=0.5;")
q.edge("sel-view", "sel-page", "holds", "holds", across(0.6))
q.edge("sel-page", "sel-client", "", "extends", across(0.5))
q.edge("sel-view", "pso-view", "one per practice", "owns", down(0.3))
q.edge("pso-view", "fso-view", "one per fidelity", "owns", down(0.3))
q.edge("fso-view", "rules-view", "its own rules", "owns", down(0.3))
q.edge("pso-view", "rules-view", "shared rules", "owns", "exitX=0;exitY=0.8;entryX=0;entryY=0.3;")
for view, client in (("pso-view", "pso-client"), ("fso-view", "fso-client"), ("rules-view", "rules-client")):
    q.edge(view, client, "holds", "holds", across(0.3))
for client, obj, tool in (("session-client", "session", "MCP session.guidance_selection"), ("sel-client", "selection", "MCP guidance-selection.after"),
                          ("pso-client", "pso", "MCP practice-session-output.enable"), ("fso-client", "fso", "MCP fidelity-session-output.select"),
                          ("rules-client", "rules", "MCP rules-collection.turn_on")):
    q.edge(client, obj, tool, "mcp", across(0.3))
q.edge("session", "selection", "guidance", "owns", down(0.3))
q.edge("selection", "pso", "practices", "owns", down(0.3))
q.edge("pso", "fso", "fidelity_outputs", "owns", down(0.3))
q.edge("fso", "rules", "rules (its own)", "holds", down(0.3))
q.edge("pso", "rules", "rules (shared)", "holds", "exitX=1;exitY=0.8;entryX=1;entryY=0.3;")

open(OUT, "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?><mxfile host="app.diagrams.net">'
                                       + page1.xml("rules") + q.xml("panel") + "</mxfile>")
print("written", OUT)
