import { useEffect, useMemo } from 'react';

import type { GuidancePanel } from './guidance-panel';
import { pageApi } from './page-api';
import { FilesLink } from './shared/files/files-link';
import { FilesPage } from './shared/files/files-page';

const FILE_EXPLORER = 'file-explorer';
const CONTENT_VIEWER = 'content-viewer';
const KNOWLEDGE_GRAPH = 'knowledge-graph';
const NODE_EDITOR = 'node-editor';

function showContentViewer(panel: GuidancePanel): void {
  if (!panel.panes.isOn(CONTENT_VIEWER)) void panel.panes.turnOn(CONTENT_VIEWER, true);
}

function showNodeEditor(panel: GuidancePanel): void {
  if (!panel.panes.isOn(NODE_EDITOR)) void panel.panes.turnOn(NODE_EDITOR, true);
}

// The files of the session open in the page and the nodes chosen in it, which the Knowledge Graph app, the File Explorer,
// the Content Viewer and the Node Editor draw together, so what is pressed in one shows in the others. They are read
// while any of the first three is on, for the stages, practices and formats the panel has on, since the Knowledge Graph shows the nodes of the
// files listed, and made anew for another session; null while none is open.
export function useSessionFiles(panel: GuidancePanel): FilesPage | null {
  const session = panel.opening ? null : panel.session;
  const { guidance } = panel.selection;
  const isViewing = panel.panes.isOn(CONTENT_VIEWER);
  const isShown = panel.panes.isOn(FILE_EXPLORER) || panel.panes.isOn(KNOWLEDGE_GRAPH) || isViewing;
  const page = useMemo(
    () => (session ? new FilesPage(pageApi, new FilesLink(session, window.location.search), () => showContentViewer(panel), () => showNodeEditor(panel), panel.panelFixSending.client) : null),
    [session?.root, session?.name],
  );
  // A newer build of the page's server says once, where the page's failures are, that the page must be reloaded.
  useEffect(() => (page ? pageApi.onServerUpdated((notice) => page.notices.fixes.showServerUpdated(notice)) : undefined), [page]);
  useEffect(() => void page?.drawFiles(isViewing), [page, isViewing]);
  useEffect(() => {
    if (page && isShown && guidance) void page.guidance.accept(guidance);
  }, [page, isShown, guidance]);
  // Set as the page draws, so the Knowledge Graph's want and the File Explorer's graph list's name the same patterns when
  // the Knowledge Graph's pane checks them; the list checks its own once drawn.
  const patternsOn = panel.patterns.shown?.on ?? '';
  page?.graph.patternsShown(patternsOn);
  useEffect(() => page?.graph.checked(), [page, patternsOn]);
  // The File Explorer's graph keeps to the practices the panel has on, as the Knowledge Graph's tree does.
  const { practicesOn } = panel.selection;
  useEffect(() => page?.graph.practicesShown(practicesOn), [page, practicesOn]);
  const isReady = isShown && guidance !== null;
  useEffect(() => (page && isReady ? page.start() : undefined), [page, isReady]);
  return page;
}
