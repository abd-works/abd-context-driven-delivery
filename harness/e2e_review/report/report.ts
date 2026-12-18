/**
 * Walk report: one self-contained `report.html` per run folder, built from the run (*Run*, `run.ts`) and its
 * screenshots, drawn on the sub-epic's stories and test runs as the knowledge graph holds them (*SubEpicStories*,
 * `story-tree.ts`): each step the run took is shown on the story step its result tested.
 * Each story shows its scenarios and each scenario its steps, in the order the scenarios file writes them, those with no
 * run too; each step shows its Given/When/Then text, the file and line it is written at, what it links to (the screen
 * it is shown on, the operation it invokes), its one screenshot, and the agent's verdict with its reason. A step the
 * run took that the story tree does not place is shown in a section that says so. This file only renders; what a run
 * holds and how it compares with another is *Run*'s.
 *
 * Copied from pml-web's `test-utils/legacy-compare/report.ts` and reduced to one run: no second system, no check kinds.
 * `npx tsx harness/e2e_review/report/report.ts .sessions/<release>/e2e-test-results/<epic>/<sub-epic>/<run>` rebuilds it.
 */

import { appendFileSync, existsSync, mkdirSync, readdirSync, readFileSync, statSync, writeFileSync } from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { PNG } from 'pngjs';

import { type Area, type Change, RESULTS_FILE, Run, type StepPair, type StepRow, SubEpicRuns, type Walk } from './run';
import { StoryTree, type SubEpicStories, type TreeLink, type TreeStep } from './story-tree';

export const REPORT_FILE = 'report.html';

/** One step as a page draws it: what the run holds of it (`item`, none for a step the run did not take), its text, and where the story tree writes it. */
type Drawn<Item> = { item?: Item; title: string; place: string; links: TreeLink[] };
type DrawnScenario<Item> = { story: string; scenario: string; place: string; steps: Drawn<Item>[] };
type DrawnStory<Item> = { name: string; place: string; scenarios: DrawnScenario<Item>[] };
/** A sub-epic as a page draws it: its title, its stories with each step the run took, and the steps no story places. */
type DrawnSubEpic<Item> = { title: string; stories: DrawnStory<Item>[]; unplaced: Drawn<Item>[] };
type Tally = { meets: number; misses: number; unjudged: number; failed: number; changed: number; notRun: number };

const ASSETS_DIR = path.join(path.dirname(fileURLToPath(import.meta.url)), 'assets');
const UNPLACED = 'Steps not placed on the knowledge graph';

/** Write the run's `report.html` and return its path. */
export function writeWalkReport(run: Run): string {
  const file = path.join(run.dir, REPORT_FILE);
  writeFileSync(file, renderPage(run.dir, drawnRun(run)));
  return file;
}

/**
 * Write the run's no-image report into the run history, `<historyDir>/<run>.html` (`<run>` is `<epic>/<sub-epic>`), and
 * add the run's counts and missed steps to `<historyDir>/summary.md`. Return the page's path. The history is never cleared.
 */
export function writeHistoryReport(run: Run, historyDir: string, named: string): string {
  const drawn = drawnRun(run);
  const file = path.join(historyDir, `${named}.html`);
  mkdirSync(path.dirname(file), { recursive: true });
  writeFileSync(file, renderPage(run.dir, drawn, false));
  appendFileSync(path.join(historyDir, 'summary.md'), renderSummaryMarkdown(named, drawn));
  return file;
}

/**
 * Write `<root>/story-map.html` and return its path: every sub-epic of the story tree, each drawn with its newest run
 * and linked to that run's own report, a sub-epic or story with no run too, then each sub-epic that ran but that the
 * tree does not hold. `root` is `e2e-test-results`; a run folder is `<epic>/<sub-epic>/<run>` and holds `results.json`.
 */
export function writeStoryMapReport(root: string): string {
  const tree = StoryTree.readFrom(root);
  const ran = new Set(runFolders(root).map(run => path.posix.dirname(run)));
  const folders = [...tree.subEpics.map(subEpic => subEpic.folder), ...[...ran].filter(folder => !tree.subEpic(folder)).sort()];
  const groups: DrawnSubEpic<StepRow>[] = [];
  const reportOf = new Map<string, string>();
  for (const folder of folders) {
    const newest = new SubEpicRuns(path.join(root, ...folder.split('/'))).runs.at(-1);
    const drawn = drawnOn(tree.subEpic(folder), newest?.checkedSteps ?? [], folder, row => newest?.pathOf(row));
    groups.push(drawn);
    if (newest) reportOf.set(drawn.title, `${folder}/${newest.name}/${REPORT_FILE}`);
  }
  const file = path.join(root, 'story-map.html');
  writeFileSync(file, renderStoryMap(groups, reportOf));
  return file;
}

export const COMPARE_FILE = 'compare.html';

/** Write the run's `compare.html`: each step's screen in `against` and in the run side by side, and return its path. */
export function writeCompareReport(run: Run, against: Run): string {
  const file = path.join(run.dir, COMPARE_FILE);
  writeFileSync(file, renderComparePage(run, against));
  return file;
}

/** The run's checked steps drawn on its sub-epic's stories. */
function drawnRun(run: Run): DrawnSubEpic<StepRow> {
  return drawnOn(run.subEpic.stories, run.checkedSteps, folderOf(run), row => run.pathOf(row));
}

/** `<epic>/<sub-epic>`, the folder a run sits in under the results, which names a sub-epic the story tree does not hold. */
function folderOf(run: Run): string {
  return `${path.basename(path.dirname(path.dirname(run.dir)))}/${path.basename(path.dirname(run.dir))}`;
}

/**
 * Each step of `stories` with the item of the run that took it (`rowOf` reads its row), found by the path of the
 * story step it tested (`pathOf`); the items no story step takes are the sub-epic's unplaced steps. With no
 * stories, every item is unplaced, under the folder's name.
 */
function drawnOn<Item>(stories: SubEpicStories | undefined, items: Item[], folder: string, pathOf: (item: Item) => string | undefined,
  rowOf: (item: Item) => StepRow = item => item as StepRow): DrawnSubEpic<Item> {
  const left = new Set(items);
  const takenBy = (step: TreeStep): Item | undefined => {
    const found = items.find(item => pathOf(item) === step.path);
    if (found !== undefined) left.delete(found);
    return found;
  };
  const drawnStories = (stories?.stories ?? []).map(story => ({
    name: story.name,
    place: story.place,
    scenarios: story.scenarios.map(scenario => ({
      story: story.name,
      scenario: scenario.name,
      place: scenario.place,
      steps: scenario.steps.map(step => ({ item: takenBy(step), title: step.text, place: step.place, links: step.links })),
    })),
  }));
  const unplaced = [...left].map(item => ({ item, title: rowOf(item).step, place: rowOf(item).place ?? '', links: [] }));
  return { title: stories?.title ?? folder, stories: drawnStories, unplaced };
}

function scenariosOf<Item>(drawn: DrawnSubEpic<Item>): DrawnScenario<Item>[] {
  return drawn.stories.flatMap(story => story.scenarios);
}

function stepsOf<Item>(drawn: DrawnSubEpic<Item>): Drawn<Item>[] {
  return [...scenariosOf(drawn).flatMap(scenario => scenario.steps), ...drawn.unplaced];
}

function renderComparePage(ours: Run, theirs: Run): string {
  const runDir = ours.dir;
  const againstDir = theirs.dir;
  const pairs = ours.pairsAgainst(theirs);
  const run = ours.name;
  const against = theirs.name;
  const tested = (pair: StepPair) => (pair.ours ? ours.pathOf(pair.ours) : theirs.pathOf(pair.theirs!));
  const drawn = drawnOn(ours.subEpic.stories, pairs, folderOf(ours), tested, pair => pair.ours ?? pair.theirs!);
  const shots = new EmbeddedShots(runDir);
  const review = ours.review;
  const judged = review?.against === against ? review.pairs : {};
  const counts = (list: StepPair[]) => (['same', 'changed', 'new', 'gone'] as Change[]).map(change => `${list.filter(pair => pair.change === change).length} ${change}`).join(' · ');
  const comparedStep = (step: Drawn<StepPair>): string => {
    const pair = step.item;
    if (!pair) return `<article class="step"><header><h4>${escapeHtml(step.title)}</h4><div class="chips"><span class="chip none">not run</span></div></header>${renderPlace(step)}</article>`;
    const chip = `<span class="chip ${pair.change === 'same' ? 'pass' : 'fail'}">${pair.change}${pair.change === 'changed' ? ` ${pair.changedPercent.toFixed(2)}%` : ''}</span>`;
    const judgement = judged[pair.key];
    const verdict = judgement
      ? `<span class="chip ${judgement.verdict === 'intended' ? 'pass' : 'fail'}">${escapeHtml(judgement.verdict)}</span>`
      : pair.change !== 'same' ? '<span class="chip none">not judged</span>' : pair.ours?.verdict ? verdictChip(pair.ours) : '';
    const why = judgement ? `${judgement.reason}${judgement.cites ? ` (${judgement.cites})` : ''}` : pair.ours?.reason ?? '';
    const reason = why ? `<p class="reason">${escapeHtml(why)}</p>` : '';
    const pictures = `<div class="shots">${pair.theirs ? renderShot(shots, pair.theirs.screenshot, againstDir, against) : `<div class="shot missing">${escapeHtml(against)}: no such step</div>`}${pair.ours ? renderShot(shots, pair.ours.screenshot, runDir, run) : `<div class="shot missing">${escapeHtml(run)}: no such step</div>`}</div>`;
    return `<article class="step${pair.change !== 'same' ? ' failing' : ''}"><header><h4>${escapeHtml(step.title)}</h4><div class="chips">${chip}${verdict}${pair.ours ? resultChip(pair.ours) : ''}</div></header>${renderPlace(step)}${reason}${pictures}</article>`;
  };
  const card = (id: string, title: string, steps: Drawn<StepPair>[]): string => {
    const taken = steps.flatMap(step => (step.item ? [step.item] : []));
    const differs = taken.some(pair => pair.change !== 'same');
    return `<details class="scenario${differs ? ' failing' : ''}" id="${anchor(id)}"${differs ? ' open' : ''}><summary><span class="title">${escapeHtml(title)}</span><span class="counts">${counts(taken)}</span></summary>${steps.map(comparedStep).join('')}</details>`;
  };
  const cards = scenariosOf(drawn).map(scenario => card(`${scenario.story} ${scenario.scenario}`, `${scenario.story} › ${scenario.scenario}`, scenario.steps));
  if (drawn.unplaced.length) cards.push(card(UNPLACED, UNPLACED, drawn.unplaced));
  return fillTemplate({
    title: escapeHtml(`End-to-end compare — ${drawn.title}`),
    run: escapeHtml(`${run} against ${against}`),
    totals: `${counts(pairs)} &nbsp;·&nbsp; ${escapeHtml(run)} against ${escapeHtml(against)} &nbsp;·&nbsp; written ${new Date().toISOString().slice(0, 16).replace('T', ' ')} UTC`,
    logo: logoImages(),
    summary: '',
    sections: `<section class="sub-epic-section" id="${anchor(drawn.title)}">${sectionLabel(1, drawn.title)}${cards.join('')}</section>`,
    shotLoader: SHOT_LOADER.replace('{{shots}}', () => shots.json()),
  });
}

/** One run's section of the history summary: counts per story, then every missed or failed step as text. */
function renderSummaryMarkdown(run: string, drawn: DrawnSubEpic<StepRow>): string {
  const all = tally(stepsOf(drawn));
  const lines = [`## ${run} — ${all.meets} meet · ${all.misses} miss · ${all.unjudged} not judged · ${all.failed} failed · ${all.notRun} not run`, '', '| Story | meet | miss | not judged | failed | not run |', '|---|---|---|---|---|---|'];
  for (const story of storyLines(drawn)) {
    const counts = tally(story.steps);
    lines.push(`| ${story.name} | ${counts.meets} | ${counts.misses} | ${counts.unjudged} | ${counts.failed} | ${counts.notRun} |`);
  }
  const missed = stepsOf(drawn).flatMap(step => (step.item && isFailing(step.item) ? [step.item] : []));
  lines.push('', missed.length ? '### Missed or failed steps' : 'No missed or failed steps.', '');
  for (const step of missed) lines.push(`- ${step.key} — ${step.verdict ?? 'not judged'}${step.result === 'fail' ? ', test failed' : ''} — ${(step.reason ?? '').replace(/\s+/g, ' ')}`);
  return `${lines.join('\n')}\n\n`;
}

/** Each story of the sub-epic with its steps and the anchor of its first scenario, then the unplaced steps when there are any. */
function storyLines<Item>(drawn: DrawnSubEpic<Item>): { name: string; anchor: string; steps: Drawn<Item>[] }[] {
  const stories = drawn.stories.map(story => ({
    name: story.name,
    anchor: anchor(story.scenarios.length ? `${story.name} ${story.scenarios[0].scenario}` : story.name),
    steps: story.scenarios.flatMap(scenario => scenario.steps),
  }));
  return drawn.unplaced.length ? [...stories, { name: UNPLACED, anchor: anchor(UNPLACED), steps: drawn.unplaced }] : stories;
}

/** The run folders under `root`, `<epic>/<sub-epic>/<run>` as forward-slash paths, oldest name first. */
function runFolders(root: string, under = ''): string[] {
  const dir = path.join(root, under);
  if (!existsSync(dir)) return [];
  return readdirSync(dir)
    .filter(entry => statSync(path.join(dir, entry)).isDirectory())
    .map(entry => (under ? `${under}/${entry}` : entry))
    .flatMap(folder => (existsSync(path.join(root, folder, RESULTS_FILE)) ? [folder] : runFolders(root, folder)))
    .sort();
}

function isFailing(step: StepRow): boolean {
  return step.verdict === 'misses the intent' || step.result === 'fail';
}

function tally(steps: Drawn<StepRow>[]): Tally {
  const rows = steps.flatMap(step => (step.item ? [step.item] : []));
  return {
    meets: rows.filter(step => step.verdict === 'meets the intent').length,
    misses: rows.filter(step => step.verdict === 'misses the intent').length,
    unjudged: rows.filter(step => !step.verdict).length,
    failed: rows.filter(step => step.result === 'fail').length,
    changed: rows.filter(step => step.change === 'changed' || step.change === 'new').length,
    notRun: steps.length - rows.length,
  };
}

function escapeHtml(text: string): string {
  return text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
}

function anchor(text: string): string {
  return text.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}

function verdictChip(step: StepRow): string {
  if (!step.verdict) return '<span class="chip none">not judged</span>';
  return `<span class="chip ${step.verdict === 'meets the intent' ? 'pass' : 'fail'}">${step.verdict}</span>`;
}

function resultChip(step: StepRow): string {
  if (!step.result) return '';
  return `<span class="chip ${step.result}">test ${step.result === 'pass' ? 'passed' : 'failed'}</span>`;
}

/**
 * The step screenshots, embedded in the page: a viewer that opens `report.html` on its own (Claude's file pane)
 * cannot reach the run folder. Each distinct screenshot is stored once, at half size; the link still opens the
 * full-size file when the page is opened from the run folder.
 */
class EmbeddedShots {
  private readonly idByHash = new Map<string, string>();
  private readonly dataById = new Map<string, string>();

  constructor(readonly runDir: string, readonly withImages = true) {}

  has(file: string, from = this.runDir): boolean {
    return file !== '' && existsSync(path.join(from, file));
  }

  embed(file: string, from = this.runDir): string {
    const bytes = readFileSync(path.join(from, file));
    const hash = createHash('sha1').update(bytes).digest('hex');
    const known = this.idByHash.get(hash);
    if (known) return known;
    const id = `s${this.idByHash.size}`;
    this.idByHash.set(hash, id);
    this.dataById.set(id, PNG.sync.write(halfSize(PNG.sync.read(bytes)), { colorType: 2, deflateLevel: 9 }).toString('base64'));
    return id;
  }

  json(): string {
    return JSON.stringify(Object.fromEntries(this.dataById));
  }
}

// The highest value a colour channel holds; as alpha it is a pixel that cannot be seen through. A pixel that can be
// seen through is laid over white when the screen is halved.
const FULL_CHANNEL = 255;

/** Average each 2×2 block of pixels, on a white background. */
function halfSize(image: PNG): PNG {
  const width = Math.max(1, image.width >> 1);
  const height = Math.max(1, image.height >> 1);
  const half = new PNG({ width, height });
  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const corners = [[0, 0], [1, 0], [0, 1], [1, 1]].map(([dx, dy]) => (Math.min(y * 2 + dy, image.height - 1) * image.width + Math.min(x * 2 + dx, image.width - 1)) * 4);
      for (let channel = 0; channel < 3; channel++) {
        const sum = corners.reduce((total, at) => total + (image.data[at + channel] * image.data[at + 3] + FULL_CHANNEL * (FULL_CHANNEL - image.data[at + 3])) / FULL_CHANNEL, 0);
        half.data[(y * width + x) * 4 + channel] = Math.round(sum / 4);
      }
      half.data[(y * width + x) * 4 + 3] = FULL_CHANNEL;
    }
  }
  return half;
}

/** `from` is the run folder holding the file; a caption names the run when two are shown side by side. */
function renderShot(shots: EmbeddedShots, file: string, from = shots.runDir, caption = '', area?: Area): string {
  if (!shots.withImages) return '';
  const label = caption ? `<figcaption>${escapeHtml(caption)}</figcaption>` : '';
  if (!shots.has(file, from)) return `<div class="shot missing">${caption ? `${escapeHtml(caption)}: ` : ''}no screenshot</div>`;
  const src = [path.relative(shots.runDir, from).split(path.sep).join('/'), file].filter(Boolean).join('/').split('/').map(encodeURIComponent).join('/');
  const box = area ? `<span class="change-box" style="${areaStyle(area)}"></span>` : '';
  return `<figure class="shot"><a href="${src}" target="_blank" rel="noopener"><img data-shot="${shots.embed(file, from)}" alt="step screenshot">${box}</a>${label}</figure>`;
}

function areaStyle(area: Area): string {
  const percent = (share: number) => `${(100 * share).toFixed(2)}%`;
  return `left:${percent(area.left)};top:${percent(area.top)};width:${percent(area.width)};height:${percent(area.height)}`;
}

// The share of the screen's width and height past which a change is said to be across the whole screen.
const WHOLE_SCREEN_SHARE = 0.8;

/** Where on the screen an area is, in words: the top left, the middle, across the whole screen. */
export function placeOf(area: Area): string {
  if (area.width > WHOLE_SCREEN_SHARE && area.height > WHOLE_SCREEN_SHARE) return 'across the whole screen';
  const third = (share: number) => Math.min(2, Math.floor(3 * share));
  const across = ['left', 'middle', 'right'][third(area.left + area.width / 2)];
  const down = ['top', 'middle', 'bottom'][third(area.top + area.height / 2)];
  if (down === 'middle') return across === 'middle' ? 'in the middle' : `on the ${across}`;
  return `in the ${down} ${across}`;
}

/** One of a step's three checks: its name above how it stands. */
function check(name: string, value: string, state: 'pass' | 'fail' | 'warn' | 'none', title = ''): string {
  return `<div class="check ${state}"${title ? ` title="${escapeHtml(title)}"` : ''}><span class="check-name">${name}</span><span class="check-value">${escapeHtml(value)}</span></div>`;
}

/** The step's three checks: did the test pass, does the screen show what the step says, is it the previous run's screen. */
function renderChecks(step: StepRow): string {
  const test = step.result ? check('Test', step.result === 'pass' ? 'passed' : 'failed', step.result) : check('Test', step.by === 'walked by hand' ? 'walked by hand' : 'no result', 'none');
  const judge = step.verdict
    ? check('Judge', `${step.verdict}${step.judgedIn ? ` · from ${step.judgedIn}` : ''}`, step.verdict === 'meets the intent' ? 'pass' : 'fail', step.judgedIn ? `Judged in ${step.judgedIn}; the screen has not changed since.` : '')
    : check('Judge', 'not judged', 'none');
  const previous = !step.change
    ? check('Previous', 'no previous run', 'none')
    : step.change === 'same' ? check('Previous', `same as ${step.previous}`, 'pass') : check('Previous', step.change === 'new' ? `new since ${step.previous}` : `changed since ${step.previous}`, 'warn');
  return `<div class="checks">${test}${judge}${previous}</div>`;
}

/** What changed since the previous run: how much of the screen and where, and the review's verdict when it has one. */
function renderChange(step: StepRow): string {
  if (step.change !== 'changed' || step.changedPercent === undefined) return '';
  const where = step.changedArea ? ` ${placeOf(step.changedArea)}` : '';
  const review = step.changeReview ? ` Review: ${escapeHtml(step.changeReview)}` : ' Not reviewed yet.';
  return `<p class="change"><span class="change-label">What changed since ${escapeHtml(step.previous ?? '')}:</span> ${step.changedPercent.toFixed(2)}% of the screen${escapeHtml(where)}, boxed in both screens.${review}</p>`;
}

/** Where the step is written, and what it links to: the screen it is shown on, the operation it invokes. */
function renderPlace<Item>(step: Drawn<Item>): string {
  const place = step.place ? `<p class="place">${escapeHtml(step.place)}</p>` : '';
  const links = step.links.map(link => `<li><span class="link-kind">${escapeHtml(link.kind)}</span> ${escapeHtml(link.type)} ${escapeHtml(link.owner ? `${link.owner}.${link.name}` : link.name)}${link.place ? ` <span class="muted">${escapeHtml(link.place)}</span>` : ''}</li>`);
  return `${place}${links.length ? `<ul class="links">${links.join('')}</ul>` : ''}`;
}

/** Each walk of a walked step, oldest first, with who walked it: the AI's walk beside the person's. */
function renderWalks(walks: Walk[]): string {
  return `<ul class="walks">${walks.map(walk => `<li class="walk"><span class="walker">${escapeHtml(walk.walkedBy)}</span> ${escapeHtml(walk.verdict)}: ${escapeHtml(walk.reason)}</li>`).join('')}</ul>`;
}

function renderStep(step: Drawn<StepRow>, shots: EmbeddedShots): string {
  const row = step.item;
  if (!row) return `<article class="step"><header><h4>${escapeHtml(step.title)}</h4></header><div class="checks">${check('Test', 'not run', 'none')}</div>${renderPlace(step)}</article>`;
  const reason = row.walks?.length ? renderWalks(row.walks) : row.reason ? `<p class="reason">${row.judgedIn ? `<span class="muted">${escapeHtml(row.judgedIn)}: </span>` : ''}${escapeHtml(row.reason)}</p>` : '';
  const previousDir = row.previous ? path.join(path.dirname(shots.runDir), row.previous) : '';
  const pictures = row.previousShot && previousDir
    ? `<div class="shots">${renderShot(shots, row.previousShot, previousDir, row.previous, row.changedArea)}${renderShot(shots, row.screenshot, shots.runDir, path.basename(shots.runDir), row.changedArea)}</div>`
    : renderShot(shots, row.screenshot);
  return `<article class="step${isFailing(row) ? ' failing' : ''}"><header><h4>${escapeHtml(step.title)}</h4></header>${renderChecks(row)}${renderPlace(step)}${reason}${renderChange(row)}${pictures}</article>`;
}

/** A card of steps: a scenario, or the steps no story places. */
function renderCard(id: string, title: string, place: string, steps: Drawn<StepRow>[], shots: EmbeddedShots): string {
  const failing = steps.some(step => step.item && isFailing(step.item));
  const where = place ? ` <span class="muted small">${escapeHtml(place)}</span>` : '';
  return `<details class="scenario${failing ? ' failing' : ''}" id="${anchor(id)}"${failing ? ' open' : ''}><summary><span class="title">${escapeHtml(title)}${where}</span><span class="counts">${countsText(tally(steps))}</span></summary>${steps.map(step => renderStep(step, shots)).join('')}</details>`;
}

/** The sub-epic's stories, each scenario a card, a story with no scenario yet saying so, then the steps no story places. */
function renderSubEpic(drawn: DrawnSubEpic<StepRow>, shots: EmbeddedShots, position: number): string {
  const cards = drawn.stories.flatMap(story => (story.scenarios.length
    ? story.scenarios.map(scenario => renderCard(`${scenario.story} ${scenario.scenario}`, `${scenario.story} › ${scenario.scenario}`, scenario.place, scenario.steps, shots))
    : [`<details class="scenario" id="${anchor(story.name)}"><summary><span class="title">${escapeHtml(story.name)}${story.place ? ` <span class="muted small">${escapeHtml(story.place)}</span>` : ''}</span><span class="counts">no scenario yet</span></summary></details>`]));
  if (drawn.unplaced.length) cards.push(renderCard(UNPLACED, UNPLACED, '', drawn.unplaced, shots));
  return `<section class="sub-epic-section" id="${anchor(drawn.title)}">${sectionLabel(position, drawn.title)}${cards.join('')}</section>`;
}

function countsText(counts: Tally): string {
  const parts = [`${counts.meets} meet`, counts.misses ? `<span class="n-fail">${counts.misses}</span> miss` : '0 miss'];
  if (counts.unjudged) parts.push(`${counts.unjudged} not judged`);
  if (counts.failed) parts.push(`<span class="n-fail">${counts.failed}</span> test failed`);
  if (counts.changed) parts.push(`${counts.changed} new or changed`);
  if (counts.notRun) parts.push(`${counts.notRun} not run`);
  return parts.join(' · ');
}

/** The abd.works section label: number, mono name with the cursor, and a rule. */
function sectionLabel(position: number, name: string): string {
  return `<div class="s-label"><span class="s-num">${String(position).padStart(2, '0')}</span><h2 class="s-name">${escapeHtml(name)}</h2><span class="s-rule"></span></div>`;
}

function countCell(count: number, isBad: boolean): string {
  return `<td class="num">${count && isBad ? `<span class="n-fail">${count}</span>` : count}</td>`;
}

/** `reportOf` points each sub-epic, by its title, at the page that shows its scenarios; without it they are on this page. */
function renderSummary(groups: DrawnSubEpic<StepRow>[], reportOf = new Map<string, string>(), onThisPage = true): string {
  const body = groups
    .map(drawn => {
      const page = reportOf.get(drawn.title) ?? '';
      const linked = onThisPage || page !== '';
      const storyRows = storyLines(drawn).map(story => {
        const counts = tally(story.steps);
        const name = linked ? `<a href="${page}#${story.anchor}">${escapeHtml(story.name)}</a>` : escapeHtml(story.name);
        return `<tr class="${counts.misses + counts.failed ? 'failing' : ''}"><td class="story">${name}</td>${countCell(counts.meets, false)}${countCell(counts.misses, true)}${countCell(counts.unjudged, false)}${countCell(counts.failed, true)}${countCell(counts.changed, false)}${countCell(counts.notRun, false)}</tr>`;
      });
      const all = tally(stepsOf(drawn));
      const title = linked ? `<a href="${page}#${anchor(drawn.title)}">${escapeHtml(drawn.title)}</a>` : escapeHtml(drawn.title);
      const ran = linked ? `${all.meets} meet · ${all.misses} miss` : 'no run yet';
      return `<tr class="sub-epic"><th colspan="7">${title} <span class="muted">${ran}</span></th></tr>${storyRows.join('')}`;
    })
    .join('');
  return `<section>${sectionLabel(1, 'Summary')}<p class="muted small">Each step has three checks: its test passed, the judge found its screen shows what its Given, When or Then says, and its screen is the same as the previous run's. A same screen keeps the previous run's judgement; new or changed screens need a judge pass. The stories, scenarios and steps are the knowledge graph's, so a step no run took is listed as not run.</p><div class="table-wrap"><table><thead><tr><th>Story</th><th class="num">meet</th><th class="num">miss</th><th class="num">not judged</th><th class="num">test failed</th><th class="num">new or changed</th><th class="num">not run</th></tr></thead><tbody>${body}</tbody></table></div></section>`;
}

/** The abd.works wordmark (copied from abd-works-brand/logo), inlined so the page stays one file. */
function wordmark(colour: 'black' | 'white'): string {
  const svg = readFileSync(path.join(ASSETS_DIR, `abd.works.wordmark.${colour}.svg`));
  return `data:image/svg+xml;base64,${svg.toString('base64')}`;
}


/** `withImages` false: the same report with no screenshot or logo image, for the run history. */
function renderPage(runDir: string, drawn: DrawnSubEpic<StepRow>, withImages = true): string {
  const run = path.basename(runDir);
  const shots = new EmbeddedShots(runDir, withImages);
  const all = tally(stepsOf(drawn));
  const slots: Record<string, string> = {
    title: escapeHtml(`End-to-end walk — ${drawn.title}`),
    run: escapeHtml(run),
    totals: `${all.meets} meet · ${all.misses} miss · ${all.unjudged} not judged · ${all.failed} test failed · ${all.changed} new or changed · ${all.notRun} not run &nbsp;·&nbsp; written ${new Date().toISOString().slice(0, 16).replace('T', ' ')} UTC`,
    logo: withImages ? logoImages() : TEXT_LOGO,
    summary: renderSummary([drawn]),
    sections: renderSubEpic(drawn, shots, 2),
    shotLoader: withImages ? SHOT_LOADER.replace('{{shots}}', () => shots.json()) : '',
  };
  return fillTemplate(slots);
}

const TEXT_LOGO = '<span class="logo-text">abd.works</span>';

function logoImages(): string {
  return `<img class="logo-light" src="${wordmark('black')}" alt="abd.works"><img class="logo-dark" src="${wordmark('white')}" alt="abd.works">`;
}

/** Fills each screenshot from the page's own embedded data, so the page stands alone. */
const SHOT_LOADER = `<script type="application/json" id="shots">{{shots}}</script>
<script>
(function () {
  var embedded = JSON.parse(document.getElementById('shots').textContent);
  document.querySelectorAll('img[data-shot]').forEach(function (img) {
    var data = embedded[img.getAttribute('data-shot')];
    if (data) img.src = 'data:image/png;base64,' + data;
  });
})();
</script>`;


function renderStoryMap(groups: DrawnSubEpic<StepRow>[], reportOf: Map<string, string>): string {
  const all = tally(groups.flatMap(stepsOf));
  return fillTemplate({
    title: 'End-to-end story map',
    run: 'story map',
    totals: `${all.meets} meet · ${all.misses} miss · ${all.unjudged} not judged · ${all.failed} test failed · ${all.changed} new or changed · ${all.notRun} not run &nbsp;·&nbsp; written ${new Date().toISOString().slice(0, 16).replace('T', ' ')} UTC`,
    logo: logoImages(),
    summary: renderSummary(groups, reportOf, false),
    shotLoader: '',
  });
}

function fillTemplate(slots: Record<string, string>): string {
  // A function replacer, so `$` in page text ("$70.00") is never read as a replacement pattern.
  return PAGE_TEMPLATE.replace(/\{\{(\w+)\}\}/g, (_, slot: string) => slots[slot] ?? '');
}

const PAGE_TEMPLATE = `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{{title}}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
<script>try { if (localStorage.getItem('abd-mode') === 'engineering') document.documentElement.setAttribute('data-theme', 'engineering'); } catch (e) { console.warn('This browser did not give back the chosen view, so the report opens in the default view: ' + e); }</script>
<style>
/* abd.works brand tokens (abd-works-brand/css/brand.css), inlined so the report stays one file. */
:root {
  --bg: #F6F5F3; --surface: #FFFFFF; --raised: #F0ECE4; --faint: #EFECE6; --border: #DDD8CF; --border-sub: #E7E1D6;
  --text: #111113; --muted: #595A61;
  --accent: #E5531A; --accent-deep: #C64514; --accent-soft: #F2A07A; --accent-dim: rgba(229,83,26,0.10); --accent-dim2: rgba(229,83,26,0.18);
  --success: #22C55E; --warning: #F59E0B; --error: #EF4444;
  --font-sans: 'Inter', system-ui, sans-serif; --font-mono: 'JetBrains Mono', ui-monospace, monospace;
  --max-width: 1280px;
  --text-xs: clamp(10px, 1.2vw, 11px); --text-sm: clamp(12px, 1.4vw, 13px); --text-base: clamp(14px, 1.7vw, 15px);
  --text-md: clamp(16px, 2vw, 18px); --text-lg: clamp(20px, 2.5vw, 26px); --text-xl: clamp(28px, 3.8vw, 34px);
  --radius-sm: 4px; --radius-card: 6px; --radius-pill: 999px;
  --space-2xs: 4px; --space-xs: 8px; --space-sm: 12px; --space-md: 16px; --space-lg: 24px; --space-xl: 32px; --space-2xl: 48px;
}
html[data-theme="engineering"] {
  --bg: #0B0B0B; --surface: #111113; --raised: #1B1B20; --faint: #1A1A1E; --border: #2A2A2A; --border-sub: #1A1A1E;
  --text: #E8E8ED; --muted: #9B9BA8;
}
*, ::before, ::after { box-sizing: border-box; margin: 0; padding: 0; }
html { background: var(--bg); color: var(--text); font-family: var(--font-sans); font-size: 15px; line-height: 1.65; -webkit-font-smoothing: antialiased; color-scheme: light; }
html[data-theme="engineering"] { color-scheme: dark; }
body { background: var(--bg); color: var(--text); min-height: 100vh; display: flex; flex-direction: column; }
a { color: var(--accent); text-decoration: none; transition: color 120ms ease; }
a:hover { color: var(--accent-deep); }
a:focus-visible, button:focus-visible, input:focus-visible, summary:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
.muted { color: var(--muted); }
.small { font-size: var(--text-sm); }

/* —— Site nav (brand shell) —— */
.site-nav { position: sticky; top: 0; z-index: 110; background: rgba(246,245,243,0.92); backdrop-filter: blur(16px) saturate(180%); -webkit-backdrop-filter: blur(16px) saturate(180%); border-bottom: 1px solid var(--border); padding: 12px 48px; display: grid; gap: 10px; }
html[data-theme="engineering"] .site-nav { background: rgba(11,11,11,0.92); }
.nav-row { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.nav-logo { display: inline-flex; align-items: center; flex-shrink: 0; }
.nav-logo img { display: block; height: clamp(28px, 3.2vw, 40px); width: auto; }
.logo-text { font: 700 22px/1 var(--font-heading, inherit); letter-spacing: -0.02em; }
html:not([data-theme="engineering"]) .logo-dark, html[data-theme="engineering"] .logo-light { display: none !important; }
.nav-title { font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); margin-right: auto; padding-left: 16px; border-left: 1px solid var(--border); }
.filters { display: flex; flex-wrap: wrap; gap: 6px 14px; align-items: center; font-family: var(--font-mono); font-size: var(--text-xs); color: var(--muted); }
.filters label { display: inline-flex; gap: 5px; align-items: center; white-space: nowrap; cursor: pointer; }
.filters input { accent-color: var(--accent); }
.filters .primary { color: var(--text); font-weight: 700; letter-spacing: 0.04em; text-transform: uppercase; }
.btn-ghost { font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; padding: 4px 10px; border: 1px solid var(--border); border-radius: var(--radius-sm); background: transparent; color: var(--text); cursor: pointer; transition: border-color 120ms ease; }
.btn-ghost:hover { border-color: var(--accent); }

/* —— Mode toggle (brand) —— */
.mode-switch { display: inline-flex; align-items: center; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-pill); padding: 2px; gap: 2px; }
.mode-btn { border: none; border-radius: var(--radius-pill); background: transparent; color: var(--muted); font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 500; line-height: 1; padding: 6px 9px; cursor: pointer; white-space: nowrap; transition: background-color 120ms ease, color 120ms ease; }
.mode-btn:hover { color: var(--text); }
.mode-btn.is-active { background: var(--accent); color: #0B0B0B; }

/* —— Layout —— */
main { flex: 1; width: 100%; max-width: var(--max-width); margin: 0 auto; padding: var(--space-xl) 48px var(--space-2xl); display: grid; gap: var(--space-xl); }
.page-head { display: grid; gap: var(--space-xs); }
.kicker { font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.1em; text-transform: uppercase; color: var(--accent); }
.kicker::after { content: '_'; font-weight: 700; margin-left: 2px; animation: cursor-blink 1.1s step-end infinite; }
h1 { font-size: var(--text-xl); font-weight: 700; letter-spacing: -0.02em; line-height: 1.2; }
.meta { font-family: var(--font-mono); font-size: var(--text-sm); color: var(--muted); }

/* —— Section labels (brand) —— */
section { display: grid; gap: var(--space-sm); min-width: 0; }
.s-label { display: flex; align-items: center; gap: 16px; margin-bottom: var(--space-xs); }
.s-num { font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; color: var(--muted); letter-spacing: 0.08em; }
.s-name { font-family: var(--font-mono); font-size: var(--text-sm); font-weight: 600; color: var(--muted); letter-spacing: 0.1em; text-transform: uppercase; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.s-name::after { content: '_'; font-weight: 700; color: var(--accent); margin-left: 1px; animation: cursor-blink 1.1s step-end infinite; }
.s-rule { flex: 1; height: 1px; background: var(--border); min-width: 24px; }
@keyframes cursor-blink { 0%, 100% { opacity: 1; } 50% { opacity: 0; } }

/* —— Chips —— */
.chip { display: inline-flex; align-items: center; gap: 6px; font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase; padding: 3px 9px; border-radius: var(--radius-pill); border: 1px solid var(--border); background: var(--surface); color: var(--text); white-space: nowrap; }
.chip::before { content: ''; width: 7px; height: 7px; border-radius: 50%; background: var(--muted); }
.chip.pass::before { background: var(--success); }
.chip.fail { border-color: var(--error); }
.chip.fail::before { background: var(--error); }
.chip.none { color: var(--muted); }
.n-fail { color: var(--text); font-weight: 700; }
.n-fail::before { content: '● '; color: var(--error); font-size: 0.8em; }

/* —— Table (brand) —— */
.table-wrap { overflow-x: auto; border: 1px solid var(--border); border-radius: var(--radius-sm); background: var(--surface); }
table { border-collapse: collapse; width: 100%; font-size: var(--text-sm); font-variant-numeric: tabular-nums; }
th, td { padding: 8px 12px; border-bottom: 1px solid var(--border); text-align: left; vertical-align: top; }
thead th { background: var(--raised); font-family: var(--font-mono); font-size: var(--text-xs); letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); font-weight: 600; }
tr:last-child td { border-bottom: 0; }
.num { text-align: right; white-space: nowrap; }
tr.sub-epic th { background: var(--faint); font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; padding-top: 10px; }
tr.sub-epic th a { color: var(--text); }
td.story { padding-left: 24px; }
tbody tr:not(.sub-epic):hover td { background: var(--accent-dim); }

/* —— Scenario cards (brand: surface, 1px border, 6px radius, no shadow) —— */
.sub-epic-section { gap: var(--space-xs); }
details.scenario { background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-card); overflow: hidden; transition: border-color 150ms ease; }
details.scenario:hover { border-color: var(--accent-soft); }
details.scenario.failing { box-shadow: inset 3px 0 0 var(--error); }
details.scenario > summary { cursor: pointer; padding: 12px 16px; display: flex; flex-wrap: wrap; gap: 4px 16px; justify-content: space-between; align-items: baseline; list-style: none; }
details.scenario > summary::-webkit-details-marker { display: none; }
details.scenario > summary .title { font-weight: 600; }
details.scenario > summary .title::before { content: '›'; display: inline-block; margin-right: 8px; color: var(--accent); font-weight: 700; transition: transform 150ms ease; }
details.scenario[open] > summary .title::before { transform: rotate(90deg); }
details.scenario > summary .counts { font-family: var(--font-mono); font-size: var(--text-xs); color: var(--muted); }

/* —— Steps —— */
.step { border-top: 1px solid var(--border); padding: 14px 16px; display: grid; gap: 12px; min-width: 0; }
.step.failing { box-shadow: inset 3px 0 0 var(--error); background: var(--faint); }
.step > header { display: flex; flex-wrap: wrap; gap: 6px 12px; justify-content: space-between; align-items: baseline; }
.step h4 { font-family: var(--font-mono); font-size: var(--text-sm); font-weight: 600; overflow-wrap: anywhere; }
.chips { display: flex; gap: 6px; }
.checks { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 8px; max-width: 720px; }
.check { display: grid; gap: 2px; padding: 6px 10px; border: 1px solid var(--border); border-left-width: 4px; border-radius: var(--radius-sm); background: var(--surface); min-width: 0; }
.check.pass { border-left-color: var(--success); }
.check.fail { border-left-color: var(--error); }
.check.warn { border-left-color: var(--warning); }
.check.none { border-left-color: var(--border); }
.check-name { font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--muted); }
.check-value { font-size: var(--text-sm); font-weight: 600; overflow-wrap: anywhere; }
.check.none .check-value { color: var(--muted); font-weight: 500; }
@media (max-width: 600px) { .checks { grid-template-columns: 1fr; } }
.reason { font-size: var(--text-sm); color: var(--muted); overflow-wrap: anywhere; }
.walks { margin: 0; padding-left: 1.2em; font-size: var(--text-sm); color: var(--muted); overflow-wrap: anywhere; }
.walker { font-weight: 600; color: var(--text); }
.place { font-family: var(--font-mono); font-size: var(--text-xs); color: var(--muted); overflow-wrap: anywhere; }
.links { list-style: none; display: grid; gap: 2px; font-size: var(--text-sm); }
.link-kind { font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--accent); }
.shot { min-width: 0; max-width: 720px; }
.shots { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.shots .shot { max-width: none; }
.shot a { position: relative; display: block; overflow: hidden; border-radius: var(--radius-sm); }
.change-box { position: absolute; border: 2px solid var(--warning); border-radius: 2px; box-shadow: 0 0 0 9999px rgba(0,0,0,0.12); pointer-events: none; }
.change { font-size: var(--text-sm); overflow-wrap: anywhere; }
.change-label { font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--warning); }
.shot figcaption { font-family: var(--font-mono); font-size: var(--text-xs); letter-spacing: 0.06em; text-transform: uppercase; color: var(--muted); margin-top: 4px; }
.shot img { display: block; width: 100%; border: 1px solid var(--border); border-radius: var(--radius-sm); background: #fff; transition: border-color 150ms ease; }
.shot a:hover img { border-color: var(--accent); }
.shot.missing { font-family: var(--font-mono); font-size: var(--text-xs); color: var(--muted); padding: 12px; border: 1px dashed var(--border); border-radius: var(--radius-sm); }

/* —— Footer (brand) —— */
.site-footer { border-top: 1px solid var(--border); padding: 24px 48px; display: flex; align-items: center; gap: 16px; }
.site-footer img { display: block; height: 20px; width: auto; opacity: 0.6; }
.footer-tagline { font-size: var(--text-sm); color: var(--muted); font-style: italic; }

/* —— Filter —— */
body.missed-only details.scenario:not(.failing),
body.missed-only .step:not(.failing),
body.missed-only tbody tr:not(.failing):not(.sub-epic) { display: none; }

@media (max-width: 900px) {
  .site-nav, main, .site-footer { padding-left: 16px; padding-right: 16px; }
  .nav-title { display: none; }
}
@media (prefers-reduced-motion: reduce) { .s-name::after, .kicker::after { animation: none; } }
</style>
</head>
<body>
<nav class="site-nav" aria-label="Report">
  <div class="nav-row">
    <span class="nav-logo">{{logo}}</span>
    <span class="nav-title">End-to-end walk · {{run}}</span>
    <div class="mode-switch" role="group" aria-label="Display mode">
      <button class="mode-btn is-active" type="button" data-mode="executive" aria-pressed="true">Executive</button>
      <button class="mode-btn" type="button" data-mode="engineering" aria-pressed="false">Engineering</button>
    </div>
  </div>
  <div class="filters">
    <label class="primary"><input type="checkbox" id="missed-only"> Missed or changed only</label>
    <button type="button" class="btn-ghost" id="open-all">Open all</button>
    <button type="button" class="btn-ghost" id="close-all">Close all</button>
  </div>
</nav>
<main>
  <header class="page-head">
    <p class="kicker">Screens against their steps</p>
    <h1>{{title}}</h1>
    <p class="meta">{{totals}}</p>
    <p class="muted small">Each step's screen is judged against its Given, When or Then: the Given's state is visible, the When took effect, the Then shows the right values, labels and messages.</p>
  </header>
  {{summary}}
  {{sections}}
</main>
<footer class="site-footer">
  {{logo}}
  <p class="footer-tagline">Tools don't transform companies. People do.</p>
</footer>
{{shotLoader}}
<script>
(function () {
  var root = document.documentElement;
  var body = document.body;
  var modeButtons = Array.prototype.slice.call(document.querySelectorAll('.mode-btn'));
  function setMode(mode, persist) {
    if (mode === 'engineering') root.setAttribute('data-theme', 'engineering'); else root.removeAttribute('data-theme');
    modeButtons.forEach(function (b) { var on = b.dataset.mode === mode; b.classList.toggle('is-active', on); b.setAttribute('aria-pressed', String(on)); });
    if (persist) { try { localStorage.setItem('abd-mode', mode); } catch (e) { console.warn('This browser did not keep the chosen view, so the report opens in the default view next time: ' + e); } }
  }
  modeButtons.forEach(function (b) { b.addEventListener('click', function () { setMode(b.dataset.mode, true); }); });
  setMode(root.getAttribute('data-theme') === 'engineering' ? 'engineering' : 'executive', false);

  var missedOnly = document.getElementById('missed-only');
  missedOnly.addEventListener('change', function () { body.classList.toggle('missed-only', missedOnly.checked); });
  function openAll(open) { document.querySelectorAll('details.scenario').forEach(function (d) { d.open = open; }); }
  document.getElementById('open-all').addEventListener('click', function () { openAll(true); });
  document.getElementById('close-all').addEventListener('click', function () { openAll(false); });
  function openTarget(id) { var target = document.getElementById(id); if (target && target.tagName === 'DETAILS') target.open = true; }
  if (location.hash) openTarget(location.hash.slice(1));
  document.addEventListener('click', function (event) {
    var link = event.target.closest && event.target.closest('a[href^="#"]');
    if (link) openTarget(link.getAttribute('href').slice(1));
  });
})();
</script>
</body>
</html>
`;


if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  const args = process.argv.slice(2);
  const againstAt = args.indexOf('--against');
  const against = againstAt >= 0 ? args.splice(againstAt, 2)[1] : '';
  const runDirs = args;
  if (!runDirs.length) {
    console.error('Usage: npx tsx harness/e2e_review/report/report.ts <run folder> [more runs] [--against <accepted run folder>]');
    process.exit(1);
  }
  for (const runDir of runDirs) {
    const run = new Run(path.resolve(runDir));
    const compared = against ? new Run(path.resolve(against)) : undefined;
    run.placeSteps();
    if (compared) console.log(`Compare report: ${writeCompareReport(run, compared)}`);
    console.log(`Walk report: ${writeWalkReport(run)}`);
    console.log(`Story map: ${writeStoryMapReport(path.resolve(run.dir, '..', '..', '..'))}`);
    run.keepSummary(compared);
  }
}
