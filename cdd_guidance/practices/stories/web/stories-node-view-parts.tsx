// Kept by hand in the Stories practice's web package: the one sub-type of the base node view every Stories node is drawn
// with. The practice's generated base view (StoriesNodeViewGenerated, in generated/) sets these parts on every Stories
// node, and every app's presentation of Stories nodes builds on it. An application sets its own over these with
// NodeViewPartsFor.
import type { NodeViewParts } from '@cdd/harness/graph/node-view'

// What the Stories practice draws differently from the base node view: nothing yet, so a Stories node says its reads,
// its edits and what the person entered as every node does.
export const storiesNodeViewParts: NodeViewParts = {}
