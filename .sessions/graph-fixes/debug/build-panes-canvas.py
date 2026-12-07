"""Build the pane stories' story explorer canvas: R=<folder> python build-panes-canvas.py; copy GuidancePage.dc.html into R/project first."""
import os,re,json
R=os.environ['R']
files=[('Lay Out Panes Under Guidance Panel','story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/lay-out-panes-under-guidance-panel/lay_out_panes_under_guidance_panel_story.test.md'),
('Choose Panes To Show','story_tests/interact-with-generated-content-using-guidance-panel/arrange-panes/choose-panes-to-show/choose_panes_to_show_story.test.md'),
('Drive Child Windows From A Parent','story_tests/interact-with-knowledge-graph-using-ui-components/drive-child-windows-from-a-parent/drive_child_windows_from_a_parent_story.test.md')]
plain=lambda t: re.sub(r'<!--.*?-->','',re.sub(r'\[([^\]]+)\]\([^)]*\)',r'\1',t)).strip()
epics=[]
for name,path in files:
    t=open(path,encoding='utf-8').read()
    stories=[]
    for sec in re.split(r'(?m)^(?=## Story: )',t)[1:]:
        sname=plain(sec.splitlines()[0].split('Story:',1)[1])
        scs=[]
        for blk in re.split(r'(?m)^(?=#### Scenario)',sec)[1:]:
            scname=plain(blk.splitlines()[0].split(':',1)[1])
            steps=[{'kind':m.group(1),'text':plain(m.group(2))} for m in re.finditer(r'(?m)^\s*\*(Given|When|Then|And|But)\*\s+(.+?)\s*$',blk)]
            ex=re.search(r'##### Examples\s*\n\s*\|(.+)\|\s*\n\|[- |]+\|\s*\n((?:\|.+\n?)+)',blk)
            if not ex:
                scs.append({'name':scname,'label':scname,'example':-1,'steps':steps}); continue
            # an outline: one entry for each example, its steps written with that example's values
            heads=[plain(h).strip() for h in ex.group(1).split('|')]
            for k,line in enumerate(l for l in ex.group(2).splitlines() if l.startswith('|')):
                vals=[v.strip().strip('`') for v in plain(line).split('|')[1:-1]]
                these=[dict(t) for t in steps]
                for t in these:
                    for h,v in zip(heads,vals): t['text']=t['text'].replace('${'+h+'}',v)
                scs.append({'name':scname,'label':scname+' · '+' → '.join(vals[:2]),'example':k,'steps':these})
        stories.append({'name':sname,'scenarios':scs})
    epics.append({'name':name,'stories':stories})
data=json.dumps(epics,ensure_ascii=False)
html=f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Story explorer · panes under the guidance panel</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;600;700&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
button{{font:inherit;cursor:pointer}}
</style>
</helmet>
<div style="width: 100%; height: 100%; box-sizing: border-box; background: #0B0B0B; color: #E8E8ED; font-family: 'Inter', system-ui, sans-serif; font-size: 12px; display: flex; gap: 0; overflow: hidden">
<div style="width: 380px; flex-shrink: 0; border-right: 1px solid #2A2A2A; display: flex; flex-direction: column; min-height: 0">
<div style="padding: 10px 12px; border-bottom: 1px solid #2A2A2A; display: flex; flex-direction: column; gap: 4px">
<span style="font-family: 'JetBrains Mono', monospace; font-size: 10px; letter-spacing: 0.1em; color: #9B9BA8">STORY EXPLORER</span>
<span style="font-weight: 700; font-size: 14px">Arrange Panes · Drive Child Windows From A Parent</span>
<div style="display: flex; gap: 6px; align-items: center">
<button type="button" onClick="{{{{back}}}}" aria-label="Previous step" style="color: #E8E8ED; background: #1B1B20; border: 1px solid #2A2A2A; border-radius: 3px; padding: 2px 8px">◀ step</button>
<button type="button" onClick="{{{{next}}}}" aria-label="Next step" style="color: #0B0B0B; background: #E5531A; border: 1px solid #E5531A; border-radius: 3px; padding: 2px 8px; font-weight: 700">step ▶</button>
<span style="color: #9B9BA8">{{{{where}}}}</span>
</div>
</div>
<div style="flex-grow: 1; overflow-y: auto; padding: 6px 8px; display: flex; flex-direction: column; gap: 2px">
<sc-for list="{{{{rows}}}}" as="row" hint-placeholder-count="20">
<button type="button" onClick="{{{{row.pick}}}}" style="{{{{row.style}}}}">{{{{row.label}}}}</button>
</sc-for>
</div>
</div>
<div style="flex-grow: 1; min-width: 0; display: flex; flex-direction: column">
<div style="padding: 6px 12px; border-bottom: 1px solid #2A2A2A; color: #9B9BA8; white-space: nowrap; overflow: hidden; text-overflow: ellipsis">{{{{stepLine}}}}</div>
<div style="flex-grow: 1; min-height: 0">
<dc-import name="GuidancePage" story="{{{{story}}}}" scenario="{{{{scenario}}}}" example="{{{{example}}}}" step="{{{{step}}}}" acted="{{{{acted}}}}" hint-size="100%,100%"></dc-import>
</div>
</div>
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":1980,"height":940}}}}'>
const EPICS = {data};
class Component extends DCLogic {{
  constructor(props) {{
    super(props);
    this.state = {{ epic: 0, story: 0, scenario: 0, step: 0 }};
  }}
  flat() {{
    const out = [];
    EPICS.forEach((e, ei) => e.stories.forEach((s, si) => s.scenarios.forEach((c, ci) => c.steps.forEach((t, ti) => out.push([ei, si, ci, ti])))));
    return out;
  }}
  go(by) {{
    const all = this.flat(); const s = this.state;
    const at = all.findIndex(([a, b, c, d]) => a === s.epic && b === s.story && c === s.scenario && d === s.step);
    const to = all[Math.max(0, Math.min(all.length - 1, at + by))];
    this.setState({{ epic: to[0], story: to[1], scenario: to[2], step: to[3] }});
  }}
  renderVals() {{
    const s = this.state;
    const rows = [];
    const base = 'text-align: left; border: 0; border-radius: 3px; background: transparent; ';
    EPICS.forEach((e, ei) => {{
      rows.push({{ label: e.name, pick: () => this.setState({{ epic: ei, story: 0, scenario: 0, step: 0 }}), style: base + 'color: #9B9BA8; font-family: JetBrains Mono, monospace; font-size: 10px; letter-spacing: 0.08em; padding: 8px 4px 2px;' }});
      e.stories.forEach((st, si) => {{
        rows.push({{ label: st.name, pick: () => this.setState({{ epic: ei, story: si, scenario: 0, step: 0 }}), style: base + 'color: #E8E8ED; font-weight: 700; padding: 4px 6px;' }});
        const open = ei === s.epic && si === s.story;
        st.scenarios.forEach((c, ci) => {{
          const on = open && ci === s.scenario;
          rows.push({{ label: (on ? '▾ ' : '▸ ') + c.label, pick: () => this.setState({{ epic: ei, story: si, scenario: ci, step: 0 }}), style: base + 'padding: 3px 6px 3px 16px; color: ' + (on ? '#E5531A' : '#C8C8D0') + ';' + (on ? ' font-weight: 600;' : '') }});
          if (on) c.steps.forEach((t, ti) => rows.push({{
            label: t.kind + ' ' + t.text,
            pick: () => this.setState({{ step: ti }}),
            style: base + 'padding: 3px 6px 3px 30px; line-height: 1.35; color: ' + (ti === s.step ? '#E8E8ED' : ti < s.step ? '#6B6B78' : '#9B9BA8') + '; background: ' + (ti === s.step ? 'rgba(229,83,26,0.16)' : 'transparent') + ';',
          }}));
        }});
      }});
    }});
    const story = EPICS[s.epic].stories[s.story];
    const scenario = story.scenarios[s.scenario];
    const step = scenario.steps[s.step];
    const when = scenario.steps.findIndex(t => t.kind === 'When');
    return {{
      rows,
      story: story.name,
      scenario: scenario.name,
      example: scenario.example,
      step: step.kind + ' ' + step.text,
      acted: when >= 0 && s.step >= when,
      stepLine: story.name + ' › ' + scenario.label + ' › ' + step.kind + ' ' + step.text,
      where: (s.step + 1) + ' of ' + scenario.steps.length,
      back: () => this.go(-1),
      next: () => this.go(1),
    }};
  }}
}}
</script>
</body>
</html>
'''
open(os.path.join(R,'project','Main.dc.html'),'w',encoding='utf-8',newline='\n').write(html)
canvas={"v":3,"createdOnFiles":{"v":1,"at":"2026-12-07T21:40:00Z"},"title":"guidance-panel-panes-ux-mockup.version-1",
"launch":{"view":"canvas","page":"explorer"},
"pages":[{"id":"explorer","name":"Story explorer"},{"id":"guidance-page","name":"Guidance page"}],
"boards":{"Main.dc.html":{"x":0,"y":0,"w":1980,"h":940,"title":"Story explorer · Arrange Panes, Drive Child Windows From A Parent","is_interactive":True,"page":"explorer"},
"GuidancePage.dc.html":{"x":0,"y":0,"w":1600,"h":900,"title":"Guidance page · the panel pane across the top, every other UI a pane below it","is_interactive":True,"page":"guidance-page"}},
"order":["Main.dc.html","GuidancePage.dc.html"],
"notes":{"how":{"x":2060,"y":0,"w":440,"fill":"orange","page":"explorer","text":"Pick a scenario on the left and step through it (step ▶). The page on the right shows the Givens, and from the When on, what the When did.\n\nOn the Guidance page tab the page plays freely: practices, pane switches, ◆ Parent, ⇄ sync, Sync all, ⧉ stack, ◀ ▶ move, ✕ off, ▸ ◂ resize, and a click on a story in the parent pane.\n\nStacked panes sit one above the other; there are no tabs and no windows. Each change moves the session version by one and tells every pane on once."},
"how2":{"x":1680,"y":0,"w":440,"fill":"orange","page":"guidance-page","text":"Play it: turn practices and panes on and off, make a pane the parent, sync panes or Sync all, click a story in the parent pane, stack (⧉), move (◀ ▶), resize (▸ ◂ on the splitter)."}},
"designSystems":[]}
OPTIONS={'A':'Option A · filter bar: one slim row, each group opens a popover, what is shown sits as removable chips',
 'B':'Option B · practice matrix ribbon: stages across, practices down, fidelities in the cells, a pane layout map',
 'C':'Option C · command bar: breadcrumb, Ctrl K filter and summary pills; Guidance opens a full-width drawer'}
canvas["pages"].append({"id":"panel-options","name":"Panel options"})
for i,k in enumerate('ABC'):
    n='GuidancePanelOption%s.dc.html' % k
    canvas["boards"][n]={"x":0,"y":i*620,"w":1600,"h":560,"title":OPTIONS[k],"is_interactive":True,"page":"panel-options"}
    canvas["order"].append(n)
canvas["notes"]["options"]={"x":1680,"y":0,"w":460,"fill":"orange","page":"panel-options","text":"Three ways to lay out the guidance panel. Each plays: a practice's switch enables or disables it for the session (disabled is dimmed); shown/hidden, its name or its eye turns an enabled practice on or off in every pane. Panes turn on and off, ◇ makes a pane the parent, Sync all.\n\nA follows the filter-bar pattern (search-filter + tooltip-popover): few controls showing, the rest in popovers, applied filters as removable chips.\nB follows comparison-matrix: every practice and stage visible at once, like the board's practice grid.\nC follows top-header + drawer: one quiet line by default, every option one click away."}
json.dump(canvas,open(os.path.join(R,'project','canvas.json'),'w',encoding='utf-8'),indent=1)
print('ok', sum(len(c['steps']) for e in epics for s in e['stories'] for c in s['scenarios']))