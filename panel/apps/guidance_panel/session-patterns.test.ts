// The patterns of the session open in the page, turned on and off in the guidance panel, as
// story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-practice-and-pattern/
// toggle-practices-and-patterns/toggle_practices_and_patterns_story.test.md writes it. The session decides what a press
// lays on or takes off (pattern-overlay.apply, pattern-overlays.add_from_folder, whose Python examples are in
// kanban_tools_spec), so these fake the generated clients' answers and check only what the page sends and shows.
import { afterEach, describe, expect, it, vi } from 'vitest';

import { PatternOverlayClientGenerated } from '../../../harness/graph/web/generated/pattern-overlay';
import { PatternOverlaysClientGenerated } from '../../../harness/graph/web/generated/pattern-overlays';
import { SessionClientGenerated } from '../../../space/session/web/generated/session';

import type { PageApi } from '@cdd/cdd-page-api';
import { SessionPatterns } from './session-patterns';

const PATTERNS = ['cdd_architecture', 'lern_domain_driven'];

// The pattern overlays of the session graph-fixes, which works with two patterns, with applied on.
const overlaysOf = (applied: string[]) => ({
  session_file: 'graph-fixes',
  every: PATTERNS.map((name) => ({ session_file: 'graph-fixes', name, icon: '', folder: `cdd_guidance/patterns/${name}`, applied: applied.includes(name) })),
});

// The session graph-fixes as its generated clients answer it: applied on when first read, after on once a press or a
// folder is handed over, and folder as what the person picks in the folder dialog the session opens (session.choose_folder).
async function patterns(applied: string[], after: string[], folder = '') {
  vi.spyOn(PatternOverlaysClientGenerated.prototype, 'show').mockResolvedValueOnce(overlaysOf(applied) as never).mockResolvedValue(overlaysOf(after) as never);
  const apply = vi.spyOn(PatternOverlayClientGenerated.prototype, 'apply').mockResolvedValue(null);
  const addFromFolder = vi.spyOn(PatternOverlaysClientGenerated.prototype, 'addFromFolder').mockResolvedValue(null);
  vi.spyOn(SessionClientGenerated.prototype, 'chooseFolder').mockResolvedValue(folder || null);
  return { session: await new SessionPatterns({} as PageApi, 'graph-fixes').read(), apply, addFromFolder };
}

describe('The patterns of the open session', () => {
  afterEach(() => vi.restoreAllMocks());

  it('should not be known until they are read', () => {
    expect(new SessionPatterns({} as PageApi, 'graph-fixes').on).toBeNull();
  });

  it('should show the patterns the session has on once read', async () => {
    const { session } = await patterns(['cdd_architecture'], []);
    expect(session.on).toBe('cdd_architecture');
  });

  it('should send the session the pattern pressed alone', async () => {
    const { session, apply } = await patterns(['cdd_architecture'], PATTERNS);
    await session.toggled('lern_domain_driven');
    expect(apply.mock.calls).toEqual([[true]]);
  });

  it('should show the patterns the session answers after a press', async () => {
    const { session } = await patterns(['cdd_architecture'], PATTERNS);
    expect((await session.toggled('lern_domain_driven')).on).toBe('cdd_architecture,lern_domain_driven');
  });

  it('should hand the session the folder picked', async () => {
    const { session, addFromFolder } = await patterns([], ['lern_domain_driven'], 'C:\\dev\\patterns\\lern_domain_driven');
    await session.withFolder();
    expect(addFromFolder.mock.calls).toEqual([['C:\\dev\\patterns\\lern_domain_driven']]);
  });

  it('should show the patterns the session answers for the folder picked', async () => {
    const { session } = await patterns([], ['lern_domain_driven'], 'C:\\dev\\patterns\\lern_domain_driven');
    expect((await session.withFolder()).on).toBe('lern_domain_driven');
  });

  it('should send nothing and show the same patterns when no folder is picked', async () => {
    const { session, addFromFolder } = await patterns(['cdd_architecture'], []);
    expect([(await session.withFolder()).on, addFromFolder.mock.calls]).toEqual(['cdd_architecture', []]);
  });
});
