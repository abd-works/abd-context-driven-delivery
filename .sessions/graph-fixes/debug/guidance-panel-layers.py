"""Draw the Guidance Panel's rules and master panel in the three layers of cdd-architecture:
the Python domain, the type-safe language adapter the installer generates from it, and the application's own views."""
import sys
from xml.sax.saxutils import escape

OUT = sys.argv[1]

PY, GEN, VIEW, PAGEONLY = "#d5e8d4", "#dae8fc", "#fff2cc", "#ffe6cc"
STROKE = {PY: "#82b366", GEN: "#6c8ebf", VIEW: "#d6b656", PAGEONLY: "#d79b00"}


class Page:
    def __init__(self, name):
        self.name, self.cells, self.n = name, [], 0
        self.lanes, self.boxes = [], []

    def id(self, base):
        self.n += 1
        return f"{base}-{self.n}"

    def lane(self, title, x, y, w, h, fill, note):
        self.lanes.append(dict(id=self.id("lane"), title=title, note=note, x=x, w=w, fill=fill))

    def box(self, key, name, stereo, fields, ops, x, y, w, fill, path=""):
        rows = [f"<b>{escape(name)}</b>"]
        if stereo:
            rows.insert(0, f"<i>«{escape(stereo)}»</i>")
        if path:
            rows.append(f"<span style='font-size:9px;color:#555'>{escape(path)}</span>")
        head = "<div style='text-align:center'>" + "<br>".join(rows) + "</div>"
        body = ""
        if fields:
            body += "<hr>" + "<br>".join(escape(f) for f in fields)
        if ops:
            body += "<hr>" + "<br>".join(escape(o) for o in ops)
        lines = [name, stereo, path, *fields, *ops]
        h = 20 + 16 * (len(rows) + len(fields) + len(ops)) + (12 if fields else 0) + (12 if ops else 0)
        w = int(max(w, 6.6 * max(len(l) for l in lines if l) + 30))
        self.boxes.append(dict(id=key, value=head + body, x=x, y=y, w=w, h=h, fill=fill))
        return y + h

    def edge(self, src, dst, label, kind="call"):
        style = {
            "call": "endArrow=open;endFill=0;dashed=1;",
            "extends": "endArrow=block;endFill=0;",
            "owns": "startArrow=diamondThin;startFill=1;endArrow=open;endFill=0;",
            "holds": "endArrow=open;endFill=0;",
            "mcp": "endArrow=open;endFill=0;strokeWidth=2;strokeColor=#b85450;fontColor=#b85450;",
            "start": "endArrow=open;endFill=0;dashed=1;dashPattern=1 4;strokeColor=#999999;fontColor=#777777;",
        }[kind]
        cid = self.id("e")
        self.cells.append(
            f'<mxCell id="{cid}" value="{escape(label)}" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontSize=10;'
            f'labelBackgroundColor=#ffffff;{style}" edge="1" parent="1" source="{src}" target="{dst}">'
            f'<mxGeometry relative="1" as="geometry"/></mxCell>')

    def layout(self):
        cells = []
        lane_x = 20
        bottom = 0
        for lane in sorted(self.lanes, key=lambda l: l["x"]):
            mine = [b for b in self.boxes if lane["x"] <= b["x"] < lane["x"] + lane["w"]]
            cols = sorted({b["x"] for b in mine})
            x = lane_x + 20
            for c in cols:
                col = sorted([b for b in mine if b["x"] == c], key=lambda b: b["y"])
                y = 100
                for b in col:
                    b["nx"], b["ny"] = x, y
                    y += b["h"] + 40
                bottom = max(bottom, y)
                x += max(b["w"] for b in col) + 60
            lane["nx"], lane["nw"] = lane_x, x - lane_x - 40
            lane_x = x + 20
        for lane in self.lanes:
            label = f"<b style='font-size:15px'>{escape(lane['title'])}</b><br><i>{escape(lane['note'])}</i>"
            cells.append(f'<mxCell id="{lane["id"]}" value="{escape(label)}" style="rounded=1;arcSize=2;whiteSpace=wrap;html=1;verticalAlign=top;align=center;'
                         f'fillColor={lane["fill"]};opacity=35;strokeColor={STROKE[lane["fill"]]};dashed=1;fontColor=#000000;" vertex="1" parent="1">'
                         f'<mxGeometry x="{lane["nx"]}" y="20" width="{lane["nw"]}" height="{bottom}" as="geometry"/></mxCell>')
        for b in self.boxes:
            cells.append(f'<mxCell id="{b["id"]}" value="{escape(b["value"])}" style="rounded=0;whiteSpace=wrap;html=1;align=left;verticalAlign=top;'
                         f'spacingLeft=6;spacingTop=2;fontSize=11;fillColor={b["fill"]};strokeColor={STROKE[b["fill"]]};" vertex="1" parent="1">'
                         f'<mxGeometry x="{b["nx"]}" y="{b["ny"]}" width="{b["w"]}" height="{b["h"]}" as="geometry"/></mxCell>')
        return cells

    def xml(self, pid):
        self.cells = self.layout() + self.cells
        return (f'<diagram id="{pid}" name="{escape(self.name)}"><mxGraphModel dx="1600" dy="900" grid="1" gridSize="10" '
                f'page="0" math="0" shadow="0"><root><mxCell id="0"/><mxCell id="1" parent="0"/>'
                + "".join(self.cells) + "</root></mxGraphModel></diagram>")


LANE_PY = "Python domain: every rule, decision and piece of state"
LANE_GEN = "Generated type-safe language adapter: the installer writes it from the Python, never edited"
LANE_VIEW = "Application views: written once in the application's source, started from the generated view, kept"

# ---------------------------------------------------------------- page 1: rules
p = Page("Rules and RulesCollection")
p.lane("Python domain", 20, 20, 520, 1260, PY, "harness/guidance · rule.py, guidance.py")
p.lane("Generated language adapter", 580, 20, 900, 1260, GEN, ".claude/language-adapters/typescript/harness/guidance/ · rule.ts, rules-collection.ts, *-views.tsx")
p.lane("Application views", 1520, 20, 420, 1260, VIEW, "space/guidance_panel/app/ · written by hand, never regenerated")

y = p.box("py-guidance", "Guidance", "AgentToolSet", ["+ name: str", "+ listed_rules: list[Rule]"], ["+ rules(): RulesCollection"], 40, 80, 230, PY)
y = p.box("py-practice", "PracticeGuidance : Guidance", "", ["+ fidelities: GuidanceCollection", "+ reading: PracticeReading", "+ rules_off: set[str]  (this session)"],
          ["+ rules(): RulesCollection  (shared rules)", "+ turn_rules(slugs, is_on)"], 40, 210, 280, PY)
p.box("py-fidelity", "FidelityGuidance : Guidance", "", ["+ name: str", "+ practice_guidance: PracticeGuidance"], ["+ rules(): RulesCollection  (its own rules)"], 290, 80, 230, PY)
p.box("py-reading", "PracticeReading", "", ["+ graph: the session's knowledge graph"], ["+ show_rules(slugs_off)", "+ violations_of(rules): int"], 290, 230, 230, PY)
p.box("py-rules", "RulesCollection", "@language_adapter · @identity(session, practice, fidelity)",
      ["+ practice_key: str  @data_field", "+ fidelity_name: str  @data_field", "+ rules: list[Rule]  @data_field", "+ is_on: bool  @data_field",
       "+ violation_count: int  @data_field", "+ applies_to: AppliesTo"],
      ["+ load(session, practice, fidelity): RulesCollection", "+ turn_on(is_on): RulesCollection  @mcp rules-collection.turn_on",
       "+ inject_rules(payload)  @hook, skips rules off", "+ validate(): str"], 40, 440, 480, PY, "harness/guidance/rule.py")
p.box("py-rule", "Rule", "@language_adapter · @identity(session, practice, fidelity, slug)",
      ["+ slug: str  @data_field", "+ body: str  @data_field", "+ is_on: bool  @data_field"],
      ["+ load(session, practice, fidelity, slug): Rule", "+ turn_on(is_on): Rule  @mcp rule.turn_on", "+ validate(): str"], 40, 790, 480, PY, "harness/guidance/rule.py")

p.edge("py-practice", "py-guidance", "", "extends")
p.edge("py-fidelity", "py-guidance", "", "extends")
p.edge("py-practice", "py-fidelity", "fidelities", "owns")
p.edge("py-practice", "py-rules", "rules (shared)", "owns")
p.edge("py-fidelity", "py-rules", "rules (its own)", "owns")
p.edge("py-rules", "py-rule", "rules", "owns")
p.edge("py-practice", "py-reading", "reading", "owns")
p.edge("py-rules", "py-practice", "turn_on → turn_rules", "call")
p.edge("py-rule", "py-practice", "turn_on → turn_rules", "call")
p.edge("py-practice", "py-reading", "show_rules", "call")

# generated: RulesCollection
p.box("ts-rules-data", "RulesCollectionData", "interface", ["practice_key: string", "fidelity_name: string", "rules: RuleData[]", "is_on: boolean", "violation_count: number"], [], 600, 80, 200, GEN)
p.box("ts-rules", "RulesCollection", "generated base · nothing uses it directly", ["#state: RulesCollectionData", "+ practiceKey · fidelityName", "+ rules: RuleData[]", "+ isOn · violationCount"],
      ["# changed(data): this", "+ onChanged(listener)"], 830, 80, 270, GEN, "rules-collection.ts · browser and server")
p.box("ts-rules-client", "RulesCollectionClientGenerated", "generated · browser", ["# api: CddApi"],
      ["+ named(api, session, practice, fidelity)", "+ turnOn(isOn): this", "   POST /rules-collection/:session/:practice/:fidelity/turn-on"], 600, 330, 330, GEN)
p.box("ts-rules-routes", "rulesCollectionRoutes", "generated · server", [], ["/rules-collection/:session/:practice/:fidelity/turn-on", "   reads the body against the tool's schema"], 960, 330, 300, GEN)
p.box("ts-rules-adapter", "RulesCollectionAdapter", "generated · server", ["# cdd: CddConnection"],
      ["+ fromRequest(cdd, request)", "+ turnOn(isOn): this", "   cdd.call('rules-collection.turn_on', {session, practice, fidelity, is_on})"], 960, 480, 470, GEN)
p.box("ts-rules-hook", "useRulesCollection(client)", "generated · browser", [], ["re-renders a view when the client takes on new state"], 600, 480, 330, GEN, "rules-collection-views.tsx")
p.box("ts-rules-viewgen", "RulesCollectionViewGenerated", "generated starting point · never deployed as is", ["fields: rules, isOn (input turnOn edits), violationCount (read-only)"], [], 600, 590, 330, GEN, "rules-collection-views.tsx")

# generated: Rule
p.box("ts-rule-data", "RuleData", "interface", ["slug: string", "body: string", "is_on: boolean"], [], 600, 760, 200, GEN)
p.box("ts-rule", "Rule", "generated base · nothing uses it directly", ["#state: RuleData", "+ slug · body · isOn"], ["# changed(data): this", "+ onChanged(listener)"], 830, 760, 270, GEN, "rule.ts")
p.box("ts-rule-client", "RuleClientGenerated", "generated · browser", ["# api: CddApi"], ["+ named(api, session, practice, fidelity, slug)", "+ turnOn(isOn): this", "   POST /rule/:session/:practice/:fidelity/:slug/turn-on"], 600, 960, 330, GEN)
p.box("ts-rule-routes", "ruleRoutes", "generated · server", [], ["/rule/:session/:practice/:fidelity/:slug/turn-on"], 960, 960, 300, GEN)
p.box("ts-rule-adapter", "RuleAdapter", "generated · server", ["# cdd: CddConnection"], ["+ fromRequest(cdd, request)", "+ turnOn(isOn): this", "   cdd.call('rule.turn_on', {session, practice, fidelity, slug, is_on})"], 960, 1080, 470, GEN)
p.box("ts-rule-hook", "useRule(client) · RuleViewGenerated", "generated · browser", [], ["RuleViewGenerated: slug, body read-only; isOn the input turnOn edits"], 600, 1110, 330, GEN, "rule-views.tsx")
p.box("ts-cdd", "CddConnection", "generated once per install · server", [], ["+ call(tool, args): data", "knows no tool by name"], 1190, 650, 240, GEN, "cdd-connection.ts")

p.edge("ts-rules", "ts-rules-data", "state", "holds")
p.edge("ts-rules-client", "ts-rules", "", "extends")
p.edge("ts-rules-adapter", "ts-rules", "", "extends")
p.edge("ts-rules-client", "ts-rules-routes", "POST turn-on", "call")
p.edge("ts-rules-routes", "ts-rules-adapter", "fromRequest(cdd, request).turnOn", "call")
p.edge("ts-rules-adapter", "ts-cdd", "call('rules-collection.turn_on')", "call")
p.edge("ts-rule", "ts-rule-data", "state", "holds")
p.edge("ts-rule-client", "ts-rule", "", "extends")
p.edge("ts-rule-adapter", "ts-rule", "", "extends")
p.edge("ts-rule-client", "ts-rule-routes", "POST turn-on", "call")
p.edge("ts-rule-routes", "ts-rule-adapter", "fromRequest(cdd, request).turnOn", "call")
p.edge("ts-rule-adapter", "ts-cdd", "call('rule.turn_on')", "call")
p.edge("ts-cdd", "py-rules", "MCP rules-collection.turn_on", "mcp")
p.edge("ts-cdd", "py-rule", "MCP rule.turn_on", "mcp")

# views
p.box("v-rules", "RulesCollectionView", "application view", ["+ client: RulesCollectionClientGenerated", "+ violations: AppClientGenerated"],
      ["+ render(): Element", "   useRulesCollection(client)", "   Rules switch → client.turnOn(isOn)", "   one RuleView per rule", "   count → violations.open()  (Violations window)"], 1540, 330, 380, VIEW)
p.box("v-rule", "RuleView", "application view", ["+ client: RuleClientGenerated"], ["+ render(): Element", "   useRule(client)", "   switch → client.turnOn(isOn)", "   body shown when opened"], 1540, 960, 380, VIEW)
p.box("v-app", "AppClientGenerated", "generated · browser", [], ["+ open(): opens the Violations window", "   which shows the full report"], 1540, 640, 380, GEN)

p.edge("v-rules", "ts-rules-client", "holds", "holds")
p.edge("v-rules", "ts-rules-hook", "use", "call")
p.edge("v-rules", "ts-rules-viewgen", "started from", "start")
p.edge("v-rules", "v-rule", "one per rule", "owns")
p.edge("v-rules", "v-app", "count opens", "call")
p.edge("v-rule", "ts-rule-client", "holds", "holds")
p.edge("v-rule", "ts-rule-hook", "started from · use", "start")
page1 = p

# ---------------------------------------------------------------- page 2: master panel
q = Page("Guidance Panel (master)")
q.lane("Python domain", 20, 20, 520, 1000, PY, "space/session · space/session/practices · harness/guidance")
q.lane("Generated language adapter", 580, 20, 620, 1000, GEN, "each client with its own routes and adapter, as on the Rules page")
q.lane("Application views", 1240, 20, 760, 1000, VIEW, "space/guidance_panel/app/ and each package's app/ · written by hand, kept")

q.box("py-session", "Session", "@language_adapter · @identity(session_file)", ["+ name · branch · worktree  @data_field", "+ guidance: GuidanceSelection"], ["+ guidance_selection(): GuidanceSelection  @mcp"], 40, 80, 480, PY, "space/session/session.py")
q.box("py-selection", "GuidanceSelection", "@language_adapter · @identity(session)", ["+ version: int  @data_field", "+ stages: list[StageSelection]  @data_field", "+ practices: list[PracticeSessionOutput]  @data_field", "+ formats: list[FormatGroup]  @data_field"],
      ["+ after(version): GuidanceSelection  @mcp guidance-selection.after"], 40, 230, 480, PY, "space/session/practices/guidance_selection.py")
q.box("py-pso", "PracticeSessionOutput", "@language_adapter · @identity(session_file, name)", ["+ name · short_name · colour · enabled  @data_field", "+ fidelity_outputs: list[FidelitySessionOutput]  @data_field", "+ rules: RulesCollection  @data_field", "+ guidance: PracticeGuidance"],
      ["+ enable(is_enabled)  @mcp practice-session-output.enable"], 40, 440, 480, PY, "space/session/practices/practice_session_output.py")
q.box("py-fso", "FidelitySessionOutput", "@language_adapter · @identity(session_file, practice_name, name)", ["+ name · is_enabled · chosen_formats  @data_field", "+ rules: RulesCollection  @data_field", "+ fidelity: FidelityGuidance"],
      ["+ select(is_selected)  @mcp fidelity-session-output.select"], 40, 650, 480, PY)
q.box("py-rules", "RulesCollection", "see the Rules page", ["+ rules: list[Rule]  @data_field"], ["+ turn_on(is_on)  @mcp rules-collection.turn_on"], 40, 840, 480, PY, "harness/guidance/rule.py")

q.edge("py-session", "py-selection", "guidance", "owns")
q.edge("py-selection", "py-pso", "practices", "owns")
q.edge("py-pso", "py-fso", "fidelity_outputs", "owns")
q.edge("py-pso", "py-rules", "rules (shared)", "holds")
q.edge("py-fso", "py-rules", "rules (its own)", "holds")

q.box("ts-session", "SessionClientGenerated", "generated · browser", ["+ name · branch · worktree"], ["+ guidanceSelection(): GuidanceSelectionData"], 600, 80, 330, GEN)
q.box("ts-selection", "GuidanceSelectionClientGenerated", "generated · browser", ["+ version", "+ stages · practices · formats (data)"], ["+ after(version): this"], 600, 230, 330, GEN)
q.box("ts-pso", "PracticeSessionOutputClientGenerated", "generated · browser", ["+ name · shortName · colour · enabled", "+ fidelityOutputs: FidelitySessionOutputData[]", "+ rules: RulesCollectionData"], ["+ enable(isEnabled): this"], 600, 440, 330, GEN)
q.box("ts-fso", "FidelitySessionOutputClientGenerated", "generated · browser", ["+ name · isEnabled · chosenFormats", "+ rules: RulesCollectionData"], ["+ select(isSelected): this"], 600, 650, 330, GEN)
q.box("ts-rules", "RulesCollectionClientGenerated", "generated · browser · see the Rules page", ["+ rules · isOn · violationCount"], ["+ turnOn(isOn): this"], 600, 840, 330, GEN)
q.box("ts-windows", "WindowsClientGenerated", "generated · browser", [], ["+ join(window, kind, title)", "+ leave(window)", "+ publish(window, topic, payload)"], 960, 80, 220, GEN)
q.box("ts-cdd", "routes → Adapter → CddConnection", "generated · server", [], ["one route and one adapter operation", "for each MCP tool, as on the Rules page"], 960, 440, 220, GEN)

for k in ("ts-session", "ts-selection", "ts-pso", "ts-fso", "ts-rules"):
    q.edge(k, "ts-cdd", "POST", "call")
q.edge("ts-cdd", "py-session", "MCP session.guidance_selection", "mcp")
q.edge("ts-cdd", "py-selection", "MCP guidance-selection.after", "mcp")
q.edge("ts-cdd", "py-pso", "MCP practice-session-output.enable", "mcp")
q.edge("ts-cdd", "py-fso", "MCP fidelity-session-output.select", "mcp")
q.edge("ts-cdd", "py-rules", "MCP rules-collection.turn_on", "mcp")

q.box("v-window", "PanelWindow", "application", ["+ kind · title", "+ takesSeveralFormats"], [], 1260, 80, 220, VIEW)
q.box("v-panel", "GuidancePanel", "application", ["+ window: PanelWindow", "+ session: SessionClientGenerated", "+ guidance: GuidanceSelectionClient", "+ windows: WindowsClientGenerated"],
      ["+ open(): joins the hub, starts following", "+ close(): leaves the hub"], 1510, 80, 470, VIEW)
q.box("v-panelview", "GuidancePanelView", "application view · the master panel", ["+ panel: GuidancePanel"], ["+ render(): session, git, guidance selection,", "   chat, apps, version, then the failures"], 1510, 260, 470, VIEW)
q.box("v-selclient", "GuidanceSelectionClient : GuidanceSelectionClientGenerated", "application · only what the page knows", ["+ window: PanelWindow", "+ windows: WindowsClientGenerated"], ["+ follow(): after(version) → windows.publish(filter)"], 1260, 400, 470, PAGEONLY)
q.box("v-selview", "GuidanceSelectionView", "application view", ["+ selection: GuidanceSelectionClient"], ["+ render(): one view per stage, practice,", "   format group, as the selection holds them"], 1260, 560, 330, VIEW)
q.box("v-psoview", "PracticeSessionOutputView", "application view", ["+ client: PracticeSessionOutputClientGenerated"], ["+ render(): dot → client.enable", "   one FidelitySessionOutputView per fidelity", "   RulesCollectionView (shared rules)"], 1620, 560, 360, VIEW)
q.box("v-fsoview", "FidelitySessionOutputView", "application view", ["+ client: FidelitySessionOutputClientGenerated"], ["+ render(): button → client.select", "   RulesCollectionView (its own rules)"], 1620, 760, 360, VIEW)
q.box("v-rulesview", "RulesCollectionView", "application view · see the Rules page", ["+ client: RulesCollectionClientGenerated"], ["+ render(): switch, count, one RuleView per rule"], 1260, 860, 330, VIEW)

q.edge("v-panelview", "v-panel", "panel", "holds")
q.edge("v-panel", "v-window", "window", "holds")
q.edge("v-panel", "ts-session", "session", "holds")
q.edge("v-panel", "ts-windows", "windows", "holds")
q.edge("v-panel", "v-selclient", "guidance", "holds")
q.edge("v-selclient", "ts-selection", "", "extends")
q.edge("v-selclient", "ts-windows", "publish", "call")
q.edge("v-panelview", "v-selview", "draws", "owns")
q.edge("v-selview", "v-selclient", "holds", "holds")
q.edge("v-selview", "v-psoview", "one per practice", "owns")
q.edge("v-psoview", "ts-pso", "holds", "holds")
q.edge("v-psoview", "v-fsoview", "one per fidelity", "owns")
q.edge("v-psoview", "v-rulesview", "shared rules", "owns")
q.edge("v-fsoview", "ts-fso", "holds", "holds")
q.edge("v-fsoview", "v-rulesview", "its own rules", "owns")
q.edge("v-rulesview", "ts-rules", "holds", "holds")

doc = ('<?xml version="1.0" encoding="UTF-8"?><mxfile host="app.diagrams.net">' + page1.xml("rules") + q.xml("panel") + "</mxfile>")
open(OUT, "w", encoding="utf-8").write(doc)
print("written", OUT)
