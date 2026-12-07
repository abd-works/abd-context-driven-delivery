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
        self.own_heights = False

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
                         f'<mxGeometry x="{xs[b["col"]]}" y="{ys[b["row"]]}" width="{widths[b["col"]]}" height="{b["h"] if self.own_heights else heights[b["row"]]}" as="geometry"/></mxCell>')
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


def at(dy=28):
    """Across, a fixed distance below the top of both boxes, so boxes of different heights still join straight."""
    return f"exitX=1;exitY=0;exitDy={dy};entryX=0;entryY=0;entryDy={dy};"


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
    ("Application views", "each package's app/ · written by hand once, started from the generated view, kept", VIEW, ["V0", "V1", "CP"]),
    ("Generated type-safe clients", "written by the installer from the Python, never edited", GEN, ["C"]),
    ("Python domain", "one row for each object at the top of the panel, then the objects they hold", PY, ["P"]),
])
q.own_heights = True
R = iter(range(100))
rows = {}


def row(key, view, client, py, page=None):
    """One domain object: its view in V1, a page-only class in CP when it has one, its generated client, its Python class."""
    r = next(R)
    rows[key] = r
    if view:
        q.box(f"{key}-view", "V1", r, view[0], "application view", view[1], view[2], VIEW)
    if page:
        q.box(f"{key}-page", "CP", r, page[0], "application · page-only subclass", page[1], page[2], PAGE)
    q.box(f"{key}-client", "C", r, client[0], "generated client", client[1], client[2], GEN)
    q.box(f"{key}-py", "P", r, py[0], py[1], py[2], py[3], PY)
    if view and page:
        q.edge(f"{key}-view", f"{key}-page", "holds", "holds", at())
        q.edge(f"{key}-page", f"{key}-client", "", "extends", at())
    elif view:
        q.edge(f"{key}-view", f"{key}-client", "holds", "holds", at())
    q.edge(f"{key}-client", f"{key}-py", "MCP " + py[4], "mcp", at())


q.box("panelview", "V0", 0, "GuidancePanelView", "application view · the master panel", ["+ panel: GuidancePanel"],
      ["+ render(): draws each view in", "   the next column, top to bottom", "   (the arrows on the left)"], VIEW)
q.box("panel", "V1", 0, "GuidancePanel", "application · view model of GuidancePanelView",
      ["+ window: PanelWindow (kind, title)", "+ one generated client for each", "   object in the rows below,", "   handed to its view", "+ failures: FailureClient[]"],
      ["+ open(): windows.join, guidance.follow", "+ close(): windows.leave", "+ failed(failure, context, retry)", "   every failed call lands here"], PAGE)
q.edge("panelview", "panel", "panel", "holds", at())
q.box("windows-client", "C", 0, "WindowsClientGenerated", "generated client", ["+ windows · messages"], ["+ join · leave · publish · since"], GEN)
q.box("windows-py", "P", 0, "Windows", "@language_adapter · harness/windows", ["+ open windows of the project"], ["+ join · leave · publish · since  @mcp"], PY)
q.edge("panel", "windows-client", "windows", "holds", "exitX=1;exitY=0;exitDy=28;entryX=0;entryY=0;entryDy=28;")
q.edge("windows-client", "windows-py", "MCP windows.join …", "mcp", at())
next(R)

row("repos", ("ReposView", ["+ repos: ReposClientGenerated"], ["+ render(): ⑂ list, new repository, folder"]),
    ("ReposClientGenerated", ["+ folder · siblings"], ["+ open(name, …) · setFolder(path)"]),
    ("Repos", "@language_adapter · space/repo", ["+ folder · siblings  @data_field"], ["+ open(name, …)  @mcp", "   a chat of its own, on main", "+ set_folder(path)  @mcp"], "repos.open"))
row("sessions", ("SessionsView", ["+ sessions: SessionsClientGenerated"], ["+ render(): picker, Create, + Ticket,", "   Active session only", "   a session pressed → its ticket.activate"]),
    ("SessionsClientGenerated", ["+ sessions · current · isActiveOnly"], ["+ switch(name, create)", "+ restrictToActive(isOn)"]),
    ("Sessions", "@language_adapter · space/session", ["+ sessions · current  @data_field"], ["+ switch(name, create)  @mcp", "+ restrict_to_active(is_on)  @mcp"], "sessions.switch"))
row("ticket", None,
    ("TicketClientGenerated", ["+ name · branch · worktree"], ["+ named(api, name)", "+ activate(): this"]),
    ("Ticket", "@language_adapter · @identity(name) · space/kanban", ["+ branch · worktree  @data_field"], ["+ activate()  @mcp", "   its worktree, its branch, its own chat"], "ticket.activate"))
q.edge("sessions-view", "ticket-client", "a session pressed", "call", "exitX=0.9;exitY=1;entryX=0;entryY=0;entryDy=28;")
row("session", ("SessionView", ["+ session: SessionClientGenerated"], ["+ render(): session · branch · worktree,", "   Hand off"]),
    ("SessionClientGenerated", ["+ name · branch · worktree"], ["+ guidanceSelection()", "+ handoffSession(nextFocus)"]),
    ("Session", "@language_adapter · @identity(session_file)", ["+ name · branch · worktree  @data_field"], ["+ guidance_selection()  @mcp", "+ handoff_session(next_focus)  @mcp"], "session.guidance_selection"))
row("sel", ("GuidanceSelectionView", ["+ selection: GuidanceSelectionClient"], ["+ render(): one view per stage,", "   practice and pattern, format group"]),
    ("GuidanceSelectionClientGenerated", ["+ version", "+ stages · practices · formats"], ["+ after(version): this"]),
    ("GuidanceSelection", "@language_adapter · @identity(session)", ["+ version  @data_field", "+ practices: list[PracticeSessionOutput]"], ["+ after(version)  @mcp"], "guidance-selection.after"),
    page=("GuidanceSelectionClient", ["+ window: PanelWindow"], ["+ follow(): after(version) while the", "   window is open; publishes nothing"]))
row("pso", ("PracticeSessionOutputView", ["+ client: PracticeSessionOutputClientGenerated"], ["+ render(): dot → client.enable,", "   one FidelitySessionOutputView each,", "   RulesCollectionView (shared rules)"]),
    ("PracticeSessionOutputClientGenerated", ["+ name · colour · enabled", "+ fidelityOutputs · rules"], ["+ enable(isEnabled): this"]),
    ("PracticeSessionOutput", "@language_adapter · @identity(session_file, name)", ["+ enabled · fidelity_outputs · rules"], ["+ enable(is_enabled)  @mcp"], "practice-session-output.enable"))
row("fso", ("FidelitySessionOutputView", ["+ client: FidelitySessionOutputClientGenerated"], ["+ render(): button → client.select,", "   RulesCollectionView (its own rules)"]),
    ("FidelitySessionOutputClientGenerated", ["+ name · isEnabled · rules"], ["+ select(isSelected): this"]),
    ("FidelitySessionOutput", "@language_adapter · @identity(…, name)", ["+ is_enabled · rules"], ["+ select(is_selected)  @mcp"], "fidelity-session-output.select"))
row("rules", ("RulesCollectionView", ["+ client: RulesCollectionClientGenerated"], ["+ render(): switch, count,", "   one RuleView per rule (Rules page)"]),
    ("RulesCollectionClientGenerated", ["+ rules · isOn · violationCount"], ["+ turnOn(isOn): this"]),
    ("RulesCollection", "see the Rules page", ["+ rules: list[Rule]"], ["+ turn_on(is_on)  @mcp"], "rules-collection.turn_on"))
row("repo", ("RepoView", ["+ repo: RepoClientGenerated"], ["+ render(): Commit, Push,", "   Push to main, Pull"]),
    ("RepoClientGenerated", ["+ branch"], ["+ pushCommit · pushWork", "+ pushToMain · pull"]),
    ("Repo", "@language_adapter · space/repo", ["+ branch  @data_field"], ["+ push_commit · push_work  @mcp", "+ push_to_main · pull  @mcp"], "repo.push_commit …"))
row("fix", ("FixSendingView", ["+ fixSending: FixSendingClientGenerated"], ["+ render(): chat picker,", "   Send directly"]),
    ("FixSendingClientGenerated", ["+ chat · sendsDirectly"], ["+ chooseChat · sendDirectly · send"]),
    ("FixSending", "@language_adapter · space/session", ["+ chat · sends_directly  @data_field"], ["+ choose_chat · send_directly · send  @mcp"], "fix-sending.send …"))
row("failure", ("FailureView", ["+ failure: FailureClient", "+ fixSending: FixSendingClientGenerated"], ["+ render(): Retry, Fix with AI Chat,", "   Dismiss, then its FailureFixView"]),
    ("FailureClientGenerated", ["+ kind · causes · fixCommand"], ["+ describe(failure, context)"]),
    ("Failure", "@language_adapter · tools/error_display", ["+ kind · causes · fix_command"], ["+ describe(failure, context)  @mcp"], "failure.describe"),
    page=("FailureClient", ["+ retry: the call that failed", "+ isDismissed"], ["+ retry() · dismiss()"]))
row("failfix", ("FailureFixView", ["+ fix: FailureFixClientGenerated"], ["+ render(): said and root cause,", "   read again until isFinal"]),
    ("FailureFixClientGenerated", ["+ state · rootCause · said · isFinal"], ["+ of(failure): this"]),
    ("FailureFix", "@language_adapter · tools/error_display", ["+ state · root_cause  @data_field", "+ said · is_final  @data_field (new)"], ["+ of(failure)  @mcp"], "failure-fix.of"))
row("health", ("ServerHealthView", ["+ health: ServerHealthClientGenerated"], ["+ render(): Apps ▾, server state,", "   Restart"]),
    ("ServerHealthClientGenerated", ["+ servers · apps"], ["+ report() · restart()"]),
    ("ServerHealth", "@language_adapter · harness/diagnostics", ["+ servers · apps  @data_field"], ["+ report() · restart()  @mcp"], "server-health.report"))
row("version", ("CddVersionView", ["+ version: CddVersionClientGenerated"], ["+ render(): version badge,", "   update when out of date"]),
    ("CddVersionClientGenerated", ["+ version · latest"], ["+ check(): this"]),
    ("CddVersion", "@language_adapter · harness/release", ["+ version · latest  @data_field"], ["+ check()  @mcp"], "cdd-version.check"))

# GuidancePanelView draws each top-level view: one arrow per view, down the left
for key in ("repos", "sessions", "session", "sel", "repo", "fix", "failure", "health", "version"):
    q.edge("panelview", f"{key}-view", "", "owns", "exitX=0.5;exitY=1;entryX=0;entryY=0;entryDy=20;")
# containment inside a view, and inside the Python
q.edge("session-py", "sel-py", "guidance", "owns", down(0.5))
for top, below, label in (("sel", "pso", "one per practice"), ("pso", "fso", "one per fidelity"), ("fso", "rules", "its own rules"), ("failure", "failfix", "once sent")):
    q.edge(f"{top}-view", f"{below}-view", label, "owns", down(0.5))
for top, below, label in (("sel", "pso", "practices"), ("pso", "fso", "fidelity_outputs"), ("fso", "rules", "rules (its own)")):
    q.edge(f"{top}-py", f"{below}-py", label, "owns", down(0.5))
q.edge("pso-view", "rules-view", "shared rules", "owns", "exitX=1;exitY=1;exitDx=-10;entryX=1;entryY=0;entryDx=-10;")
q.edge("pso-py", "rules-py", "rules (shared)", "holds", "exitX=1;exitY=0.7;entryX=1;entryY=0.3;")


# ---------------------------------------------------------------- page 3: On screen
class Wire:
    """A wireframe page: each region outlined and tagged with the view that draws it, widgets drawn plainly inside."""
    def __init__(self, name):
        self.name, self.cells, self.n = name, [], 0

    def _cell(self, value, style, x, y, w, h):
        self.n += 1
        self.cells.append(f'<mxCell id="w{self.n}" value="{escape(value)}" style="{style}" vertex="1" parent="1">'
                          f'<mxGeometry x="{x}" y="{y}" width="{w}" height="{h}" as="geometry"/></mxCell>')
        return f"w{self.n}"

    def window(self, x, y, w, h, title):
        self._cell(f"<b>{escape(title)}</b>", "rounded=1;arcSize=2;whiteSpace=wrap;html=1;verticalAlign=top;align=left;spacingLeft=10;"
                   "fillColor=#f5f5f5;strokeColor=#666666;fontSize=13;", x, y, w, h)

    def region(self, x, y, w, h, view, fill=VIEW):
        return self._cell(f"<i>{escape(view)}</i>", f"rounded=0;whiteSpace=wrap;html=1;verticalAlign=top;align=left;spacingLeft=4;spacingTop=-2;"
                          f"fillColor=none;strokeColor={STROKE[fill]};dashed=1;strokeWidth=2;fontSize=10;fontColor={STROKE[fill]};", x, y, w, h)

    def widget(self, x, y, w, h, text, fill="#ffffff", color="#333333"):
        return self._cell(escape(text).replace(chr(10), "<br>"), f"rounded=1;arcSize=10;whiteSpace=wrap;html=1;align=left;spacingLeft=6;fontSize=11;"
                          f"fillColor={fill};strokeColor=#999999;fontColor={color};", x, y, w, h)

    def view(self, x, y, w, name, text, fill=VIEW):
        self.region(x, y, w, 46, name, fill)
        self.widget(x + 5, y + 16, w - 10, 25, text)

    def note(self, x, y, w, h, text):
        self._cell(text, "text;html=1;whiteSpace=wrap;align=left;verticalAlign=top;fontSize=11;fontColor=#666666;", x, y, w, h)

    def arrow(self, src, dst, label):
        self.n += 1
        self.cells.append(f'<mxCell id="w{self.n}" value="{escape(label)}" style="edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;fontSize=10;'
                          f'labelBackgroundColor=#ffffff;endArrow=open;dashed=1;" edge="1" parent="1" source="{src}" target="{dst}">'
                          f'<mxGeometry relative="1" as="geometry"/></mxCell>')

    def xml(self, pid):
        return (f'<diagram id="{pid}" name="{escape(self.name)}"><mxGraphModel grid="1" gridSize="10" page="0"><root>'
                f'<mxCell id="0"/><mxCell id="1" parent="0"/>' + "".join(self.cells) + "</root></mxGraphModel></diagram>")


def panel_head(s, x, y, kind):
    """The GuidancePanelView as every window draws it: 1300 wide, 200 tall."""
    s.region(x, y, 1300, 200, f"GuidancePanelView · panel: GuidancePanel (window: {kind})")
    s.view(x + 15, y + 25, 170, "ReposView", "⑂ abd-cdd ▾")
    s.view(x + 195, y + 25, 250, "SessionView", "graph-fixes · graph-fixes [Hand off]")
    s.view(x + 455, y + 25, 370, "SessionsView", "[Session ▾] [Create] [+ Ticket]  ☐ Active only")
    s.view(x + 835, y + 25, 270, "RepoView", "[Commit] [Push] [Push to main] [Pull]")
    s.view(x + 1115, y + 25, 170, "FixSendingView", "Chat ▾  ☐ Send directly")
    s.region(x + 15, y + 80, 1030, 72, "GuidanceSelectionView")
    s.view(x + 25, y + 98, 390, "StageSelectionView × 4", "[Discovery] [Specification] [Implementation] [Hardening]")
    s.view(x + 425, y + 98, 320, "PracticeSessionOutputView × 5", "● Stories ● DDD ○ UX ● Clean Engineering ○ BDD")
    s.view(x + 755, y + 98, 140, "FormatGroupView × 2", "[markdown] [drawio]")
    s.view(x + 905, y + 98, 130, "RulesCollectionView", "Rules ◉  3 ⚠")
    s.view(x + 1055, y + 92, 120, "ServerHealthView", "Apps ▾")
    s.view(x + 1185, y + 92, 100, "CddVersionView", "v1.2")
    s.region(x + 15, y + 158, 1270, 36, "FailureView × each failure")
    s.widget(x + 20, y + 170, 1260, 20, "board.overview failed: no connected MCP tool   [Retry]  [Fix with AI Chat]  [Dismiss]   · FailureFixView: The chat is fixing this.", fill="#f8cecc", color="#b85450")


s = Wire("On screen")
s.note(40, 0, 1330, 30, "<b>How the views show up in a window.</b> Each dashed outline is the region one application view draws, tagged with its name; "
       "the views nest exactly as on the other two pages. Yellow: application views. Orange: an application class that wraps and orchestrates them.")

# 1. The panel at the top of the Knowledge Graph window
s.window(40, 40, 1330, 470, "1 · Knowledge Graph window: the Guidance Panel is its head")
panel_head(s, 55, 75, "knowledge-graph")
s.region(55, 290, 1300, 205, "the window's own content (not the panel's)", fill=GEN)
s.note(75, 320, 900, 40, "The Knowledge Graph app draws its graph here, reading the same session through its own clients.")

# 2. A practice opened: its fidelities and their rules
s.window(40, 550, 1330, 420, "2 · Stories opened in the panel: its fidelities and rules")
s.region(55, 585, 900, 370, "PracticeSessionOutputView · Stories")
s.widget(65, 605, 200, 25, "● Stories   (enabled)")
s.view(65, 640, 170, "FidelitySessionOutputView", "[story_map] ✓")
s.view(245, 640, 170, "FidelitySessionOutputView", "[scenarios]")
s.view(425, 640, 180, "FidelitySessionOutputView", "[acceptance_tests]")
s.view(615, 640, 170, "FidelitySessionOutputView", "[hardening]")
s.region(65, 700, 430, 245, "RulesCollectionView · story_map's own rules")
count = s.widget(75, 720, 410, 25, "[Rules ◉]   3 violations →")
for i, (on, slug) in enumerate((("◉", "verb-noun-format"), ("◉", "story-name-captures-system-mechanic"), ("◉", "child-count-fits-layer"),
                                ("○", "right-size-story-nodes"))):
    s.view(80, 752 + i * 47, 400, "RuleView", f"[{on}] {slug}")
s.region(510, 700, 435, 245, "RulesCollectionView · Stories' shared rules")
s.widget(520, 720, 415, 25, "[Rules ◉]   0 violations")
for i, (on, slug) in enumerate((("◉", "do-not-invent-requirements"), ("◉", "formats-share-identity"), ("◉", "vocabulary-traces-to-domain-source"),
                                ("○", "kebab-case-paths"))):
    s.view(525, 752 + i * 47, 405, "RuleView", f"[{on}] {slug}")
vio = s.widget(985, 700, 280, 120, "Violations window (its own UI)\n\nopened by AppClientGenerated.open\non Stories · story_map:\nthe full report, one violation\nper line, each opening its file",
               fill="#fff2cc")
s.arrow(count, vio, "count opens")
s.note(985, 840, 280, 100, "A switch calls its own client: RuleView → rule.turn_on, the collection's switch → rules-collection.turn_on. "
       "Both change the practice's rules for this session and the knowledge graph's rule overlay.")

# 3. The Story Explorer as a window, not only a rendered canvas
s.window(40, 1010, 1330, 560, "3 · Story Explorer window: the same explorer the design canvas renders, wrapped to work with the other windows")
s.region(55, 1045, 1300, 510, "StoryExplorerWindow «application» · mounts the panel, joins the window hub, publishes and follows the selection", fill=PAGE)
panel_head(s, 62, 1070, "story-explorer")
s.region(70, 1285, 1270, 255, "StoryExplorerView · the explorer the canvas renders, unchanged")
s.region(85, 1305, 560, 220, "the product screen at the selected step (a mounted production view)", fill=GEN)
s.note(105, 1340, 520, 40, "Draws the step the reader selects, on the scenario's fixtures.")
s.region(660, 1305, 575, 220, "story hierarchy: epic › story › scenario › step groups")
s.widget(675, 1330, 545, 22, "▾ Interact With Generated Content Using Guidance Panel")
s.widget(690, 1358, 530, 22, "▾ Turn a fidelity's rules off")
s.widget(705, 1386, 515, 22, "▸ Given story_map's rules are on  · When the person turns them off", fill="#dae8fc")
s.widget(705, 1414, 515, 22, "  Then validate skips them and the graph shows none")
s.note(675, 1450, 545, 70, "Selecting a step here publishes it on the window hub (selection: nodeIds); the Knowledge Graph and Story UI windows "
       "follow it, and a node selected there moves the explorer here.")
page3 = s

open(OUT, "w", encoding="utf-8").write('<?xml version="1.0" encoding="UTF-8"?><mxfile host="app.diagrams.net">'
                                       + page1.xml("rules") + q.xml("panel") + page3.xml("screen") + "</mxfile>")
print("written", OUT)
