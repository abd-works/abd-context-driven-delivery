import { BDD_NODE_KINDS } from '@cdd/practices/bdd/bdd-node-kinds';
import { BddNodeViewGenerated } from '@cdd/practices/bdd/bdd-node-view';
import { CLEAN_ENGINEERING_NODE_KINDS } from '@cdd/practices/clean_engineering/clean-engineering-node-kinds';
import { CleanEngineeringNodeViewGenerated } from '@cdd/practices/clean_engineering/clean-engineering-node-view';
import { DDD_NODE_KINDS } from '@cdd/practices/ddd/ddd-node-kinds';
import { DddNodeViewGenerated } from '@cdd/practices/ddd/ddd-node-view';
import { STORIES_NODE_KINDS } from '@cdd/practices/stories/stories-node-kinds';
import { StoriesNodeViewGenerated } from '@cdd/practices/stories/stories-node-view';
import { UX_NODE_KINDS } from '@cdd/practices/ux/ux-node-kinds';
import { UxNodeViewGenerated } from '@cdd/practices/ux/ux-node-view';
import { NodeGraphViews } from './node-graph-views';

// The kinds of node every practice declares, generated from their Python classes, each with its practice's generated
// base view, so the Knowledge Graph's tree, the Node Editor, the File Explorer and the Content Viewer draw and edit a node
// with its practice's generated parts.
export const NODE_VIEWS = new NodeGraphViews()
  .registered(STORIES_NODE_KINDS, StoriesNodeViewGenerated)
  .registered(UX_NODE_KINDS, UxNodeViewGenerated)
  .registered(DDD_NODE_KINDS, DddNodeViewGenerated)
  .registered(CLEAN_ENGINEERING_NODE_KINDS, CleanEngineeringNodeViewGenerated)
  .registered(BDD_NODE_KINDS, BddNodeViewGenerated);
