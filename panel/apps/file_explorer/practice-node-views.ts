import { BDD_IN_THE_FILE_EXPLORER } from '@practices/bdd/web/file_explorer';
import { CLEAN_ENGINEERING_IN_THE_FILE_EXPLORER } from '@practices/clean_engineering/web/file_explorer';
import { DDD_IN_THE_FILE_EXPLORER } from '@practices/ddd/web/file_explorer';
import { STORIES_IN_THE_FILE_EXPLORER } from '@practices/stories/web/file_explorer';
import { UX_IN_THE_FILE_EXPLORER } from '@practices/ux/web/file_explorer';
import { NodeGraphViews } from '@cdd/harness/graph/node-graph-views';

// Every practice's presentation in the File Explorer: the kinds of node it declares, generated from its Python classes, each
// with its practice's generated base view, and the mark beside each kind's name, so the File Explorer draws and edits a node
// with its practice's parts as that practice draws them for it.
export const FILE_EXPLORER_NODE_VIEWS = new NodeGraphViews()
  .registered(STORIES_IN_THE_FILE_EXPLORER)
  .registered(UX_IN_THE_FILE_EXPLORER)
  .registered(DDD_IN_THE_FILE_EXPLORER)
  .registered(CLEAN_ENGINEERING_IN_THE_FILE_EXPLORER)
  .registered(BDD_IN_THE_FILE_EXPLORER);
