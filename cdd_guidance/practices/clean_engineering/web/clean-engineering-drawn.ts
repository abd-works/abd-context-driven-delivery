import { CLEAN_ENGINEERING_NODE_KINDS } from './generated/clean-engineering-node-kinds';
import { CleanEngineeringNodeViewGenerated } from './generated/clean-engineering-node-view';
import { CLEAN_ENGINEERING_MARKS } from './clean-engineering-marks';

// How every app draws Clean Engineering nodes, kept by hand and written once for the presentations of every app that draws them:
// each kind of node the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name.
export const CLEAN_ENGINEERING_DRAWN = { kinds: CLEAN_ENGINEERING_NODE_KINDS, baseView: CleanEngineeringNodeViewGenerated, marks: CLEAN_ENGINEERING_MARKS };
