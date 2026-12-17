import { registerStoriesNodeViews } from '@stories-client/stories-node-views';
import { NodeGraphViews } from './node-graph-views';

// The node views each practice registers, so the Knowledge Graph's tree and the Node Editor draw and edit a node with its
// practice's generated parts.
export const NODE_VIEWS = registerStoriesNodeViews(new NodeGraphViews());
