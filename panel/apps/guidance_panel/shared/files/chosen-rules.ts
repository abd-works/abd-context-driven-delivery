import type { GuidanceSelectionData, RuleOnNodeData, RulesCollectionData } from '@cdd/space/session/session'

// Which rules every pane shows, as the session's guidance selection holds the guidance panel's one choice: each
// collection of rules, a practice's shared rules or a fidelity's, on or off, each rule of it on or off alone, and
// Cross-file. The page reads files with their own rules while any collection is on, and with the rules only the whole
// working copy finds while Cross-file is on; the session leaves out of each file the broken rules that are off, and the
// graph's trees show only the rules on. While Rules is off (are_rules_counted), no file is read with a rule and no node
// shows one, whatever collection is on.
export class ChosenRules {
  constructor(private readonly selection: GuidanceSelectionData | null) {}

  // Whether any collection of rules is on, so files are read with their own rules; off until the person turns one on,
  // so opening a file never waits for a rule.
  get isRead(): boolean {
    return this.areCounted && this.collections.some(collection => collection.is_on)
  }

  // Whether the rules only the whole working copy finds are shown beside each file's own, which takes far longer.
  get isCrossFile(): boolean {
    return this.areCounted && Boolean(this.selection?.is_cross_file)
  }

  // Whether the session counts and shows broken rules at all: Rules, in the guidance panel, on until turned off.
  get areCounted(): boolean {
    return this.selection?.are_rules_counted !== false
  }

  // The rules of a node of practice that every pane shows: those turned on, of the collections of that practice, or of
  // every collection when the node names no practice.
  shownOf(practice: string, rules: RuleOnNodeData[]): RuleOnNodeData[] {
    if (!this.areCounted) return []
    const on = new Set(this.collections.filter(collection => !practice || this.practiceOf(collection) === practice).flatMap(collection => collection.rules.filter(rule => rule.is_on).map(rule => rule.slug)))
    return rules.filter(rule => on.has(rule.slug))
  }

  private get collections(): RulesCollectionData[] {
    return this.selection?.rules ?? []
  }

  private practiceOf(collection: RulesCollectionData): string {
    return collection.key.split('/')[0] ?? ''
  }
}
