import { describe, expect, it } from 'vitest';

import type { RuleOnNodeData } from '../../../../../graph/web/generated/graph';
import { ChosenRules, isBroken, isFailing, ruleTitleOf, type RulesChoice } from '@cdd/harness/graph/node-rules';

// Card b4ff53a63098, step 5 (a): which rules a node shows, and how a rule is titled and shown as failing, were decided
// in the File Explorer's page (files-graph.ts, chosen-rules.ts) and again in the Knowledge Graph's tree; the base decides
// them once, for every pane.
const rule = (slug: string, status: string, messages: string[] = []): RuleOnNodeData =>
  ({ slug, status, violations: messages.map((message) => ({ message })) }) as unknown as RuleOnNodeData;

const choice = (on: string[], { counted = true, crossFile = false } = {}): RulesChoice => ({
  are_rules_counted: counted,
  is_cross_file: crossFile,
  rules: [{ key: 'stories/story_map', is_on: on.length > 0, rules: ['verb-noun-format', 'small-stories'].map((slug) => ({ slug, is_on: on.includes(slug) })) }],
});

describe('A rule shown on a node', () => {
  it('should fail when it is broken or a candidate for a judge', () => {
    expect([isFailing(rule('a', 'violating')), isFailing(rule('a', 'candidate')), isFailing(rule('a', 'passing'))]).toEqual([true, true, false]);
  });

  it('should be broken only when it is violating', () => {
    expect([isBroken(rule('a', 'violating')), isBroken(rule('a', 'candidate'))]).toEqual([true, false]);
  });

  it('should be titled by its name and, when failing, what it found', () => {
    expect([ruleTitleOf(rule('a', 'candidate', ['activate may not say why'])), ruleTitleOf(rule('a', 'passing', ['ignored']))]).toEqual(['Rule a: activate may not say why', 'Rule a']);
  });
});

describe('The rules the guidance panel has on', () => {
  const rules = [rule('verb-noun-format', 'violating'), rule('small-stories', 'passing')];

  it("should show only the rules turned on of the node's practice", () => {
    expect(new ChosenRules(choice(['verb-noun-format'])).shownOf('stories', rules).map((each) => each.slug)).toEqual(['verb-noun-format']);
  });

  it('should show no rule while Rules is off', () => {
    expect(new ChosenRules(choice(['verb-noun-format'], { counted: false })).shownOf('stories', rules)).toEqual([]);
  });

  it('should say a node breaks a rule only for a rule turned on', () => {
    const entry = { node: { practice: 'stories' }, rules } as never;
    expect([new ChosenRules(choice(['verb-noun-format'])).breaksARule(entry), new ChosenRules(choice(['small-stories'])).breaksARule(entry)]).toEqual([true, false]);
  });

  it('should read files with their rules only while a collection is on, and cross-file only while Rules is on', () => {
    expect([new ChosenRules(choice([])).isRead, new ChosenRules(choice(['small-stories'], { crossFile: true })).isCrossFile, new ChosenRules(choice(['small-stories'], { counted: false, crossFile: true })).isCrossFile]).toEqual([false, true, false]);
  });
});
