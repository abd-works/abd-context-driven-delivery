/**
 * The stories and test runs the end-to-end reports are drawn from, as Python reads them from the knowledge graph and
 * writes them to `story-tree.json` beside the runs (`harness/e2e_review/e2e_story_tree.py`): each sub-epic whose browser
 * story tests sit in `story_tests/<epic>/<sub-epic>/`, its stories, their scenarios, and each scenario's steps, every
 * one with its identity and the `<file>:<line>` it is written at and what it links to, such as the screen it is shown
 * on or the operation it invokes; then the sub-epic's test runs, each result with the identity of the step it tested.
 */

import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';

export const TREE_FILE = 'story-tree.json';

export type TreeLink = { kind: string; type: string; name: string; owner: string; place: string };
export type TreeStep = { identity: string; keyword: string; text: string; place: string; links: TreeLink[] };
export type TreeScenario = { identity: string; name: string; place: string; steps: TreeStep[] };
export type TreeStory = { identity: string; name: string; place: string; scenarios: TreeScenario[] };
/** One step a run took, by the key the run wrote it under, with the identity of the step it tested, empty for none. */
export type TreeResult = { key: string; step: string };
export type TreeRun = { name: string; report: string; accepted: boolean; results: TreeResult[] };
export type TreeSubEpic = { folder: string; identity: string; name: string; epic: { identity: string; name: string }; place: string; stories: TreeStory[]; runs: TreeRun[] };

/** Every sub-epic of the tree written under one `e2e-test-results` folder. */
export class StoryTree {
  constructor(readonly subEpics: TreeSubEpic[]) {}

  /** The tree written in `resultsRoot`; one with no sub-epic before Python wrote any. */
  static readFrom(resultsRoot: string): StoryTree {
    const file = path.join(resultsRoot, TREE_FILE);
    return new StoryTree(existsSync(file) ? (JSON.parse(readFileSync(file, 'utf8')) as { sub_epics: TreeSubEpic[] }).sub_epics : []);
  }

  /** The sub-epic whose story tests sit in `story_tests/<folder>`, folder being `<epic>/<sub-epic>`. */
  subEpic(folder: string): SubEpicStories | undefined {
    const found = this.subEpics.find(subEpic => subEpic.folder === folder);
    return found ? new SubEpicStories(found) : undefined;
  }
}

/** One sub-epic's stories and test runs: its title, and the step each result of a run tested. */
export class SubEpicStories {
  constructor(readonly tree: TreeSubEpic) {}

  get title(): string {
    return [this.tree.epic.name, this.tree.name].filter(Boolean).join(' › ');
  }

  get stories(): TreeStory[] {
    return this.tree.stories;
  }

  /** The identity of the step the result of `run` written under `key` tested, as the knowledge graph links them; none for a step it places nowhere. */
  identityOf(run: string, key: string): string | undefined {
    return this.tree.runs.find(each => each.name === run)?.results.find(result => result.key === key)?.step || undefined;
  }
}
