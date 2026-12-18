import { BDD_IN_THE_CONTENT_VIEWER } from '@practices/bdd/web/content_viewer';
import { CLEAN_ENGINEERING_IN_THE_CONTENT_VIEWER } from '@practices/clean_engineering/web/content_viewer';
import { DDD_IN_THE_CONTENT_VIEWER } from '@practices/ddd/web/content_viewer';
import { STORIES_IN_THE_CONTENT_VIEWER } from '@practices/stories/web/content_viewer';
import { UX_IN_THE_CONTENT_VIEWER } from '@practices/ux/web/content_viewer';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';

// Every practice's presentation in the Node Editor: the Node Editor edits the nodes the Content Viewer shows (the page's
// chosen nodes), so it takes each practice's presentation for the Content Viewer until a practice has one for the Node
// Editor of its own (no practice has a web/node_editor folder yet).
export const NODE_EDITOR_NODE_VIEWS = new NodeGraphViews()
  .registered(STORIES_IN_THE_CONTENT_VIEWER)
  .registered(UX_IN_THE_CONTENT_VIEWER)
  .registered(DDD_IN_THE_CONTENT_VIEWER)
  .registered(CLEAN_ENGINEERING_IN_THE_CONTENT_VIEWER)
  .registered(BDD_IN_THE_CONTENT_VIEWER);
