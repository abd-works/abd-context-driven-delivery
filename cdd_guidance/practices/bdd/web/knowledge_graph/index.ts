import { BDD_NODE_KINDS } from '../generated/bdd-node-kinds';
import { BddNodeViewGenerated } from '../generated/bdd-node-view';
import { BDD_MARKS } from './bdd-marks';

// The Knowledge Graph's presentation of BDD nodes, kept by hand: only how that app draws them. Each kind of node
// the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name.
export const BDD_IN_THE_KNOWLEDGE_GRAPH = { kinds: BDD_NODE_KINDS, baseView: BddNodeViewGenerated, marks: BDD_MARKS };
