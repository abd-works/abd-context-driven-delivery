import { useEffect, useMemo } from 'react';

import type { GuidancePanel } from './guidance-panel';
import { pageApi } from './page-api';
import { FilesLink } from './shared/files/files-link';
import { FilesPage } from './shared/files/files-page';

const FILE_EXPLORER = 'file-explorer';
const CONTENT_VIEWER = 'content-viewer';

// The files of the session open in the page, which the File Explorer and the Content Viewer draw together, so a file
// pressed in the one opens in the other. They are read while either pane is on, for the stages, practices and formats
// the panel has on, and made anew for another session; null while none is open.
export function useSessionFiles(panel: GuidancePanel): FilesPage | null {
  const session = panel.opening ? null : panel.session;
  const { guidance } = panel;
  const isOn = (kind: string) => (panel.panes ?? []).some((pane) => pane.kind === kind && pane.is_on);
  const isShown = isOn(FILE_EXPLORER) || isOn(CONTENT_VIEWER);
  const isViewing = isOn(CONTENT_VIEWER);
  const page = useMemo(
    () => (session ? new FilesPage(pageApi, FilesLink.ofSession(session, window.location.search)) : null),
    [session?.root, session?.name],
  );
  useEffect(() => void page?.drawFiles(isViewing), [page, isViewing]);
  useEffect(() => {
    if (page && isShown && guidance) void page.guidance.accept(guidance);
  }, [page, isShown, guidance]);
  const isReady = isShown && guidance !== null;
  useEffect(() => (page && isReady ? page.start() : undefined), [page, isReady]);
  return page;
}
