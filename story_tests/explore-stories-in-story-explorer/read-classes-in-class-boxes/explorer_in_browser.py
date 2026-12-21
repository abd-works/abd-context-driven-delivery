"""A rendered story explorer page run in a plain browser, for the e2e specs that drive its dock with a real mouse.

Claude Design draws an `.dc.html` page with its own runtime. This stands in for the little of it the explorer uses: the
x-dc template drawn with `sc-if`, `sc-for` and `{{ }}` values, each `on…` attribute bound to the function its value
names, the helmet's styles in the head, and the page's DCLogic component drawn again on each setState. A `dc-import`,
the prototype screen, is drawn as a grey placeholder. Test support only: Claude Design itself is never asked."""

from __future__ import annotations

import re
from pathlib import Path

_RUNTIME = r"""
class DCLogic { constructor() { this.props = {}; this.state = null; }
  setState(next) { this.state = Object.assign({}, this.state || {}, next); window.__draw(); }
  forceUpdate() { window.__draw(); } }
const valueOf = (expr, scope) => { try { return new Function('scope', 'with (scope) { return (' + expr + '); }')(scope); } catch (e) { return undefined; } };
const filled = (text, scope) => text.replace(/\{\{([\s\S]+?)\}\}/g, (w, expr) => { const v = valueOf(expr.trim(), scope); return v === undefined || v === null ? '' : String(v); });
const whole = (text) => { const m = /^\s*\{\{([\s\S]+?)\}\}\s*$/.exec(text || ''); return m ? m[1].trim() : null; };
function draw(node, scope, into) {
  if (node.nodeType === 3) { into.appendChild(document.createTextNode(filled(node.nodeValue, scope))); return; }
  if (node.nodeType !== 1) return;
  const tag = node.tagName.toLowerCase();
  if (tag === 'sc-if') { if (valueOf(whole(node.getAttribute('value')), scope)) node.childNodes.forEach((c) => draw(c, scope, into)); return; }
  if (tag === 'sc-for') { const list = valueOf(whole(node.getAttribute('list')), scope) || []; const as = node.getAttribute('as');
    list.forEach((item) => { const inner = Object.create(scope); inner[as] = item; node.childNodes.forEach((c) => draw(c, inner, into)); }); return; }
  if (tag === 'dc-import') { const ph = document.createElement('div'); ph.textContent = 'Prototype screen: ' + node.getAttribute('name');
    ph.style.cssText = 'padding:40px;border:1px dashed #2A2A2A;margin:16px'; into.appendChild(ph); return; }
  const el = document.createElement(tag);
  for (const attr of node.attributes) {
    if (attr.name.startsWith('hint-')) continue;
    const expr = whole(attr.value);
    if (attr.name.startsWith('on') && expr) { const fn = valueOf(expr, scope); if (typeof fn === 'function') el.addEventListener(attr.name.slice(2), fn); continue; }
    el.setAttribute(attr.name, filled(attr.value, scope));
  }
  node.childNodes.forEach((c) => draw(c, scope, el));
  into.appendChild(el);
}
"""

_START = """
const template = document.getElementById('dc').content;
const explorer = new Component();
let drawing = false;
window.__drawn = 0;
window.__draw = () => {
  if (drawing) return; drawing = true;
  requestAnimationFrame(() => {
    drawing = false;
    const root = document.getElementById('root'); root.innerHTML = '';
    template.childNodes.forEach((c) => draw(c, explorer.renderVals(), root));
    window.__drawn += 1;
    if (explorer.componentDidUpdate) explorer.componentDidUpdate();
  });
};
window.__draw();
if (explorer.componentDidMount) explorer.componentDidMount();
"""


def explorer_page(explorer: str, graph: str = "") -> str:
    """The explorer page, the text of a rendered `explorer.dc.html`, as one HTML page a plain browser runs, after the
    graph the canvas carries beside it (graph, the text of `project/graph.js`), which the explorer reads each class's
    card and examples from, as the canvas loads it before the explorer's logic."""
    style = re.search(r"<helmet>([\s\S]*?)</helmet>", explorer).group(1)
    body = re.sub(r"<helmet>[\s\S]*?</helmet>", "", re.search(r"<x-dc>([\s\S]*?)</x-dc>", explorer).group(1))
    script = re.search(r'<script type="text/x-dc"[^>]*>([\s\S]*?)</script>', explorer).group(1)
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Story explorer</title>{style}</head>'
            f'<body><template id="dc">{body}</template><div id="root"></div><script>{graph}</script>'
            f'<script>{_RUNTIME}\n{script}\n{_START}</script></body></html>')


def write_explorer_page(explorer: str, folder: Path, graph: str = "") -> Path:
    """Write the explorer page, with the graph the canvas carries beside it, into folder, and answer where it is."""
    page = folder / "explorer.html"
    page.write_text(explorer_page(explorer, graph), encoding="utf-8")
    return page
