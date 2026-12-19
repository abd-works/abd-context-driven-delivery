"""The fixture bar every fixture-driven Claude Design screen shows, and the methods behind it.

The bar holds one list: the story's scenarios, plus dev mode's seed paste for the screen's path when it has one. Picking
a scenario loads its fixture and types the values it enters (``fromFixture(...).entered`` or its state), so one choice
both seeds the data and fills the form. Opened on its own the list starts on *Load a scenario…* and nothing loads until one is picked; inside the story
explorer it loads the explorer's scenario, and picking another moves the explorer's tree to it. Every scenario is
loaded and moved to by path: the story's, the scenario's, and an outline row's place among its rows, as the explorer
hands them (``storyId``, ``scenarioId``, ``row``) and the fixtures bundle lists them. ``follow(event, story)``, story the
next story's path, moves the explorer to the next story, or lets the link open the next screen when the screen stands alone. See
``story_canvas.md``, the UX practice's Claude Design recipe, which builds each prototype screen as a
*FixtureScreen*. Inside the explorer, on a step group where the Customer acts, the screen types its filled fields
back in a character at a time, so the reader sees what the Customer enters."""

from dataclasses import dataclass

from cdd_guidance.practices.ux.model.claude_design.look import ACCENT, BACKGROUND, BORDER, TEXT

# The attribute that marks the bar as the canvas's own control rather than the product's screen: the story canvas walk
# (``screen_render.cjs``) leaves every element carrying it out of the text a screen shows, so a value named only in the
# bar's list of scenarios never counts as shown.
CANVAS_CONTROL = "data-canvas-control"

BAR = ('<div ' + CANVAS_CONTROL + ' style="display: flex; gap: 8px; align-items: center; padding: 8px 12px; background: ' + BACKGROUND
       + '; border-bottom: 1px solid ' + BORDER + '; font: 600 12px/1 ui-monospace, Consolas, monospace">\n'
       '<a href="/Main.dc.html" aria-label="Back to the story map" style="padding: 6px 10px; border: 1px solid ' + BORDER
       + '; border-radius: 4px; background: ' + BACKGROUND + '; color: ' + TEXT + '; text-decoration: none">← Story map</a>\n'
       '<select aria-label="Scenario" value="{{scenario}}" onChange="{{pickScenario}}" style="max-width: 520px; padding: 6px 8px; border: 1px solid '
       + ACCENT + '; border-radius: 4px; background: ' + BACKGROUND + '; color: ' + TEXT + '">\n'
       '<sc-for list="{{scenarioOptions}}" as="o" hint-placeholder-count="3"><option value="{{o.value}}">{{o.label}}</option></sc-for>\n'
       '</select>\n'
       '__EDIT_LINK__</div>\n')

# The fixtures bundle loads after the screen; a screen asks for it this many times, this many milliseconds apart, and
# then shows itself without one.
FIXTURE_TRIES = 50
FIXTURE_WAIT_MILLISECONDS = 100

# On a step group where the Customer acts (the explorer's stepKind is 'when'), the screen types back in what its fields
# hold: it waits this long for the step's values to be drawn, clears the fields, and types each one in, a character
# this many milliseconds apart and a pause between fields, so the reader sees what the Customer enters.
ENTRY_SETTLE_MILLISECONDS = 200
ENTRY_CHARACTER_MILLISECONDS = 50
ENTRY_FIELD_PAUSE_MILLISECONDS = 150
# The fields a Customer types into: text-like inputs and text areas, in document order.
ENTRY_FIELDS = ('input:not([type]), input[type="text"], input[type="email"], input[type="password"], input[type="tel"], '
                'input[type="number"], input[type="search"], textarea')

# What a screen logs (console.error) when it cannot draw its scenario: no fixtures bundle loaded, the bundle holds no
# fixture for the scenario, or loading or drawing it failed. The line goes on with ``Story › Scenario - reason``. The
# story canvas walk reads the line from the screen's render and names that screen as not drawn (``ScenarioNotLoaded``).
SCENARIO_NOT_LOADED = "Canvas fixtures: scenario not loaded:"


class ScenarioNotLoaded:
    """The line a fixture screen logs when it cannot draw the scenario at *place* (``Story › Scenario``)."""

    def __init__(self, place: str) -> None:
        self.opening = f"{SCENARIO_NOT_LOADED} {place} - "

    def reason_in(self, warnings: list) -> str:
        """Why the screen could not draw the scenario, from the warnings its render gave; empty when it drew it."""
        return next((warning[len(self.opening):] for warning in warnings if warning.startswith(self.opening)), "")


# Methods every fixture-driven screen shares. The screen supplies STORY, SCENARIO, PATH, and fromFixture(repositories,
# scenario, examples, step, bindings) returning the state that scenario shows at the step group the explorer selects, and
# paste(field) mapping one pasted field into state. The fixture is loaded through as many of the scenario's actions (its
# Whens) as the step group follows (stepIndex: 0 before the first action, n after the n-th), so a Then shows what the
# action left in the real domain; bindings are what the scenario's steps bound by name, such as a cart never stored.
# On an outline's row, once its state is drawn, showRow centres the part of the screen whose whole text is the row's
# name (its example column, such as a plan's name, or the scenario's name after its ': ') in the scroll container that
# holds it, outside the fixture bar, trying again while the view draws: the reader who picks a row sees its own subject,
# and neither the canvas nor the explorer pans, as scrollIntoView would make them. It scrolls once per row, so moving
# through the row's steps leaves the screen where the reader put it.
# Once a step group's state is drawn, replayEntries types the screen's filled fields back in when the Customer acts on
# that group (stepKind 'when'): it writes only what the field shows, through the field's native value setter and with no
# input event, so neither React nor the domain sees it, and it ends on exactly the value React drew. A redraw that
# changes a field mid-way, a new step group, or unmounting stops it and leaves React's values; reduced motion skips it.
METHODS = '''fixtures() {
return typeof CanvasFixtures !== 'undefined' ? CanvasFixtures : null;
}
whenFixtures(then) {
let tries = 0;
const wait = () => { if (this.fixtures() || tries++ >= __TRIES__) { then(this.fixtures()); return; } setTimeout(wait, __WAIT__); };
wait();
}
componentDidMount() {
this.whenFixtures(() => this.forceUpdate());
if (this.props.scenarioId) this.followExplorer();
}
componentWillUnmount() {
this.stopEntries();
}
componentDidUpdate(previous) {
if (this.props.scenarioId && (previous.scenarioId !== this.props.scenarioId || previous.row !== this.props.row || previous.step !== this.props.step || previous.stepIndex !== this.props.stepIndex)) {
this.stopEntries();
this.setState({ choice: null });
this.followExplorer();
}
}
followExplorer() {
this.whenFixtures(() => this.loadFromFixture(this.explorerChoice()));
}
storyName() {
return this.props.story || '__STORY__';
}
storyId() {
return this.props.storyId || '__STORY_ID__';
}
explorerChoice() {
return this.props.scenarioId ? { id: this.props.scenarioId, row: Number(this.props.row), name: this.props.scenario || '' } : null;
}
choice() {
return (this.state && this.state.choice) || this.explorerChoice();
}
scenarioName() {
const shown = this.choice();
return (shown && shown.name) || '__SCENARIO__';
}
actionsTaken(fixtures, choice) {
const taken = Math.max(0, Number(this.props.stepIndex) || 0);
return fixtures.actions ? Math.min(taken, fixtures.actions(this.storyId(), choice.id, choice.row)) : 0;
}
loadFromFixture(chosen) {
const fixtures = this.fixtures();
const choice = chosen || this.choice();
const place = this.storyName() + ' › ' + (choice ? choice.name : this.scenarioName());
if (!fixtures) { this.notLoaded(place, 'no fixtures bundle loaded'); return; }
if (!choice) { this.notLoaded(place, 'no scenario picked'); return; }
fixtures.load(this.storyId(), choice.id, this.actionsTaken(fixtures, choice), choice.row)
.then((repositories) => Promise.resolve(this.fromFixture(repositories, choice.name, fixtures.examples, this.props.step || '', fixtures.bindings ? fixtures.bindings() : {})))
.then((state) => this.setState(Object.assign({}, state, state && state.entered, { source: place }), () => { this.replayEntries(); this.showRow(choice); }))
.catch((problem) => this.notLoaded(place, problem));
}
exampleLabel(choice) {
let values = this.props.example || {};
if (typeof values === 'string') { try { values = JSON.parse(values); } catch (unread) { values = {}; } }
const named = String((values && values.example) || '').trim();
if (named) return named;
const name = String((choice && choice.name) || '');
return name.indexOf(': ') >= 0 ? name.slice(name.indexOf(': ') + 2).trim() : '';
}
rowElement(label) {
const frame = typeof document !== 'undefined' ? document.querySelector('[data-screen-id="' + this.screenId() + '"]') : null;
if (!frame) return null;
const said = (one) => String(one.textContent || '').replace(/\\s+/g, ' ').trim();
return Array.prototype.slice.call(frame.querySelectorAll('*'))
.filter((one) => !(one.closest && one.closest('[__CANVAS_CONTROL__]')) && (!one.children || !one.children.length))
.find((one) => said(one) === label) || null;
}
scrollContainer(found) {
for (let above = found.parentElement; above; above = above.parentElement) {
const overflow = typeof window !== 'undefined' && window.getComputedStyle ? window.getComputedStyle(above).overflowY : '';
if (['auto', 'scroll', 'overlay'].indexOf(overflow) >= 0 && above.scrollHeight > above.clientHeight) return above;
}
return null;
}
showRow(choice) {
if (!choice || !(Number(choice.row) >= 0)) { this.rowShown = null; return; }
const row = choice.id + '/' + choice.row;
if (this.rowShown === row) return;
this.rowShown = row;
const label = this.exampleLabel(choice);
if (!label) return;
let tries = 0;
const look = () => {
if (this.rowShown !== row) return;
const found = this.rowElement(label);
if (!found) { if (tries++ < __TRIES__) setTimeout(look, __WAIT__); return; }
const container = this.scrollContainer(found);
if (!container) return;
const shown = found.getBoundingClientRect();
const within = container.getBoundingClientRect();
container.scrollTop = Math.max(0, container.scrollTop + (shown.top - within.top) - (within.height - shown.height) / 2);
};
look();
}
notLoaded(place, problem) {
const reason = String(problem && problem.message || problem);
console.error('__NOT_LOADED__', place, '-', reason);
this.setState({ source: reason });
}
screenId() {
if (!this.screenKey) this.screenKey = 'screen-' + Math.random().toString(36).slice(2);
return this.screenKey;
}
reducedMotion() {
try { return Boolean(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches); } catch (problem) { return false; }
}
replayEntries() {
this.stopEntries();
if (this.props.stepKind !== 'when' || this.reducedMotion()) return;
const replay = { stopped: false, timer: null, fields: [] };
this.entryReplay = replay;
replay.timer = setTimeout(() => this.typeEntries(replay), __SETTLE__);
}
entryFields() {
const frame = typeof document !== 'undefined' ? document.querySelector('[data-screen-id="' + this.screenId() + '"]') : null;
if (!frame) return [];
return Array.prototype.slice.call(frame.querySelectorAll('__ENTRY_FIELDS__')).filter((field) => field.value && !field.disabled && !field.readOnly);
}
showValue(field, value) {
const owner = field.tagName === 'TEXTAREA' ? window.HTMLTextAreaElement : window.HTMLInputElement;
const described = owner && Object.getOwnPropertyDescriptor(owner.prototype, 'value');
if (described && described.set) described.set.call(field, value); else field.value = value;
}
typeEntries(replay) {
if (replay.stopped) return;
replay.fields = this.entryFields().map((field) => ({ field: field, value: field.value, shown: '' }));
replay.fields.forEach((entry) => this.showValue(entry.field, ''));
let at = 0;
const next = () => {
if (replay.stopped) return;
const entry = replay.fields[at];
if (!entry) { this.entryReplay = null; return; }
if (!entry.field.isConnected || entry.field.value !== entry.shown) { this.stopEntries(); return; }
if (entry.shown.length >= entry.value.length) { at += 1; replay.timer = setTimeout(next, __PAUSE__); return; }
entry.shown = entry.value.slice(0, entry.shown.length + 1);
this.showValue(entry.field, entry.shown);
replay.timer = setTimeout(next, __CHARACTER__);
};
next();
}
stopEntries() {
const replay = this.entryReplay;
this.entryReplay = null;
if (!replay) return;
replay.stopped = true;
clearTimeout(replay.timer);
replay.fields.forEach((entry) => { if (entry.field.value === entry.shown && entry.shown !== entry.value) this.showValue(entry.field, entry.value); });
}
pasteSeedData() {
const paste = this.fixtures() && this.fixtures().pasteFor('__PATH__');
if (!paste) return;
const state = { source: 'pasted: ' + paste.title };
paste.fields.forEach((field) => Object.assign(state, this.paste(field)));
this.setState(state);
}
choices() {
const fixtures = this.fixtures();
return (fixtures && fixtures.scenarios(this.storyId())) || [];
}
pickScenario(picked) {
if (!picked) return;
if (picked === 'dev-seed') { this.pasteSeedData(); return; }
const choice = this.choices()[Number(picked)];
if (!choice) return;
this.setState({ choice: choice });
this.loadFromFixture(choice);
if (this.props.go) this.props.go(this.storyId(), choice.id, choice.row, 0);
}
follow(event, story) {
if (!this.props.go) return;
if (event && event.preventDefault) event.preventDefault();
this.props.go(story, '', -1, 0);
}
barVals() {
const fixtures = this.fixtures();
const choices = this.choices();
const shown = this.choice();
const at = shown ? choices.findIndex((one) => one.id === shown.id && one.row === shown.row) : -1;
const paste = fixtures && fixtures.pasteFor('__PATH__');
const options = choices.map((one, k) => ({ value: String(k), label: one.name }));
return {
screenId: this.screenId(),
inExplorer: Boolean(this.props.scenarioId),
scenario: at >= 0 ? String(at) : '',
scenarioOptions: [{ value: '', label: 'Load a scenario…' }].concat(options, paste ? [{ value: 'dev-seed', label: 'Dev seed: ' + paste.title }] : []),
pickScenario: (event) => this.pickScenario(event.target.value),
source: (this.state && this.state.source) || 'no fixture loaded'
};
}
'''


EDIT_LINK = ('<sc-if value="{{inExplorer}}" hint-placeholder-val="{{ false }}"><a href="__ARTBOARD__" title="Edit this screen on its own artboard" '
             'style="padding: 6px 10px; border: 1px solid ' + ACCENT + '; border-radius: 4px; background: ' + ACCENT + '; color: ' + BACKGROUND
             + '; text-decoration: none">Edit</a></sc-if>\n')


def _bar(artboard: str = "") -> str:
    """The bar for a screen whose own artboard is *artboard* (its canvas path, e.g. ``/screens/select-plan.dc.html``).
    Inside the story explorer it adds **Edit**: the explorer draws the screen through ``dc-import``, so an edit there
    would land on the explorer; the link moves Play to the screen's own artboard, where its markup lives."""
    return BAR.replace("__EDIT_LINK__", EDIT_LINK.replace("__ARTBOARD__", artboard) if artboard else "")


def _methods(source: "ScenarioSource") -> str:
    """The shared methods for a screen whose fixtures come from *source*."""
    named = (METHODS.replace("__TRIES__", str(FIXTURE_TRIES)).replace("__WAIT__", str(FIXTURE_WAIT_MILLISECONDS))
             .replace("__SETTLE__", str(ENTRY_SETTLE_MILLISECONDS)).replace("__CHARACTER__", str(ENTRY_CHARACTER_MILLISECONDS))
             .replace("__PAUSE__", str(ENTRY_FIELD_PAUSE_MILLISECONDS)).replace("__ENTRY_FIELDS__", ENTRY_FIELDS)
             .replace("__NOT_LOADED__", SCENARIO_NOT_LOADED).replace("__CANVAS_CONTROL__", CANVAS_CONTROL))
    return (named.replace("__STORY_ID__", source.story_path).replace("__STORY__", source.story)
            .replace("__SCENARIO__", source.scenario).replace("__PATH__", source.path))


@dataclass(frozen=True)
class ScenarioSource:
    """Where a screen's fixtures come from: its *story*, by name for what the screen reports, and by the path the
    fixtures bundle loads its scenarios by (*story_path*), the *scenario* it opens on, and the screen *path* its dev
    seed paste is for."""

    story: str
    story_path: str
    scenario: str
    path: str


# A fixture screen's page: its head, the bar at the top of its root element, its body, and its script.
_SCREEN_PAGE = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<script src="./support.js"></script>
{head}
</head>
<body>
<x-dc>
<helmet>
<style>
body{{margin:0}}
a.button-primary{{display:inline-flex;align-items:center;justify-content:center;text-decoration:none}}
</style>
</helmet>
<div class="{root_class}" data-screen-id="{{{{screenId}}}}">
{bar}{body}
</div>
</x-dc>
{component}</body>
</html>
'''


@dataclass(frozen=True)
class FixtureScreen:
    """A whole fixture-driven screen artboard: *head* (stylesheets, the fixtures script), the bar at the top of the
    ``root_class`` element, *body* inside it, and a ``DCLogic`` class with the shared methods, *own_methods* (its
    ``fromFixture`` and ``paste``), and ``renderVals`` returning the bar's values with *vals* (JS object entries;
    ``st`` is the state). *width* and *height* are the screen's own size (``$preview``), which the canvas sizes its board
    and its place in the story explorer by. *artboard* is the screen's own canvas path, for the explorer's Edit link."""

    title: str
    head: str
    root_class: str
    body: str
    source: ScenarioSource
    own_methods: str
    vals: str
    width: int = 390
    height: int = 844
    artboard: str = ""

    @property
    def html(self) -> str:
        return _SCREEN_PAGE.format(title=self.title, head=self.head, root_class=self.root_class, body=self.body, bar=_bar(self.artboard),
                                   component=self._component)

    @property
    def _component(self) -> str:
        """The screen's script: the bar's shared methods, the screen's own, and the values it renders."""
        own_methods, vals, width, height = self.own_methods, self.vals, self.width, self.height
        return f'''<script type="text/x-dc" data-dc-script data-props='{{"story":{{"editor":null}},"scenario":{{"editor":null}},"step":{{"editor":null}},"stepIndex":{{"editor":null}},"stepKind":{{"editor":null}},"storyId":{{"editor":null}},"scenarioId":{{"editor":null}},"row":{{"editor":null}},"example":{{"editor":null}},"go":{{"editor":null}},"$preview":{{"width":{width},"height":{height}}}}}'>
class Component extends DCLogic {{
{_methods(self.source)}{own_methods}renderVals() {{
const st = this.state || {{}};
return Object.assign(this.barVals(), {{
{vals}
}});
}}
}}
</script>
'''
