import { BDD_IN_THE_CONTENT_VIEWER } from '@practices/bdd/web/content_viewer';
import { CLEAN_ENGINEERING_IN_THE_CONTENT_VIEWER } from '@practices/clean_engineering/web/content_viewer';
import { DDD_IN_THE_CONTENT_VIEWER } from '@practices/ddd/web/content_viewer';
import { STORIES_IN_THE_CONTENT_VIEWER } from '@practices/stories/web/content_viewer';
import { UX_IN_THE_CONTENT_VIEWER } from '@practices/ux/web/content_viewer';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';

// Every practice's presentation in the Content Viewer: the kinds of node it declares, generated from its Python classes, each
// with its practice's generated base view, and the mark beside each kind's name, so the Content Viewer draws and edits a node
// with its practice's parts as that practice draws them for it.
export const CONTENT_VIEWER_NODE_VIEWS = new NodeGraphViews()
  .registered(STORIES_IN_THE_CONTENT_VIEWER)
  .registered(UX_IN_THE_CONTENT_VIEWER)
  .registered(DDD_IN_THE_CONTENT_VIEWER)
  .registered(CLEAN_ENGINEERING_IN_THE_CONTENT_VIEWER)
  .registered(BDD_IN_THE_CONTENT_VIEWER);
