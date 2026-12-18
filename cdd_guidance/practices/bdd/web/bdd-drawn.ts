import { BDD_NODE_KINDS } from './generated/bdd-node-kinds';
import { BddNodeViewGenerated } from './generated/bdd-node-view';
import { BDD_MARKS } from './bdd-marks';

// How every app draws BDD nodes, kept by hand and written once for the presentations of every app that draws them:
// each kind of node the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name.
export const BDD_DRAWN = { kinds: BDD_NODE_KINDS, baseView: BddNodeViewGenerated, marks: BDD_MARKS };
