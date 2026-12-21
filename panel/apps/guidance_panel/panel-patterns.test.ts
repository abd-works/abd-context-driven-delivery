// The open session's patterns as the guidance panel shows them (PanelPatterns), on the generated pattern overlays client faked as
// session-patterns.test.ts fakes it. The page tests of Toggle Practices And Patterns prove the chips drawn; this proves
// that a read that fails still lets the panes waiting on the patterns show the graph.
import { afterEach, describe, expect, it, vi } from 'vitest';

import { PatternOverlaysClientGenerated } from '../../../harness/graph/web/generated/pattern-overlays';

import type { PageApi } from '@cdd/cdd-page-api';
import { PanelCalls } from './panel-calls';
import { PanelPatterns } from './panel-patterns';

describe('The patterns of the guidance panel', () => {
  afterEach(() => vi.restoreAllMocks());

  describe('with patterns that cannot be read', () => {
    it('should count no pattern on, so the panes waiting on them show the graph', async () => {
      vi.spyOn(PatternOverlaysClientGenerated.prototype, 'show').mockRejectedValue(new Error('the cdd server is not running'));
      const patterns = new PanelPatterns({} as PageApi, new PanelCalls(() => undefined));
      patterns.openFor('graph-fixes');
      await patterns.read();
      expect(patterns.shown?.on).toBe('');
    });
  });
});
