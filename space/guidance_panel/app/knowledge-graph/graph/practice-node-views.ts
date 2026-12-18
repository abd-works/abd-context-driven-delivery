import { BDD_NODE_KINDS } from '@practices/bdd/web/generated/bdd-node-kinds';
import { BddNodeViewGenerated } from '@practices/bdd/web/generated/bdd-node-view';
import { CLEAN_ENGINEERING_NODE_KINDS } from '@practices/clean_engineering/web/generated/clean-engineering-node-kinds';
import { CleanEngineeringNodeViewGenerated } from '@practices/clean_engineering/web/generated/clean-engineering-node-view';
import { DDD_NODE_KINDS } from '@practices/ddd/web/generated/ddd-node-kinds';
import { DddNodeViewGenerated } from '@practices/ddd/web/generated/ddd-node-view';
import { STORIES_NODE_KINDS } from '@practices/stories/web/generated/stories-node-kinds';
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';
import { UX_NODE_KINDS } from '@practices/ux/web/generated/ux-node-kinds';
import { UxNodeViewGenerated } from '@practices/ux/web/generated/ux-node-view';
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
