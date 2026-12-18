import { UX_NODE_KINDS } from '../generated/ux-node-kinds';
import { UxNodeViewGenerated } from '../generated/ux-node-view';

// The Knowledge Graph's presentation of UX nodes, kept by hand: only how that app draws them. Each kind of node
// the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name: none of its own yet, so its nodes take the app's plain mark.
export const UX_IN_THE_KNOWLEDGE_GRAPH = { kinds: UX_NODE_KINDS, baseView: UxNodeViewGenerated, marks: {} };
