import { BDD_IN_THE_KNOWLEDGE_GRAPH } from '@practices/bdd/web/knowledge_graph';
import { CLEAN_ENGINEERING_IN_THE_KNOWLEDGE_GRAPH } from '@practices/clean_engineering/web/knowledge_graph';
import { DDD_IN_THE_KNOWLEDGE_GRAPH } from '@practices/ddd/web/knowledge_graph';
import { STORIES_IN_THE_KNOWLEDGE_GRAPH } from '@practices/stories/web/knowledge_graph';
import { UX_IN_THE_KNOWLEDGE_GRAPH } from '@practices/ux/web/knowledge_graph';
import { NodeGraphViews } from './node-graph-views';

// Every practice's presentation in the Knowledge Graph: the kinds of node it declares, generated from its Python
// classes, each with its practice's generated base view, and the mark beside each kind's name, so the Knowledge Graph's
// tree, the Node Editor, the File Explorer and the Content Viewer draw and edit a node with its practice's parts.
export const NODE_VIEWS = new NodeGraphViews()
  .registered(STORIES_IN_THE_KNOWLEDGE_GRAPH)
  .registered(UX_IN_THE_KNOWLEDGE_GRAPH)
  .registered(DDD_IN_THE_KNOWLEDGE_GRAPH)
  .registered(CLEAN_ENGINEERING_IN_THE_KNOWLEDGE_GRAPH)
  .registered(BDD_IN_THE_KNOWLEDGE_GRAPH);
