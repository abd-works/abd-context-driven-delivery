"""Mamba spec for a fixture-driven screen artboard's script, parsed as JavaScript. Heavy: runs Node."""

import json
import re
import shutil
import subprocess
from pathlib import Path

from expects import equal, expect
from mamba import before, context, description, it

from cdd_guidance.practices.ux.model.claude_design.fixture_screen import FixtureScreen, ScenarioSource
from space.session.spec_support.spec_folders import SPEC_FOLDERS


# Runs a screen's typing replay on a stand-in page: an email, a password, and a code split over three one-character
# boxes, each field's value read and written through HTMLInputElement's own value property, on a clock that runs
# without waiting. REDRAW_AT is the write after which React draws a field again (0: never).
REPLAY = """
let now = 0; const timers = [];
globalThis.setTimeout = (callback, ms) => { timers.push({ at: now + (Number(ms) || 0), callback }); return timers.length; };
globalThis.clearTimeout = (id) => { if (timers[id - 1]) timers[id - 1].callback = null; };
globalThis.window = globalThis;
window.matchMedia = (query) => ({ matches: REDUCED && query === '(prefers-reduced-motion: reduce)' });
const writes = []; const events = [];
class HTMLInputElement {}
Object.defineProperty(HTMLInputElement.prototype, 'value', { get() { return this.held; }, set(value) { this.held = value; writes.push([this.name, value]); } });
window.HTMLInputElement = HTMLInputElement;
const field = (name, value) => Object.assign(Object.create(HTMLInputElement.prototype), { name, held: value, tagName: 'INPUT', isConnected: true, dispatchEvent: () => events.push(name) });
const fields = [field('email', 'a@b.co'), field('password', 'pw12'), field('code1', '4'), field('code2', '2'), field('code3', '7')];
let screenId = null;
globalThis.document = { querySelector: (selector) => (selector === '[data-screen-id="' + screenId + '"]' ? { querySelectorAll: () => fields } : null) };
class DCLogic { constructor() { this.props = {}; this.state = null; } setState(next, done) { this.state = Object.assign({}, this.state || {}, next); if (done) done(); } forceUpdate() {} }
const Component = new Function('DCLogic', SCRIPT + '; return Component;')(DCLogic);
const screen = new Component();
screen.props = { story: 'Create Account', scenario: 'Create an account', stepIndex: 0, stepKind: KIND };
screenId = screen.screenId();
screen.replayEntries();
while (timers.some((timer) => timer.callback)) {
  const next = timers.filter((timer) => timer.callback).sort((a, b) => a.at - b.at)[0];
  const callback = next.callback; next.callback = null; now = next.at; callback();
  if (REDRAW_AT && writes.length >= REDRAW_AT && !fields[0].redrawn) { fields[0].redrawn = true; fields[0].held = 'redrawn@b.co'; }
}
console.log(JSON.stringify({ writes, events, values: fields.map((f) => f.held), took: now }));
"""


def replay(script, kind="when", reduced=False, redraw_at=0):
    code = (REPLAY.replace("SCRIPT", repr(script)).replace("KIND", json.dumps(kind)).replace("REDUCED", json.dumps(reduced))
            .replace("REDRAW_AT", str(redraw_at)))
    node = subprocess.run([shutil.which("node") or "node", "-e", code], capture_output=True, text=True, check=True)
    return json.loads(node.stdout)


with description("a fixture-driven screen") as self:
    with before.all:
        self.html = FixtureScreen(
            title="Select plan",
            head="",
            root_class="plans",
            body="<main></main>",
            source=ScenarioSource("Select Plan", "st-slpln1", "Pick the cheapest plan", "/plans"),
            own_methods="fromFixture(repositories) { return {}; }\n",
            vals="plan: st.plan",
            artboard="/screens/select-plan.dc.html",
        ).html
        self.script = re.search(r"data-dc-script[^>]*>(.*)</script>", self.html, re.S).group(1)

    with context("with its script read as JavaScript"):
        with it("should parse"):
            script = Path(SPEC_FOLDERS.made()) / "screen.js"
            script.write_text("class DCLogic {}\n" + self.script, encoding="utf-8")
            checked = subprocess.run([shutil.which("node") or "node", "--check", str(script)], capture_output=True, text=True)
            expect(checked.stderr).to(equal(""))

    with context("inside the story explorer, on a step group past the scenario's first action"):
        with it("should load the fixture through that action and hand the screen what the scenario bound"):
            run = """
const loaded = [];
globalThis.CanvasFixtures = {
  actions: () => 2,
  load: (story, scenario, actions) => { loaded.push([story, scenario, actions]); return Promise.resolve({}); },
  bindings: () => ({ cart: 'the cart after one action' }),
  examples: {}, scenarios: () => [], pasteFor: () => null,
};
class DCLogic { constructor() { this.props = {}; this.state = null; } setState(next) { this.state = Object.assign({}, this.state || {}, next); } forceUpdate() {} }
const Component = new Function('DCLogic', SCRIPT + '; return Component;')(DCLogic);
const screen = new Component();
screen.fromFixture = (repositories, scenario, examples, step, bindings) => ({ plan: bindings.cart });
screen.props = { story: 'Add Line To Cart', storyId: 'st-addlin', scenario: 'Add one more line', scenarioId: 'sc-onemor', row: -1, step: 'Then the cart holds Atlas and Ace', stepIndex: 1 };
screen.loadFromFixture();
setTimeout(() => console.log(JSON.stringify({ loaded, plan: screen.state.plan })), 10);
"""
            node = subprocess.run([shutil.which("node") or "node", "-e", run.replace("SCRIPT", repr(self.script))], capture_output=True, text=True, check=True)
            expect(node.stdout.strip()).to(equal('{"loaded":[["st-addlin","sc-onemor",1]],"plan":"the cart after one action"}'))

    with context("inside the story explorer, on a step group where the Customer acts"):
        with before.all:
            self.typed = replay(self.script)

        with it("should clear each field, then type each one back in a character at a time, one field after another"):
            email = [value for name, value in self.typed["writes"] if name == "email"]
            order = [name for name, _ in self.typed["writes"][5:]]
            expect((email, order.index("password") > order.index("email"), order[-1])).to(equal((["", "a", "a@", "a@b", "a@b.", "a@b.c", "a@b.co"], True, "code3")))

        with it("should end on exactly the values the scenario gave, a six-box code box by box among them"):
            expect(self.typed["values"]).to(equal(["a@b.co", "pw12", "4", "2", "7"]))

        with it("should send no input event, so neither React nor the domain sees the typing"):
            expect(self.typed["events"]).to(equal([]))

        with it("should type at a readable pace"):
            expect(1000 <= self.typed["took"] <= 3000).to(equal(True))

    with context("inside the story explorer, on a step group that only shows an outcome"):
        with it("should show the values at once, typing nothing"):
            shown = replay(self.script, kind="then")
            expect((shown["writes"], shown["values"])).to(equal(([], ["a@b.co", "pw12", "4", "2", "7"])))

    with context("for a reader who asks for reduced motion"):
        with it("should show the values at once, typing nothing"):
            shown = replay(self.script, reduced=True)
            expect((shown["writes"], shown["values"])).to(equal(([], ["a@b.co", "pw12", "4", "2", "7"])))

    with context("when React draws a field again while it is being typed"):
        with it("should stop and leave React's value, putting back the fields it had cleared"):
            shown = replay(self.script, redraw_at=7)
            expect(shown["values"]).to(equal(["redrawn@b.co", "pw12", "4", "2", "7"]))


# Runs a screen inside the story explorer on a stand-in page: its frame holds the fixture bar (its scenario list naming
# every row), the view's plan cards, each a heading of its own, and a scroll container the cards sit in, scrolled by
# its scrollTop; the view draws the cards only after its first redraw, as a view that asks the canvas routes for them
# does. CARDS names each card and where it sits; OVERFLOW is the container's overflow-y. The fixtures load each row's
# own Givens, here a cart holding the row's plan. CALLS is the props the explorer hands the screen, one after another,
# each followed by a redraw. Prints each load's row, the state each load left,
# every scrollTop the container was given, and whether anything called scrollIntoView.
EXPLORED_ROWS = """
const scrolledTo = []; let panned = false; const loads = [];
const container = { parentElement: null, clientHeight: 400, scrollHeight: 1600, get scrollTop() { return this.top || 0; },
  set scrollTop(value) { this.top = value; scrolledTo.push(value); }, getBoundingClientRect: () => ({ top: 100, height: 400 }) };
const element = (text, top, inBar) => ({ children: [], textContent: text, parentElement: inBar ? null : container,
  closest: (selector) => (inBar && selector === '[data-canvas-control]' ? {} : null),
  getBoundingClientRect: () => ({ top: top - (container.top || 0), height: 40 }), scrollIntoView() { panned = true; } });
const bar = [element('See the plan catalog: Atlas', 0, true), element('See the plan catalog: Data Freedom', 0, true)];
const cards = CARDS.map(([text, top]) => element(text, top));
let drawn = false;
let screenId = null;
globalThis.window = { getComputedStyle: (one) => ({ overflowY: one === container ? OVERFLOW : 'visible' }) };
globalThis.document = { querySelector: (selector) => (selector === '[data-screen-id="' + screenId + '"]'
  ? { querySelectorAll: () => { const all = bar.concat(drawn ? cards : []); drawn = true; return all; } } : null) };
globalThis.CanvasFixtures = { actions: () => 0, load: (story, scenario, actions, row) => { loads.push(row); return Promise.resolve({ cart: ['Atlas', 'Ace', 'Data Freedom'][row] || 'none' }); },
  bindings: () => ({}), examples: {}, scenarios: () => [], pasteFor: () => null };
class DCLogic { constructor() { this.props = {}; this.state = null; } setState(next, done) { this.state = Object.assign({}, this.state || {}, next); if (done) done(); } forceUpdate() {} }
const Component = new Function('DCLogic', SCRIPT + '; return Component;')(DCLogic);
const screen = new Component();
screen.fromFixture = (repositories) => ({ plan: repositories.cart });
screenId = screen.screenId();
const states = [];
const calls = CALLS;
const next = (at) => {
  if (at >= calls.length) { console.log(JSON.stringify({ loads, states, scrolledTo, panned })); return; }
  const previous = screen.props;
  screen.props = Object.assign({ story: 'Display Plans', storyId: 'st-displa', scenarioId: 'sc-catalo', step: '', stepIndex: 0 }, calls[at]);
  if (at === 0) screen.loadFromFixture(); else screen.componentDidUpdate(previous);
  setTimeout(() => { states.push(screen.state && screen.state.plan); next(at + 1); }, 400);
};
next(0);
"""


# The catalog's cards: a plan whose name starts with another's sits above that plan.
_CARDS = [["Atlas", 120], ["Data Freedom Plus", 700], ["Data Freedom", 1100], ["Essentials", 1400]]


def explored_rows(script, *calls, cards=None, overflow="auto"):
    code = (EXPLORED_ROWS.replace("SCRIPT", repr(script)).replace("CALLS", json.dumps(list(calls)))
            .replace("CARDS", json.dumps(cards if cards is not None else _CARDS)).replace("OVERFLOW", json.dumps(overflow)))
    node = subprocess.run([shutil.which("node") or "node", "-e", code], capture_output=True, text=True, check=True)
    return json.loads(node.stdout)


def _row(row, name, example=None, step_index=0):
    return {"row": row, "scenario": name, "example": example if example is not None else {}, "stepIndex": step_index}


# Canvas comment 324ce68b (version 7): clicking an outline's example row in the story explorer should show that row on
# the screen beside it; the review of card 9fcf39d19d9c asked for the row's own state, a scroll that moves only the
# screen, once per row, to the whole name.
with description("a fixture-driven screen inside the story explorer, on an outline row") as self:
    with before.all:
        self.script = re.search(r"data-dc-script[^>]*>(.*)</script>", FixtureScreen(
            title="Plans", head="", root_class="plans", body="<main></main>",
            source=ScenarioSource("Display Plans", "st-displa", "See the plan catalog", "/plans"),
            own_methods="fromFixture(repositories) { return {}; }\n", vals="plan: st.plan").html, re.S).group(1)

    with it("should load each picked row's own fixture, so the screen draws each row's own state"):
        shown = explored_rows(self.script, _row(0, "See the plan catalog: Atlas", {"example": "Atlas"}), _row(2, "See the plan catalog: Data Freedom", {"example": "Data Freedom"}))
        expect((shown["loads"], shown["states"])).to(equal(([0, 2], ["Atlas", "Data Freedom"])))

    with it("should scroll the screen's own scroll container to the part the row names, centring it, and pan nothing else"):
        shown = explored_rows(self.script, _row(2, "See the plan catalog: Data Freedom", {"example": "Data Freedom"}))
        expect((shown["scrolledTo"], shown["panned"])).to(equal(([820], False)))

    with it("should match the row's whole name, scrolling nothing when only a longer name that starts with it is shown"):
        shown = explored_rows(self.script, _row(2, "See the plan catalog: Data Freedom", {"example": "Data Freedom"}),
                              cards=[["Atlas", 120], ["Data Freedom Plus", 700]])
        expect((shown["scrolledTo"], shown["panned"])).to(equal(([], False)))

    with it("should scroll a container whose overflow is overlay, as one that scrolls"):
        shown = explored_rows(self.script, _row(2, "See the plan catalog: Data Freedom", {"example": "Data Freedom"}), overflow="overlay")
        expect(shown["scrolledTo"]).to(equal([820]))

    with it("should name the row by the scenario's name after its ': ' when its values give no example"):
        shown = explored_rows(self.script, _row(3, "See the plan catalog: Essentials"))
        expect(shown["scrolledTo"]).to(equal([1120]))

    with it("should not scroll again when the reader moves to another step of the same row"):
        shown = explored_rows(self.script, _row(2, "See the plan catalog: Data Freedom", {"example": "Data Freedom"}),
                              _row(2, "See the plan catalog: Data Freedom", {"example": "Data Freedom"}, step_index=1))
        expect(shown["scrolledTo"]).to(equal([820]))

    with it("should scroll nothing for a scenario that is no outline"):
        expect(explored_rows(self.script, _row(-1, "See the plan catalog"))["scrolledTo"]).to(equal([]))
