import { GraphClientGenerated } from '@cdd/harness/graph/graph';

// The explorer's graph: the one the cdd server holds, with the folder dialog only this page opens.
export class GraphClient extends GraphClientGenerated {
  async chooseOverlayFolder(): Promise<string> {
    const folder = (await this.api.post<{ folder: string }>('/explorer/choose-folder', { title: 'Select a pattern overlay folder (contains practices/)' }))?.folder;
    if (!folder) {
      return '';
    }
    return (await this.overlayOf(folder))?.overlay ?? '';
  }
}
