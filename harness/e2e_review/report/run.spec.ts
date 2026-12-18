import { existsSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import path from 'node:path';
import { PNG } from 'pngjs';
import { beforeEach, describe, expect, it } from 'vitest';
import { RESULTS_FILE, ReviewRefused, Run, type StepRow, SubEpicRuns } from './run';

const GIVEN: StepRow = { key: 'Tag Ticket Session › Tag a ticket › 1 Given the ticket has no tags', step: 'Given the ticket has no tags', screenshot: 'screens/1.png', by: 'run by a test', result: 'pass' };
const THEN: StepRow = { key: 'Tag Ticket Session › Tag a ticket › 2 Then the card shows the tag billing', step: 'Then the card shows the tag billing', screenshot: 'screens/2.png', by: 'run by a test', result: 'pass' };

function screenshot(grey: number): Buffer {
  const image = new PNG({ width: 16, height: 16 });
  image.data.fill(grey);
  return PNG.sync.write(image);
}

/** A run whose Given is white and whose Then is `thenGrey`. */
function run(subEpicDir: string, name: string, thenGrey: number): string {
  const runDir = path.join(subEpicDir, name);
  mkdirSync(path.join(runDir, 'screens'), { recursive: true });
  writeFileSync(path.join(runDir, RESULTS_FILE), JSON.stringify([GIVEN, THEN]));
  writeFileSync(path.join(runDir, GIVEN.screenshot), screenshot(255));
  writeFileSync(path.join(runDir, THEN.screenshot), screenshot(thenGrey));
  return runDir;
}

const newSubEpic = () => path.join(mkdtempSync(path.join(tmpdir(), 'review-')), 'maintain-tickets');

describe('a sub-epic with no accepted run', () => {
  let subEpicDir: string;
  beforeEach(() => {
    subEpicDir = newSubEpic();
  });

  it('should have no baseline', () => {
    run(subEpicDir, 'run-1', 255);
    expect(new SubEpicRuns(subEpicDir).baseline).toBeUndefined();
  });

  it('should refuse to list changed pairs with nothing to compare with', () => {
    expect(() => new Run(run(subEpicDir, 'run-1', 255)).changedAgainst()).toThrow(ReviewRefused);
  });

  it('should take its first run as the baseline once the person accepts it', () => {
    new SubEpicRuns(subEpicDir).accept(new Run(run(subEpicDir, 'run-1', 255)), 'Jeff');
    expect(new SubEpicRuns(subEpicDir).baseline!.name).toBe('run-1');
  });
});

describe("a sub-epic's runs, walked by hand and run by its tests", () => {
  it('should list them by the time each started, a regression run after the walk it followed', () => {
    const subEpicDir = newSubEpic();
    run(subEpicDir, 'walk-2026-12-18-10-00-00', 255);
    run(subEpicDir, 'run-2026-12-18-11-00-00', 255);
    run(subEpicDir, 'run-2026-12-18-09-00-00', 255);
    expect(new SubEpicRuns(subEpicDir).runs.map(each => each.name)).toEqual(['run-2026-12-18-09-00-00', 'walk-2026-12-18-10-00-00', 'run-2026-12-18-11-00-00']);
  });
});

describe('a run compared with the accepted run', () => {
  let subEpicDir: string;
  let ours: Run;
  const baseline = () => new SubEpicRuns(subEpicDir).baseline!;
  const accept = () => new SubEpicRuns(subEpicDir).accept(ours, 'Jeff');
  beforeEach(() => {
    subEpicDir = newSubEpic();
    new SubEpicRuns(subEpicDir).accept(new Run(run(subEpicDir, 'run-1', 255)), 'Jeff');
    ours = new Run(run(subEpicDir, 'run-2', 0));
  });

  it('should choose the accepted run to compare with', () => {
    expect(baseline().name).toBe('run-1');
  });

  it('should list only the step whose screen changed', () => {
    expect(ours.changedAgainst().map(pair => pair.key)).toEqual([THEN.key]);
  });

  it('should not count as reviewed with a changed pair unjudged', () => {
    expect(ours.isReviewed(baseline())).toBe(false);
  });

  describe('with its changed pair judged intended', () => {
    beforeEach(() => {
      ours.recordVerdict(baseline(), THEN.key, { verdict: 'intended', reason: 'Tags are drawn dark now.', cites: 'commit abc123' });
    });

    it('should count as reviewed', () => {
      expect(ours.isReviewed(baseline())).toBe(true);
    });

    it('should leave nothing open', () => {
      expect(ours.openPairs(baseline())).toEqual([]);
    });

    it('should become the baseline once the person accepts it', () => {
      accept();
      expect(baseline().name).toBe('run-2');
    });
  });

  describe('with its changed pair judged missed by the tests', () => {
    beforeEach(() => {
      ours.recordVerdict(baseline(), THEN.key, { verdict: 'missed by the tests', reason: 'The tag is black on black.' });
    });

    it('should count as reviewed', () => {
      expect(ours.isReviewed(baseline())).toBe(true);
    });

    it("should refuse the person's acceptance, naming the step", () => {
      expect(accept).toThrow(THEN.key);
    });

    it('should leave the baseline where it was', () => {
      expect(accept).toThrow(ReviewRefused);
      expect(baseline().name).toBe('run-1');
    });
  });

  describe('with its changed pair judged noise', () => {
    it("should refuse the person's acceptance", () => {
      ours.recordVerdict(baseline(), THEN.key, { verdict: 'noise', reason: 'A clock moved.' });
      expect(accept).toThrow(ReviewRefused);
    });
  });

  it('should refuse an intended verdict that cites no change', () => {
    expect(() => ours.recordVerdict(baseline(), THEN.key, { verdict: 'intended', reason: 'Looks fine.' })).toThrow(ReviewRefused);
  });

  it('should refuse a regression caught verdict that names no failing test', () => {
    expect(() => ours.recordVerdict(baseline(), THEN.key, { verdict: 'regression caught', reason: 'Broken.' })).toThrow(ReviewRefused);
  });

  it('should refuse a verdict on a step whose screen did not change', () => {
    expect(() => ours.recordVerdict(baseline(), GIVEN.key, { verdict: 'noise', reason: 'n/a' })).toThrow(ReviewRefused);
  });

  it('should keep its verdicts in the run folder', () => {
    ours.recordVerdict(baseline(), THEN.key, { verdict: 'noise', reason: 'A clock moved.' });
    expect(JSON.parse(readFileSync(path.join(ours.dir, 'review.json'), 'utf8')).pairs[THEN.key].verdict).toBe('noise');
  });

  it('should keep the accepted run named in the sub-epic folder', () => {
    expect(existsSync(path.join(subEpicDir, 'baseline.json'))).toBe(true);
  });
});

describe("a judge pass on a run's screens", () => {
  let judged: Run;
  const rows = () => judged.steps;
  beforeEach(() => {
    judged = new Run(run(newSubEpic(), 'run-1', 255));
  });

  it("should keep the judge's verdict and reason on the step's row", () => {
    judged.judge(THEN.key, 'misses the intent', 'The card shows no tag.');
    expect(rows()[1]).toMatchObject({ verdict: 'misses the intent', reason: 'The card shows no tag.', result: 'pass' });
  });

  it('should replace the verdict when the step is judged again', () => {
    judged.judge(THEN.key, 'misses the intent', 'No tag.');
    judged.judge(THEN.key, 'meets the intent', 'The card shows billing.');
    expect(rows()[1].verdict).toBe('meets the intent');
  });

  it('should refuse a step the run does not have', () => {
    expect(() => judged.judge('No › such › 1 step', 'meets the intent', 'Fine.')).toThrow(ReviewRefused);
  });

  it('should refuse a verdict with no reason', () => {
    expect(() => judged.judge(THEN.key, 'meets the intent', ' ')).toThrow(ReviewRefused);
  });
});

describe('a walk by hand', () => {
  let walk: Run;
  beforeEach(() => {
    const dir = path.join(newSubEpic(), 'walk-1');
    mkdirSync(path.join(dir, 'screens'), { recursive: true });
    writeFileSync(path.join(dir, RESULTS_FILE), '[]');
    writeFileSync(path.join(dir, GIVEN.screenshot), screenshot(255));
    walk = new Run(dir);
  });

  it('should keep a walked step with its verdict, as walked by hand by its walker', () => {
    walk.addWalkedStep({ ...GIVEN, walkedBy: 'the AI', verdict: 'misses the intent', reason: 'The board is empty.' });
    expect(walk.steps).toEqual([{ ...GIVEN, by: 'walked by hand', walkedBy: 'the AI', verdict: 'misses the intent', reason: 'The board is empty.', walks: [{ walkedBy: 'the AI', verdict: 'misses the intent', reason: 'The board is empty.', screenshot: GIVEN.screenshot }] }]);
  });

  it('should replace a step its walker walks again', () => {
    walk.addWalkedStep({ ...GIVEN, walkedBy: 'the AI', verdict: 'misses the intent', reason: 'Empty.' });
    walk.addWalkedStep({ ...GIVEN, walkedBy: 'the AI', verdict: 'meets the intent', reason: 'Shows the ticket.' });
    expect(walk.steps.map(step => step.walks?.map(each => each.verdict))).toEqual([['meets the intent']]);
  });

  it('should refuse a step whose walker is not named', () => {
    expect(() => walk.addWalkedStep({ ...GIVEN, walkedBy: ' ', verdict: 'meets the intent', reason: 'Fine.' })).toThrow(ReviewRefused);
  });

  it('should refuse a step whose screenshot was not saved', () => {
    expect(() => walk.addWalkedStep({ ...THEN, walkedBy: 'the AI', verdict: 'meets the intent', reason: 'Fine.' })).toThrow(ReviewRefused);
  });

  describe("with a step the AI walked, then walked by the person", () => {
    beforeEach(() => {
      walk.addWalkedStep({ ...GIVEN, walkedBy: 'the AI', verdict: 'meets the intent', reason: 'Shows the ticket.' });
      walk.addWalkedStep({ ...GIVEN, walkedBy: 'Jeff', verdict: 'misses the intent', reason: 'The tag is the wrong colour.' });
    });

    it("should keep the AI's walk beside the person's", () => {
      expect(walk.steps[0].walks).toEqual([
        { walkedBy: 'the AI', verdict: 'meets the intent', reason: 'Shows the ticket.', screenshot: GIVEN.screenshot },
        { walkedBy: 'Jeff', verdict: 'misses the intent', reason: 'The tag is the wrong colour.', screenshot: GIVEN.screenshot },
      ]);
    });

    it("should show the person's verdict, the newest walk's", () => {
      expect([walk.steps[0].walkedBy, walk.steps[0].verdict]).toEqual(['Jeff', 'misses the intent']);
    });

    it("should replace only the AI's walk when the AI walks it again", () => {
      walk.addWalkedStep({ ...GIVEN, walkedBy: 'the AI', verdict: 'misses the intent', reason: 'Wrong colour, as the person saw.' });
      expect(walk.steps[0].walks?.map(each => `${each.walkedBy}: ${each.verdict}`)).toEqual(['Jeff: misses the intent', 'the AI: misses the intent']);
    });
  });

  it('should count a step that misses the intent as missed in its summary', () => {
    walk.addWalkedStep({ ...GIVEN, walkedBy: 'the AI', verdict: 'misses the intent', reason: 'Empty.' });
    walk.keepSummary();
    expect(JSON.parse(readFileSync(path.join(walk.dir, 'changed.json'), 'utf8'))).toEqual({ steps: 1, changed_steps: [], unjudged_steps: [], missed_steps: [GIVEN.key] });
  });
});

describe("a compared run's summary", () => {
  it('should name the changed step, unjudged, until a verdict is recorded on it', () => {
    const subEpicDir = newSubEpic();
    new SubEpicRuns(subEpicDir).accept(new Run(run(subEpicDir, 'run-1', 255)), 'Jeff');
    const ours = new Run(run(subEpicDir, 'run-2', 0));
    const against = new SubEpicRuns(subEpicDir).baseline!;
    expect(ours.summary(against)).toEqual({ steps: 2, changed_steps: [THEN.key], unjudged_steps: [THEN.key], missed_steps: [] });
    ours.recordVerdict(against, THEN.key, { verdict: 'missed by the tests', reason: 'Black on black.' });
    expect(ours.summary(against)).toEqual({ steps: 2, changed_steps: [THEN.key], unjudged_steps: [], missed_steps: [THEN.key] });
  });
});

const SCENARIOS = 'story_tests/manage-work/maintain-tickets/maintain_tickets_story.test.md';
const RENAMED = 'Tag Ticket Session › Tag a ticket › 2 Then the card shows the billing tag';

/**
 * The story tree Python writes beside the runs from the knowledge graph: one scenario with a Given and a Then, and the
 * test runs the graph holds, each result under its key with the path of the step it tested (`tested`).
 */
function storyTree(root: string, tested: Record<string, Record<string, string>>): void {
  const step = (path: string, text: string, line: number) => ({ path, keyword: text.split(' ')[0], text, place: `${SCENARIOS}:${line}`, links: [] });
  const scenario = { path: 'manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket', name: 'Tag a ticket', place: `${SCENARIOS}:5`, steps: [step('manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-1', 'Given the ticket has no tags', 7), step('manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-2', 'Then the card shows the tag billing', 8)] };
  const runs = Object.entries(tested).map(([name, results]) => ({ name, report: '', accepted: false, results: Object.entries(results).map(([key, path]) => ({ key, step: path })) }));
  const subEpic = { folder: 'manage-work/maintain-tickets', path: 'manage-work/maintain-tickets', name: 'Maintain Tickets', epic: { path: 'manage-work', name: 'Manage Work' }, place: 'story-map.md:2', stories: [{ path: 'manage-work/maintain-tickets/tag-ticket-session', name: 'Tag Ticket Session', place: 'story-map.md:3', scenarios: [scenario] }], runs };
  writeFileSync(path.join(root, 'story-tree.json'), JSON.stringify({ sub_epics: [subEpic] }));
}

describe('a run whose results the knowledge graph links to the steps they tested', () => {
  let root: string;
  let subEpicDir: string;
  /** A run whose Then was written under `thenKey`. */
  const ran = (name: string, thenKey = THEN.key): Run => {
    const runDir = run(subEpicDir, name, 255);
    writeFileSync(path.join(runDir, RESULTS_FILE), JSON.stringify([GIVEN, { ...THEN, key: thenKey }]));
    return new Run(runDir);
  };
  beforeEach(() => {
    root = mkdtempSync(path.join(tmpdir(), 'review-'));
    subEpicDir = path.join(root, 'manage-work', 'maintain-tickets');
    storyTree(root, { 'run-1': { [GIVEN.key]: 'manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-1', [THEN.key]: 'manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-2' }, 'run-2': { [GIVEN.key]: 'manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-1', [RENAMED]: 'manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-2' } });
  });

  it('should keep on each step the path of the step its result tested', () => {
    const ours = ran('run-1');
    ours.placeSteps();
    expect(ours.steps.map(row => row.path)).toEqual(['manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-1', 'manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-2']);
  });

  it('should leave a step whose result the graph links to no step without a path', () => {
    storyTree(root, { 'run-1': { [GIVEN.key]: 'manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-1', [THEN.key]: '' } });
    const ours = ran('run-1');
    ours.placeSteps();
    expect(ours.steps[1].path).toBeUndefined();
  });

  it('should keep the path it ran as once the graph links its result elsewhere', () => {
    const ours = ran('run-1');
    ours.placeSteps();
    storyTree(root, { 'run-1': { [GIVEN.key]: 'manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-1', [THEN.key]: '' } });
    ours.placeSteps();
    expect(ours.steps[1].path).toBe('manage-work/maintain-tickets/tag-ticket-session/tag-a-ticket/step-2');
  });

  describe('with a step renamed since the accepted run', () => {
    let ours: Run;
    beforeEach(() => {
      new SubEpicRuns(subEpicDir).accept(ran('run-1'), 'Jeff');
      ours = ran('run-2', RENAMED);
    });

    it('should pair the renamed step with its accepted screen', () => {
      expect(ours.pairsAgainst(new SubEpicRuns(subEpicDir).baseline!).map(pair => pair.change)).toEqual(['same', 'same']);
    });

    it('should name the pair by the step as this run names it', () => {
      expect(ours.pairsAgainst(new SubEpicRuns(subEpicDir).baseline!).map(pair => pair.key)).toEqual([GIVEN.key, RENAMED]);
    });
  });
});
