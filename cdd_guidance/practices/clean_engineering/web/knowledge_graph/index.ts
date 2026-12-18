import { CLEAN_ENGINEERING_NODE_KINDS } from '../generated/clean-engineering-node-kinds';
import { CleanEngineeringNodeViewGenerated } from '../generated/clean-engineering-node-view';
import { CLEAN_ENGINEERING_MARKS } from './clean-engineering-marks';

// The Knowledge Graph's presentation of Clean Engineering nodes, kept by hand: only how that app draws them. Each kind of node
// the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name.
export const CLEAN_ENGINEERING_IN_THE_KNOWLEDGE_GRAPH = { kinds: CLEAN_ENGINEERING_NODE_KINDS, baseView: CleanEngineeringNodeViewGenerated, marks: CLEAN_ENGINEERING_MARKS };
