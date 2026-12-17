import { BDD_NODE_KINDS } from '@cdd/practices/bdd/bdd-node-kinds';
import { CLEAN_ENGINEERING_NODE_KINDS } from '@cdd/practices/clean_engineering/clean-engineering-node-kinds';
import { DDD_NODE_KINDS } from '@cdd/practices/ddd/ddd-node-kinds';
import { STORIES_NODE_KINDS } from '@cdd/practices/stories/stories-node-kinds';
import { UX_NODE_KINDS } from '@cdd/practices/ux/ux-node-kinds';
import { NodeGraphViews } from './node-graph-views';

// The kinds of node every practice declares, generated from their Python classes, so the Knowledge Graph's tree and the
// Node Editor draw and edit a node with its practice's generated parts.
export const NODE_VIEWS = new NodeGraphViews().registered([...STORIES_NODE_KINDS, ...UX_NODE_KINDS, ...DDD_NODE_KINDS, ...CLEAN_ENGINEERING_NODE_KINDS, ...BDD_NODE_KINDS]);
