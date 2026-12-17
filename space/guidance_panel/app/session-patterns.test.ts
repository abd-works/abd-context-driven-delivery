// The patterns of the session open in the page, turned on and off in the guidance panel, as
// story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-practice-and-pattern/
// toggle-practices-and-patterns/toggle_practices_and_patterns_story.test.md writes it.
import { describe, expect, it } from 'vitest';

import type { PageApi } from './page-api';
import { SessionPatterns } from './session-patterns';

// The session graph-fixes, which works with two patterns; folder is what the person picks in the folder dialog the session
// opens (session.choose_folder).
async function patterns(chosen: string[], folder = '') {
  const asked: string[][] = [];
  let on = chosen;
  const api = {
    async post(path: string, body: { overlays?: string[]; folder?: string }) {
      if (path === '/session/graph-fixes/choose-folder') return folder;
      if (path.endsWith('overlay-of')) return { overlay: String(body.folder).replace(/\\practices$/, '') };
      if (path.endsWith('choose-overlays')) asked.push((on = body.overlays!));
      return ['cdd_architecture', 'lern_domain_driven'].map((pattern) => ({ pattern, icon: '', is_chosen: on.includes(pattern) }));
    },
  } as unknown as PageApi;
  return { session: await new SessionPatterns(api, 'graph-fixes').read(), asked };
}

describe('The patterns of the open session', () => {
  it('should not be known until they are read', () => {
    expect(new SessionPatterns({} as PageApi, 'graph-fixes').on).toBeNull();
  });

  it('should turn a pattern on beside those on, through the session', async () => {
    const { session, asked } = await patterns(['cdd_architecture']);
    expect([(await session.toggled('lern_domain_driven')).on, asked]).toEqual(['cdd_architecture,lern_domain_driven', [['cdd_architecture', 'lern_domain_driven']]]);
  });

  it('should turn a pattern off', async () => {
    const { session } = await patterns(['cdd_architecture']);
    expect((await session.toggled('cdd_architecture')).on).toBe('');
  });

  it('should turn on the pattern kept in the folder picked', async () => {
    const { session } = await patterns([], 'C:\\dev\\patterns\\lern_domain_driven\\practices');
    expect((await session.withFolder()).on).toBe('lern_domain_driven');
  });

  it('should change nothing when no folder is picked', async () => {
    const { session, asked } = await patterns(['cdd_architecture']);
    expect([(await session.withFolder()).on, asked]).toEqual(['cdd_architecture', []]);
  });
});
