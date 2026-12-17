// Kept by hand in the Stories practice's client folder; the installer writes it, as it is, beside the Stories practice's
// generated base view (StoriesNodeViewGenerated), which sets these parts on every Stories node, so what is set here
// survives every install. An application sets its own over these with NodeViewPartsFor.
import type { NodeViewParts } from '../../harness/graph/node-view'

// What the Stories practice draws differently from the base node view: nothing yet, so a Stories node says its reads,
// its edits and what the person entered as every node does.
export const storiesNodeViewParts: NodeViewParts = {}
