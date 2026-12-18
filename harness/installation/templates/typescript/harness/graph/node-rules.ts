// Which rules a node shows, and how a rule is titled and shown as failing, decided once here for every pane that draws
// nodes (the Knowledge Graph's tree, the File Explorer's graph list, the Content Viewer), so no app decides it itself.
import type { ExplorerEntryData, RuleOnNodeData } from './graph';

// Whether a rule found something on its node, as the graph says (GraphRule.is_failing): a violation, or a candidate a
// rule that requires a judge listed for a reading. Either is shown with its message and opens the lines it names.
export const isFailing = (rule: RuleOnNodeData): boolean => rule.status === 'violating' || rule.status === 'candidate';

// Whether a rule is broken on its node, a violation and not a candidate left to a judge, as a tree marks the node.
export const isBroken = (rule: RuleOnNodeData): boolean => rule.status === 'violating';

// A rule's title, which a hover shows: its name, and what it found on its node when it found something.
export function ruleTitleOf(rule: RuleOnNodeData): string {
  const messages = isFailing(rule) ? rule.violations.map((hit) => hit.message).filter(Boolean) : [];
  return messages.length ? `Rule ${rule.slug}: ${messages.join('\n')}` : `Rule ${rule.slug}`;
}

// The guidance panel's one choice of rules, as the session's guidance selection holds it: each collection of rules, a
// practice's shared rules or a fidelity's, on or off, each rule of it on or off alone, Cross-file, and Rules itself.
export type RulesChoice = {
  are_rules_counted?: boolean;
  is_cross_file?: boolean;
  rules?: { key: string; is_on: boolean; rules: { slug: string; is_on: boolean }[] }[];
} | null;

// Which rules every pane shows, as the guidance panel chose them. The page reads files with their own rules while any
// collection is on, and with the rules only the whole working copy finds while Cross-file is on; the session leaves out
// of each file the broken rules that are off, and the graph's trees show only the rules on. While Rules is off
// (are_rules_counted), no file is read with a rule and no node shows one, whatever collection is on.
export class ChosenRules {
  constructor(private readonly choice: RulesChoice) {}

  // Whether any collection of rules is on, so files are read with their own rules; off until the person turns one on,
  // so opening a file never waits for a rule.
  get isRead(): boolean {
    return this.areCounted && this.#collections.some((collection) => collection.is_on);
  }

  // Whether the rules only the whole working copy finds are shown beside each file's own, which takes far longer.
  get isCrossFile(): boolean {
    return this.areCounted && Boolean(this.choice?.is_cross_file);
  }

  // Whether the session counts and shows broken rules at all: Rules, in the guidance panel, on until turned off.
  get areCounted(): boolean {
    return this.choice?.are_rules_counted !== false;
  }

  // The rules of a node of practice that every pane shows: those turned on, of the collections of that practice, or of
  // every collection when the node names no practice.
  shownOf(practice: string, rules: RuleOnNodeData[]): RuleOnNodeData[] {
    if (!this.areCounted) return [];
    const on = new Set(this.#collections.filter((collection) => !practice || (collection.key.split('/')[0] ?? '') === practice).flatMap((collection) => collection.rules.filter((each) => each.is_on).map((each) => each.slug)));
    return rules.filter((rule) => on.has(rule.slug));
  }

  // The rules a tree entry shows under it: those turned on of the rules the graph sent with it.
  shownOn(entry: ExplorerEntryData): RuleOnNodeData[] {
    return this.shownOf(entry.node.practice, entry.rules);
  }

  // Whether a tree entry is marked as failing a rule, which it is only for a rule turned on.
  breaksARule(entry: ExplorerEntryData): boolean {
    return this.shownOn(entry).some(isFailing);
  }

  get #collections(): NonNullable<NonNullable<RulesChoice>['rules']> {
    return this.choice?.rules ?? [];
  }
}
