import { STORIES_NODE_KINDS } from './generated/stories-node-kinds';
import { StoriesNodeViewGenerated } from './generated/stories-node-view';
import { STORIES_MARKS } from './stories-marks';

// How every app draws Stories nodes, kept by hand and written once for the presentations of every app that draws them:
// each kind of node the practice declares, drawn with the practice's generated base view, and the mark beside each kind's name.
export const STORIES_DRAWN = { kinds: STORIES_NODE_KINDS, baseView: StoriesNodeViewGenerated, marks: STORIES_MARKS };
