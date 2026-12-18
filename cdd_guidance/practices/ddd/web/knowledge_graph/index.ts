import { DDD_NODE_KINDS } from '../generated/ddd-node-kinds';
import { DddNodeViewGenerated } from '../generated/ddd-node-view';
import { DDD_MARKS } from './ddd-marks';

// The Knowledge Graph's presentation of DDD nodes, kept by hand: only how that app draws them. Each kind of node
// the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name.
export const DDD_IN_THE_KNOWLEDGE_GRAPH = { kinds: DDD_NODE_KINDS, baseView: DddNodeViewGenerated, marks: DDD_MARKS };
