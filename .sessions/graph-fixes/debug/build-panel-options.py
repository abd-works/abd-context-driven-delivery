"""Write the three guidance panel options as design canvas artboards into harness/.context/ux:
GuidancePanelOptionA.dc.html (filter bar with popovers), GuidancePanelOptionB.dc.html (practice matrix ribbon) and
GuidancePanelOptionC.dc.html (command bar with a guidance drawer). Run: python build-panel-options.py"""
import os

OUT = os.path.join(os.path.dirname(__file__), '..', '..', '..', 'harness', '.context', 'ux')

HEAD = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&amp;family=JetBrains+Mono:wght@400;600&amp;display=swap" rel="stylesheet">
<style>
body{{margin:0}}
button{{font:inherit;cursor:pointer}}
</style>
</helmet>
<div style="width: 100%; height: 100%; box-sizing: border-box; background: #0B0B0B; color: #E8E8ED; font-family: 'Inter', system-ui, sans-serif; font-size: 12px; display: flex; flex-direction: column; overflow: hidden">
'''

PANES_BELOW = '''
<div style="flex-grow: 1; display: flex; gap: 6px; padding: 6px 8px 8px; min-height: 0">
<sc-for list="{{{{panes}}}}" as="pane" hint-placeholder-count="3">
<div style="{{{{pane.style}}}}">
<div style="height: 24px; display: flex; align-items: center; gap: 6px; padding: 0 8px; border-bottom: 1px solid #1F1F24; color: #9B9BA8; font-size: 11px"><span style="{{{{pane.dot}}}}"></span>{{{{pane.title}}}}<span style="flex-grow: 1"></span><span style="color: #4F8EF7">{{{{pane.role}}}}</span></div>
<div style="flex-grow: 1; display: flex; align-items: center; justify-content: center; color: #3A3A42; font-size: 11px">{{{{pane.app}}}}</div>
</div>
</sc-for>
</div>
'''

COMMON_JS = '''
const COLORS = { Stories: '#4F8EF7', UX: '#C77DFF', 'Clean Engineering': '#5BD08A', DDD: '#F2C14E', BDD: '#FF6A6A' };
const STAGES = ['Discovery', 'Specification', 'Implementation', 'Hardening'];
const FIDELITIES = {
  Stories: ['story map', 'scenarios', 'acceptance tests', 'hardening'],
  UX: ['ia', 'mockup', 'front-end code', ''],
  'Clean Engineering': ['modules', 'model', 'code', ''],
  DDD: ['bounded context', 'model', 'tactics', ''],
  BDD: ['behavior', 'realization', 'development', 'hardening'],
};
const PANES = [
  { title: 'Board', app: 'CDD Kanban', on: true, width: 0.4 },
  { title: 'Story UI', app: 'Story UI', on: true, width: 0.3 },
  { title: 'Knowledge Graph', app: 'Knowledge Graph app', on: true, width: 0.3, parent: true },
  { title: 'File Explorer', app: 'Files app', on: false, width: 0.2 },
  { title: 'Content Viewer', app: 'Files app', on: false, width: 0.2 },
  { title: 'Story Explorer', app: 'Story Explorer', on: false, width: 0.3 },
];
const seed = () => ({
  stage: 'Specification',
  practices: {
    Stories: { enabled: true, on: true }, UX: { enabled: false, on: false },
    'Clean Engineering': { enabled: true, on: true }, DDD: { enabled: false, on: false }, BDD: { enabled: false, on: false },
  },
  formats: { Markdown: true, Drawio: true, Whiteboard: false, Code: false },
  panes: PANES.map(p => Object.assign({ synced: !p.parent, parent: false }, p)),
  open: '',
});
const switchStyle = on => 'display: inline-block; width: 26px; height: 14px; border-radius: 7px; position: relative; flex-shrink: 0; background: ' + (on ? '#4F8EF7' : '#2A2A2A') + ';';
const knobStyle = on => 'position: absolute; top: 2px; left: ' + (on ? '14px' : '2px') + '; width: 10px; height: 10px; border-radius: 5px; background: #E8E8ED;';
function panesBelow(s) {
  const on = s.panes.filter(p => p.on);
  const total = on.reduce((t, p) => t + p.width, 0) || 1;
  return on.map(p => ({
    title: p.title, app: p.app, role: p.parent ? '◆ parent' : p.synced ? 'follows' : '',
    dot: 'width: 6px; height: 6px; border-radius: 3px; background: ' + (p.parent ? '#4F8EF7' : '#3A3A42') + ';',
    style: 'flex: ' + (p.width / total) + ' 1 0; min-width: 0; background: #0F0F11; border: 1px solid #1F1F24; border-radius: 4px; display: flex; flex-direction: column;',
  }));
}
class Base extends DCLogic {
  constructor(props) { super(props); this.state = seed(); }
  enable(name) {
    const p = this.state.practices[name];
    this.setState({ practices: Object.assign({}, this.state.practices, { [name]: { enabled: !p.enabled, on: !p.enabled } }) });
  }
  flip(name) {
    const p = this.state.practices[name];
    if (!p.enabled) return;
    this.setState({ practices: Object.assign({}, this.state.practices, { [name]: { enabled: true, on: !p.on } }) });
  }
  format(name) { this.setState({ formats: Object.assign({}, this.state.formats, { [name]: !this.state.formats[name] }) }); }
  turn(title) { this.setState({ panes: this.state.panes.map(p => (p.title === title ? Object.assign({}, p, { on: !p.on }) : p)) }); }
  parent(title) { this.setState({ panes: this.state.panes.map(p => Object.assign({}, p, { parent: p.title === title, synced: p.title === title ? false : p.synced })) }); }
  sync(title) { this.setState({ panes: this.state.panes.map(p => (p.title === title && !p.parent ? Object.assign({}, p, { synced: !p.synced }) : p)) }); }
  syncAll() { this.setState({ panes: this.state.panes.map(p => Object.assign({}, p, { synced: !p.parent })) }); }
  toggleOpen(name) { this.setState({ open: this.state.open === name ? '' : name }); }
  counts() {
    const s = this.state;
    const names = Object.keys(s.practices);
    return {
      enabled: names.filter(n => s.practices[n].enabled).length,
      on: names.filter(n => s.practices[n].on).length,
      formats: Object.keys(s.formats).filter(f => s.formats[f]).length,
      panesOn: s.panes.filter(p => p.on).length,
      parent: (s.panes.find(p => p.parent) || { title: 'none' }).title,
    };
  }
}
'''


def write(name, title, body, js, height):
    html = HEAD.format(title=title) + body + PANES_BELOW + '</div>\n</x-dc>\n'
    html += "<script type=\"text/x-dc\" data-dc-script data-props='{\"$preview\":{\"width\":1600,\"height\":%d}}'>\n" % height
    html += COMMON_JS + js + '</script>\n</body>\n</html>\n'
    with open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n') as f:
        f.write(html)


# Option A: one slim filter bar; each group opens a popover; what is applied shows as removable chips below.
A_BODY = '''
<div style="background: #111113; border-bottom: 1px solid #2A2A2A; position: relative">
<div style="height: 44px; display: flex; align-items: center; gap: 8px; padding: 0 12px">
<button type="button" style="display: flex; align-items: center; gap: 6px; background: #1B1B20; border: 1px solid #2A2A2A; border-radius: 6px; padding: 5px 10px; color: #E8E8ED"><span style="color: #9B9BA8">abd-cdd</span><span style="color: #3A3A42">/</span><b>graph-fixes</b><span style="color: #6B6B78">▾</span></button>
<div style="display: flex; background: #0B0B0B; border: 1px solid #2A2A2A; border-radius: 6px; padding: 2px">
<sc-for list="{{stages}}" as="stage" hint-placeholder-count="4">
<button type="button" onClick="{{stage.pick}}" style="{{stage.style}}">{{stage.name}}</button>
</sc-for>
</div>
<span style="width: 1px; height: 22px; background: #2A2A2A"></span>
<sc-for list="{{groups}}" as="group" hint-placeholder-count="4">
<button type="button" onClick="{{group.open}}" style="{{group.style}}">{{group.label}} <span style="color: #9B9BA8">{{group.count}}</span> <span style="color: #6B6B78">▾</span></button>
</sc-for>
<span style="width: 1px; height: 22px; background: #2A2A2A"></span>
<span style="color: #9B9BA8">Parent</span><button type="button" onClick="{{openPanes}}" style="background: transparent; border: 1px solid #2A2A2A; border-radius: 6px; padding: 5px 10px; color: #4F8EF7">◆ {{parentTitle}}</button>
<button type="button" onClick="{{syncAll}}" style="background: transparent; border: 1px solid #2A2A2A; border-radius: 6px; padding: 5px 10px; color: #E8E8ED">⟳ Sync all</button>
<span style="flex-grow: 1"></span>
<button type="button" style="background: #E5531A; border: none; border-radius: 6px; padding: 6px 12px; color: #0B0B0B; font-weight: 600">Send to chat ▸</button>
<span style="color: #5BD08A; font-size: 11px">● cdd 1.2.0</span>
</div>
<div style="height: 30px; display: flex; align-items: center; gap: 6px; padding: 0 12px; border-top: 1px solid #1B1B20">
<span style="color: #6B6B78; font-size: 11px">Showing</span>
<sc-for list="{{applied}}" as="chip" hint-placeholder-count="4">
<button type="button" onClick="{{chip.remove}}" style="{{chip.style}}">{{chip.label}} <span style="opacity: 0.6">×</span></button>
</sc-for>
</div>
<div style="{{popoverStyle}}">
<div style="color: #9B9BA8; font-size: 10px; letter-spacing: 0.08em; padding: 0 4px 6px">{{popoverTitle}}</div>
<sc-for list="{{rows}}" as="row" hint-placeholder-count="5">
<div style="{{row.style}}">
<span style="{{row.dot}}"></span>
<span style="flex-grow: 1">{{row.name}}</span>
<button type="button" onClick="{{row.flip}}" title="{{row.flipTip}}" style="{{row.flipStyle}}">{{row.flipLabel}}</button>
<button type="button" onClick="{{row.toggle}}" title="{{row.toggleTip}}" style="background: none; border: none; padding: 0"><span style="{{row.switch}}"><span style="{{row.knob}}"></span></span></button>
</div>
</sc-for>
<div style="color: #6B6B78; font-size: 10px; padding: 6px 4px 0; border-top: 1px solid #1F1F24; margin-top: 4px">{{popoverHint}}</div>
</div>
</div>
'''

A_JS = '''
class Component extends Base {
  constructor(props) { super(props); this.state.open = 'Practices'; }
  rows() {
    const s = this.state;
    if (s.open === 'Practices') return Object.keys(s.practices).map(name => {
      const p = s.practices[name];
      return {
        name, toggle: () => this.enable(name), flip: () => this.flip(name),
        toggleTip: p.enabled ? 'Disable for this session' : 'Enable for this session',
        flipTip: p.enabled ? 'Show or hide in every pane' : 'Enable it first',
        flipLabel: !p.enabled ? 'disabled' : p.on ? 'shown' : 'hidden',
        flipStyle: 'font-size: 10px; border-radius: 4px; padding: 1px 6px; background: transparent; border: 1px solid ' + (p.enabled ? '#2A2A2A' : 'transparent') + '; color: ' + (p.enabled ? (p.on ? '#E8E8ED' : '#6B6B78') : '#3A3A42') + ';',
        dot: 'width: 8px; height: 8px; border-radius: 4px; background: ' + COLORS[name] + ';' + (p.on ? '' : ' opacity: 0.35;'),
        style: 'display: flex; align-items: center; gap: 8px; padding: 6px 4px; border-radius: 4px;' + (p.enabled ? '' : ' opacity: 0.4;'),
        switch: switchStyle(p.enabled), knob: knobStyle(p.enabled),
      };
    });
    if (s.open === 'Formats') return Object.keys(s.formats).map(name => ({
      name, toggle: () => this.format(name), flip: () => {}, toggleTip: '', flipTip: '', flipLabel: '', flipStyle: 'display: none',
      dot: 'width: 8px; height: 8px; border-radius: 2px; background: #9B9BA8;', style: 'display: flex; align-items: center; gap: 8px; padding: 6px 4px;',
      switch: switchStyle(s.formats[name]), knob: knobStyle(s.formats[name]),
    }));
    if (s.open === 'Panes') return s.panes.map(p => ({
      name: p.title, toggle: () => this.turn(p.title), flip: () => (p.parent ? null : this.parent(p.title)),
      toggleTip: p.on ? 'Turn the pane off' : 'Turn the pane on', flipTip: 'Make it the parent',
      flipLabel: p.parent ? '◆ parent' : '◇', flipStyle: 'font-size: 11px; background: none; border: none; color: ' + (p.parent ? '#4F8EF7' : '#6B6B78') + ';',
      dot: 'width: 8px; height: 8px; border-radius: 2px; border: 1px solid #6B6B78; background: ' + (p.on ? '#6B6B78' : 'transparent') + ';',
      style: 'display: flex; align-items: center; gap: 8px; padding: 6px 4px;', switch: switchStyle(p.on), knob: knobStyle(p.on),
    }));
    return [];
  }
  renderVals() {
    const s = this.state, c = this.counts();
    const btn = 'border-radius: 6px; padding: 5px 10px; ';
    const groups = [['Practices', c.on + '/' + c.enabled], ['Formats', String(c.formats)], ['Rules', 'all'], ['Panes', c.panesOn + '/6']];
    const applied = Object.keys(s.practices).filter(n => s.practices[n].on).map(n => ({
      label: n, remove: () => this.flip(n),
      style: 'font-size: 11px; border-radius: 10px; padding: 2px 8px; background: ' + COLORS[n] + '22; border: 1px solid ' + COLORS[n] + '66; color: ' + COLORS[n] + ';',
    })).concat(Object.keys(s.formats).filter(f => s.formats[f]).map(f => ({
      label: f, remove: () => this.format(f),
      style: 'font-size: 11px; border-radius: 10px; padding: 2px 8px; background: #1B1B20; border: 1px solid #2A2A2A; color: #C8C8D0;',
    })));
    const hints = {
      Practices: 'The switch enables a practice for the session. Shown or hidden filters every pane, without disabling it.',
      Formats: 'Formats every pane shows.', Panes: 'Turn panes on or off; ◇ makes a pane the parent.', Rules: '',
    };
    return {
      stages: STAGES.map(name => ({
        name, pick: () => this.setState({ stage: name }),
        style: 'border: none; border-radius: 4px; padding: 4px 10px; ' + (name === s.stage ? 'background: #2A2A33; color: #E8E8ED; font-weight: 600;' : 'background: transparent; color: #6B6B78;'),
      })),
      groups: groups.map(([label, count]) => ({
        label, count, open: () => this.toggleOpen(label),
        style: btn + 'background: ' + (s.open === label ? '#1B1B20' : 'transparent') + '; border: 1px solid ' + (s.open === label ? '#4F8EF7' : '#2A2A2A') + '; color: #E8E8ED;',
      })),
      openPanes: () => this.toggleOpen('Panes'),
      parentTitle: c.parent, syncAll: () => this.syncAll(), applied,
      popoverStyle: s.open && s.open !== 'Rules' ? 'position: absolute; top: 42px; left: ' + ({ Practices: 470, Formats: 590, Panes: 760 }[s.open]) + 'px; width: 300px; background: #16161A; border: 1px solid #2A2A2A; border-radius: 8px; padding: 10px; box-shadow: 0 8px 24px rgba(0,0,0,0.5); z-index: 5;' : 'display: none',
      popoverTitle: (s.open || '').toUpperCase(), popoverHint: hints[s.open] || '', rows: this.rows(),
      panes: panesBelow(s),
    };
  }
}
'''

# Option B: a ribbon with the session on the left, the stage x practice matrix in the middle, the pane layout map on the right.
B_BODY = '''
<div style="background: #111113; border-bottom: 1px solid #2A2A2A; display: flex; gap: 0; height: 168px">
<div style="width: 210px; padding: 12px 14px; border-right: 1px solid #1F1F24; display: flex; flex-direction: column; gap: 6px">
<div style="color: #6B6B78; font-size: 10px; letter-spacing: 0.08em">REPO</div>
<div style="font-weight: 600">abd-cdd ▾</div>
<div style="color: #6B6B78; font-size: 10px; letter-spacing: 0.08em; margin-top: 4px">SESSION</div>
<div style="font-weight: 600">graph-fixes ▾</div>
<div style="color: #6B6B78; font-size: 11px; font-family: 'JetBrains Mono', monospace">branch graph-fixes · v41</div>
<span style="flex-grow: 1"></span>
<button type="button" style="background: #E5531A; border: none; border-radius: 6px; padding: 6px 10px; color: #0B0B0B; font-weight: 600">Send to chat ▸</button>
</div>
<div style="flex-grow: 1; padding: 8px 14px; display: flex; flex-direction: column; gap: 2px; min-width: 0">
<div style="display: grid; grid-template-columns: 190px repeat(4, 1fr); gap: 2px; align-items: center">
<span style="color: #6B6B78; font-size: 10px; letter-spacing: 0.08em">PRACTICE</span>
<sc-for list="{{stages}}" as="stage" hint-placeholder-count="4">
<button type="button" onClick="{{stage.pick}}" style="{{stage.style}}">{{stage.name}}</button>
</sc-for>
</div>
<sc-for list="{{matrix}}" as="row" hint-placeholder-count="5">
<div style="{{row.style}}">
<div style="display: flex; align-items: center; gap: 8px">
<button type="button" onClick="{{row.enable}}" title="{{row.enableTip}}" style="background: none; border: none; padding: 0"><span style="{{row.switch}}"><span style="{{row.knob}}"></span></span></button>
<button type="button" onClick="{{row.flip}}" title="{{row.flipTip}}" style="{{row.nameStyle}}">{{row.name}}</button>
</div>
<sc-for list="{{row.cells}}" as="cell" hint-placeholder-count="4">
<span style="{{cell.style}}">{{cell.label}}</span>
</sc-for>
</div>
</sc-for>
<div style="color: #6B6B78; font-size: 10px; padding-top: 4px">The switch enables a practice for the session · clicking its name shows or hides it in every pane · the highlighted column is the stage</div>
</div>
<div style="width: 330px; padding: 10px 14px; border-left: 1px solid #1F1F24; display: flex; flex-direction: column; gap: 6px">
<div style="display: flex; align-items: center"><span style="color: #6B6B78; font-size: 10px; letter-spacing: 0.08em; flex-grow: 1">PANES</span><button type="button" onClick="{{syncAll}}" style="background: transparent; border: 1px solid #2A2A2A; border-radius: 4px; padding: 2px 8px; color: #E8E8ED; font-size: 11px">⟳ Sync all</button></div>
<div style="display: flex; gap: 3px; height: 34px">
<sc-for list="{{layout}}" as="tile" hint-placeholder-count="3">
<div style="{{tile.style}}">{{tile.label}}</div>
</sc-for>
</div>
<div style="display: grid; grid-template-columns: 1fr 1fr; gap: 3px 10px">
<sc-for list="{{toggles}}" as="t" hint-placeholder-count="6">
<div style="display: flex; align-items: center; gap: 6px; font-size: 11px">
<button type="button" onClick="{{t.turn}}" style="background: none; border: none; padding: 0"><span style="{{t.switch}}"><span style="{{t.knob}}"></span></span></button>
<span style="{{t.nameStyle}}">{{t.title}}</span>
<button type="button" onClick="{{t.parent}}" title="Make it the parent" style="{{t.parentStyle}}">{{t.parentMark}}</button>
</div>
</sc-for>
</div>
</div>
</div>
'''

B_JS = '''
class Component extends Base {
  renderVals() {
    const s = this.state;
    const col = STAGES.indexOf(s.stage);
    const on = s.panes.filter(p => p.on), total = on.reduce((t, p) => t + p.width, 0) || 1;
    return {
      stages: STAGES.map((name, i) => ({
        name, pick: () => this.setState({ stage: name }),
        style: 'border: none; border-radius: 4px; padding: 4px 6px; text-align: left; font-size: 11px; ' + (i === col ? 'background: #1F2A40; color: #E8E8ED; font-weight: 600;' : 'background: transparent; color: #6B6B78;'),
      })),
      matrix: Object.keys(s.practices).map(name => {
        const p = s.practices[name];
        return {
          name, enable: () => this.enable(name), flip: () => this.flip(name),
          enableTip: p.enabled ? 'Disable for this session' : 'Enable for this session',
          flipTip: p.enabled ? (p.on ? 'Hide in every pane' : 'Show in every pane') : 'Enable it first',
          switch: switchStyle(p.enabled), knob: knobStyle(p.enabled),
          nameStyle: 'background: none; border: none; padding: 0; text-align: left; font-weight: 600; color: ' + (p.enabled ? (p.on ? COLORS[name] : '#6B6B78') : '#3A3A42') + ';' + (p.enabled && !p.on ? ' text-decoration: line-through;' : ''),
          style: 'display: grid; grid-template-columns: 190px repeat(4, 1fr); gap: 2px; align-items: center; padding: 2px 0;' + (p.enabled ? '' : ' opacity: 0.35;'),
          cells: FIDELITIES[name].map((f, i) => ({
            label: f,
            style: 'font-size: 11px; border-radius: 4px; padding: 3px 6px; text-align: center; ' + (!f ? 'visibility: hidden;' : i === col && p.enabled && p.on
              ? 'background: ' + COLORS[name] + '; color: #0B0B0B; font-weight: 600;'
              : 'background: ' + (i === col ? '#1F2A40' : '#16161A') + '; color: ' + (p.enabled ? '#9B9BA8' : '#3A3A42') + ';'),
          })),
        };
      }),
      layout: on.map(p => ({
        label: (p.parent ? '◆ ' : '') + p.title,
        style: 'flex: ' + (p.width / total) + ' 1 0; min-width: 0; overflow: hidden; white-space: nowrap; text-overflow: ellipsis; border-radius: 3px; font-size: 10px; padding: 3px 5px; background: #1B1B20; border: 1px solid ' + (p.parent ? '#4F8EF7' : '#2A2A2A') + '; color: #C8C8D0;',
      })),
      toggles: s.panes.map(p => ({
        title: p.title, turn: () => this.turn(p.title), parent: () => this.parent(p.title),
        switch: switchStyle(p.on), knob: knobStyle(p.on),
        nameStyle: 'flex-grow: 1; color: ' + (p.on ? '#E8E8ED' : '#6B6B78') + ';',
        parentMark: p.parent ? '◆' : '◇', parentStyle: 'background: none; border: none; padding: 0; color: ' + (p.parent ? '#4F8EF7' : '#3A3A42') + ';',
      })),
      syncAll: () => this.syncAll(),
      panes: panesBelow(s),
    };
  }
}
'''

# Option C: one quiet line with a breadcrumb, a command field and summary pills; Guidance opens a full-width drawer.
C_BODY = '''
<div style="background: #111113; border-bottom: 1px solid #2A2A2A">
<div style="height: 40px; display: flex; align-items: center; gap: 10px; padding: 0 12px">
<span style="color: #9B9BA8">abd-cdd</span><span style="color: #3A3A42">›</span><b>graph-fixes</b><span style="color: #3A3A42">›</span><span style="color: #4F8EF7; font-weight: 600">{{stage}}</span>
<div style="width: 340px; display: flex; align-items: center; gap: 8px; background: #0B0B0B; border: 1px solid #2A2A2A; border-radius: 6px; padding: 5px 10px; color: #6B6B78; margin-left: 8px"><span style="font-family: 'JetBrains Mono', monospace; font-size: 10px; border: 1px solid #2A2A2A; border-radius: 3px; padding: 0 4px">Ctrl K</span>Filter practices, formats, rules, panes…</div>
<sc-for list="{{pills}}" as="pill" hint-placeholder-count="4">
<span style="{{pill.style}}">{{pill.label}}</span>
</sc-for>
<span style="flex-grow: 1"></span>
<button type="button" onClick="{{toggleDrawer}}" style="{{drawerButton}}">Guidance {{drawerMark}}</button>
<button type="button" style="background: #E5531A; border: none; border-radius: 6px; padding: 6px 12px; color: #0B0B0B; font-weight: 600">Send to chat ▸</button>
</div>
<div style="{{drawerStyle}}">
<div style="display: flex; flex-direction: column; gap: 4px">
<div style="color: #6B6B78; font-size: 10px; letter-spacing: 0.08em; padding-bottom: 4px">STAGE</div>
<sc-for list="{{stages}}" as="stage" hint-placeholder-count="4">
<button type="button" onClick="{{stage.pick}}" style="{{stage.style}}">{{stage.name}}</button>
</sc-for>
</div>
<div style="display: flex; flex-direction: column; gap: 2px">
<div style="display: flex; color: #6B6B78; font-size: 10px; letter-spacing: 0.08em; padding-bottom: 4px"><span style="flex-grow: 1">PRACTICES</span><span style="width: 56px; text-align: center">ENABLED</span><span style="width: 40px; text-align: center">SHOWN</span></div>
<sc-for list="{{practices}}" as="row" hint-placeholder-count="5">
<div style="{{row.style}}">
<span style="{{row.dot}}"></span><span style="flex-grow: 1">{{row.name}}</span>
<button type="button" onClick="{{row.enable}}" title="{{row.enableTip}}" style="width: 56px; background: none; border: none; padding: 0; display: flex; justify-content: center"><span style="{{row.switch}}"><span style="{{row.knob}}"></span></span></button>
<button type="button" onClick="{{row.flip}}" title="{{row.flipTip}}" style="{{row.eyeStyle}}">{{row.eye}}</button>
</div>
</sc-for>
</div>
<div style="display: flex; flex-direction: column; gap: 4px">
<div style="color: #6B6B78; font-size: 10px; letter-spacing: 0.08em; padding-bottom: 4px">FORMATS</div>
<sc-for list="{{formats}}" as="f" hint-placeholder-count="4">
<button type="button" onClick="{{f.toggle}}" style="{{f.style}}">{{f.mark}} {{f.name}}</button>
</sc-for>
</div>
<div style="display: flex; flex-direction: column; gap: 2px">
<div style="display: flex; color: #6B6B78; font-size: 10px; letter-spacing: 0.08em; padding-bottom: 4px"><span style="flex-grow: 1">PANES</span><button type="button" onClick="{{syncAll}}" style="background: none; border: none; color: #9B9BA8; font-size: 10px; letter-spacing: 0.08em">⟳ SYNC ALL</button></div>
<sc-for list="{{toggles}}" as="t" hint-placeholder-count="6">
<div style="display: flex; align-items: center; gap: 8px; padding: 2px 0">
<button type="button" onClick="{{t.turn}}" style="background: none; border: none; padding: 0"><span style="{{t.switch}}"><span style="{{t.knob}}"></span></span></button>
<span style="{{t.nameStyle}}">{{t.title}}</span>
<button type="button" onClick="{{t.sync}}" title="Follow the parent" style="{{t.syncStyle}}">{{t.syncMark}}</button>
<button type="button" onClick="{{t.parent}}" title="Make it the parent" style="{{t.parentStyle}}">{{t.parentMark}}</button>
</div>
</sc-for>
</div>
</div>
</div>
'''

C_JS = '''
class Component extends Base {
  constructor(props) { super(props); this.state.open = 'drawer'; }
  renderVals() {
    const s = this.state, c = this.counts(), open = s.open === 'drawer';
    const pill = 'font-size: 11px; border-radius: 10px; padding: 2px 8px; background: #1B1B20; border: 1px solid #2A2A2A; color: #C8C8D0;';
    const shown = Object.keys(s.practices).filter(n => s.practices[n].on);
    return {
      stage: s.stage,
      pills: [
        { label: shown.join(', ') || 'no practice shown', style: pill },
        { label: Object.keys(s.formats).filter(f => s.formats[f]).join(', '), style: pill },
        { label: c.panesOn + ' panes · ◆ ' + c.parent, style: pill },
      ],
      toggleDrawer: () => this.toggleOpen('drawer'), drawerMark: open ? '▴' : '▾',
      drawerButton: 'border-radius: 6px; padding: 5px 12px; background: ' + (open ? '#1B1B20' : 'transparent') + '; border: 1px solid ' + (open ? '#4F8EF7' : '#2A2A2A') + '; color: #E8E8ED;',
      drawerStyle: open ? 'display: grid; grid-template-columns: 150px 300px 170px 1fr; gap: 28px; padding: 12px 16px 14px; border-top: 1px solid #1B1B20; background: #0F0F11;' : 'display: none',
      stages: STAGES.map(name => ({
        name, pick: () => this.setState({ stage: name }),
        style: 'text-align: left; border: none; border-radius: 4px; padding: 4px 8px; ' + (name === s.stage ? 'background: #1F2A40; color: #E8E8ED; font-weight: 600;' : 'background: transparent; color: #9B9BA8;'),
      })),
      practices: Object.keys(s.practices).map(name => {
        const p = s.practices[name];
        return {
          name, enable: () => this.enable(name), flip: () => this.flip(name),
          enableTip: p.enabled ? 'Disable for this session' : 'Enable for this session',
          flipTip: p.enabled ? (p.on ? 'Hide in every pane' : 'Show in every pane') : 'Enable it first',
          switch: switchStyle(p.enabled), knob: knobStyle(p.enabled),
          dot: 'width: 8px; height: 8px; border-radius: 4px; background: ' + COLORS[name] + ';',
          eye: p.enabled ? (p.on ? '◉' : '○') : '·',
          eyeStyle: 'width: 40px; background: none; border: none; padding: 0; color: ' + (p.enabled ? COLORS[name] : '#3A3A42') + ';',
          style: 'display: flex; align-items: center; gap: 8px; padding: 3px 0;' + (p.enabled ? '' : ' opacity: 0.35;'),
        };
      }),
      formats: Object.keys(s.formats).map(name => ({
        name, toggle: () => this.format(name), mark: s.formats[name] ? '☑' : '☐',
        style: 'text-align: left; background: none; border: none; padding: 2px 0; color: ' + (s.formats[name] ? '#E8E8ED' : '#6B6B78') + ';',
      })),
      toggles: s.panes.map(p => ({
        title: p.title, turn: () => this.turn(p.title), parent: () => this.parent(p.title), sync: () => this.sync(p.title),
        switch: switchStyle(p.on), knob: knobStyle(p.on),
        nameStyle: 'width: 120px; color: ' + (p.on ? '#E8E8ED' : '#6B6B78') + ';',
        syncMark: p.parent ? '' : p.synced ? '⟳ follows' : '⟳ off',
        syncStyle: 'width: 70px; text-align: left; background: none; border: none; padding: 0; font-size: 11px; color: ' + (p.synced ? '#9B9BA8' : '#3A3A42') + ';',
        parentMark: p.parent ? '◆ parent' : '◇', parentStyle: 'background: none; border: none; padding: 0; font-size: 11px; color: ' + (p.parent ? '#4F8EF7' : '#3A3A42') + ';',
      })),
      syncAll: () => this.syncAll(),
      panes: panesBelow(s),
    };
  }
}
'''

write('GuidancePanelOptionA.dc.html', 'Guidance panel option A: filter bar with popovers', A_BODY, A_JS, 560)
write('GuidancePanelOptionB.dc.html', 'Guidance panel option B: practice matrix ribbon', B_BODY, B_JS, 560)
write('GuidancePanelOptionC.dc.html', 'Guidance panel option C: command bar with a guidance drawer', C_BODY, C_JS, 560)
print('ok')
