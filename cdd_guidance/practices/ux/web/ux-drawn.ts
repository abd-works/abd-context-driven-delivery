import { UX_NODE_KINDS } from './generated/ux-node-kinds';
import { UxNodeViewGenerated } from './generated/ux-node-view';

// How every app draws UX nodes, kept by hand and written once for the presentations of every app that draws them:
// each kind of node the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name: none of its own yet, so its nodes take the app's plain mark.
export const UX_DRAWN = { kinds: UX_NODE_KINDS, baseView: UxNodeViewGenerated, marks: {} };
