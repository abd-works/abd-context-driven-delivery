import type { FilterChoicesData } from '@cdd/harness/graph/graph';

export type FilterSelection = {
  practices: string[];
  overlays: string[];
  node_types: string[];
  relationships: string[];
  rules: string[];
  violations: boolean;
};

// The graph's node filter for what a person chose: node types as types, and rules only once violations are asked for.
export function nodeFilter(selection: FilterSelection): Record<string, unknown> {
  return {
    ...(selection.practices.length ? { practices: selection.practices } : {}),
    ...(selection.node_types.length ? { types: selection.node_types } : {}),
    ...(selection.relationships.length ? { relationships: selection.relationships } : {}),
    ...(selection.violations ? { violations: true, rules: selection.rules } : {}),
  };
}

// own, what a person chose in a view, narrowed to what the guidance panel's selection shows (GuidanceSelection.node_filter);
// null when the two share no node type, so nothing shows.
export function narrowedTo(shown: Record<string, string[]>, own: Record<string, unknown>): Record<string, unknown> | null {
  const chosenTypes = (own.types ?? []) as string[];
  if (!chosenTypes.length || !shown.types) return { ...shown, ...own };
  const types = chosenTypes.filter((type) => shown.types.includes(type));
  return types.length ? { ...shown, ...own, types } : null;
}

// A selection that filters nothing, and the choices offered before Python's Filter answers any.
export const NO_FILTER: FilterSelection = { practices: [], overlays: [], node_types: [], relationships: [], rules: [], violations: false };
export const NO_CHOICES: FilterChoicesData = { node_types: [], offered_node_types: [], relationships: [], rules: [] };

// The selection with the node types, relationships, and rules Python's Filter chose for it.
export function chosen(next: FilterSelection, choices: FilterChoicesData): FilterSelection {
  return { ...next, node_types: choices.node_types, relationships: choices.relationships, rules: choices.rules };
}
