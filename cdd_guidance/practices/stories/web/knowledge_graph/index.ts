import { STORIES_NODE_KINDS } from '../generated/stories-node-kinds';
import { StoriesNodeViewGenerated } from '../generated/stories-node-view';
import { STORIES_MARKS } from './stories-marks';

// The Knowledge Graph's presentation of Stories nodes, kept by hand: only how that app draws them. Each kind of node
// the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name.
export const STORIES_IN_THE_KNOWLEDGE_GRAPH = { kinds: STORIES_NODE_KINDS, baseView: StoriesNodeViewGenerated, marks: STORIES_MARKS };
