import { DDD_NODE_KINDS } from './generated/ddd-node-kinds';
import { DddNodeViewGenerated } from './generated/ddd-node-view';
import { DDD_MARKS } from './ddd-marks';

// How every app draws DDD nodes, kept by hand and written once for the presentations of every app that draws them:
// each kind of node the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name.
export const DDD_DRAWN = { kinds: DDD_NODE_KINDS, baseView: DddNodeViewGenerated, marks: DDD_MARKS };
