import { registerBddNodeViews } from '@bdd-client/bdd-node-views';
import { registerCleanEngineeringNodeViews } from '@clean-engineering-client/clean-engineering-node-views';
import { registerDddNodeViews } from '@ddd-client/ddd-node-views';
import { registerStoriesNodeViews } from '@stories-client/stories-node-views';
import { registerUxNodeViews } from '@ux-client/ux-node-views';
import { NodeGraphViews } from './node-graph-views';

// The node views each practice registers, so the Knowledge Graph's tree and the Node Editor draw and edit a node with its
// practice's generated parts.
export const NODE_VIEWS = [registerStoriesNodeViews, registerUxNodeViews, registerDddNodeViews, registerCleanEngineeringNodeViews, registerBddNodeViews].reduce(
  (views, register) => register(views),
  new NodeGraphViews(),
);
