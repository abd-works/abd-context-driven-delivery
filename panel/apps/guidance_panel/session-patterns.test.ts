// The patterns of the session open in the page, turned on and off in the guidance panel, as
// story_tests/interact-with-generated-content-using-guidance-panel/filter-all-uis-by-practice-and-pattern/
// toggle-practices-and-patterns/toggle_practices_and_patterns_story.test.md writes it. The session decides what a press
// turns on or off (Ticket.toggle_overlay, Ticket.add_overlay_folder, whose Python examples are in kanban_tools_spec), so
// these fake the generated clients' answers and check only what the page sends and shows.
import { afterEach, describe, expect, it, vi } from 'vitest';

import { TicketClientGenerated } from '@cdd/space/kanban/ticket';
import { SessionClientGenerated } from '@cdd/space/session/session';

import type { PageApi } from '@cdd/cdd-page-api';
import { SessionPatterns } from './session-patterns';

const PATTERNS = ['cdd_architecture', 'lern_domain_driven'];

// The overlay choices of the session graph-fixes, which works with two patterns, with chosen on.
const choicesOf = (chosen: string[]) => PATTERNS.map((pattern) => ({ pattern, icon: '', is_chosen: chosen.includes(pattern) }));

// The session graph-fixes as its generated clients answer it: chosen on when read, after on once a press or a folder is
// handed over, and folder as what the person picks in the folder dialog the session opens (session.choose_folder).
async function patterns(chosen: string[], after: string[], folder = '') {
  vi.spyOn(TicketClientGenerated.prototype, 'overlayChoices').mockResolvedValue(choicesOf(chosen));
  const toggleOverlay = vi.spyOn(TicketClientGenerated.prototype, 'toggleOverlay').mockResolvedValue(choicesOf(after));
  const addOverlayFolder = vi.spyOn(TicketClientGenerated.prototype, 'addOverlayFolder').mockResolvedValue(choicesOf(after));
  vi.spyOn(SessionClientGenerated.prototype, 'chooseFolder').mockResolvedValue(folder || null);
  return { session: await new SessionPatterns({} as PageApi, 'graph-fixes').read(), toggleOverlay, addOverlayFolder };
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
    const { session, toggleOverlay } = await patterns(['cdd_architecture'], PATTERNS);
    await session.toggled('lern_domain_driven');
    expect(toggleOverlay.mock.calls).toEqual([['lern_domain_driven']]);
  });

  it('should show the patterns the session answers after a press', async () => {
    const { session } = await patterns(['cdd_architecture'], PATTERNS);
    expect((await session.toggled('lern_domain_driven')).on).toBe('cdd_architecture,lern_domain_driven');
  });

  it('should hand the session the folder picked', async () => {
    const { session, addOverlayFolder } = await patterns([], ['lern_domain_driven'], 'C:\\dev\\patterns\\lern_domain_driven');
    await session.withFolder();
    expect(addOverlayFolder.mock.calls).toEqual([['C:\\dev\\patterns\\lern_domain_driven']]);
  });

  it('should show the patterns the session answers for the folder picked', async () => {
    const { session } = await patterns([], ['lern_domain_driven'], 'C:\\dev\\patterns\\lern_domain_driven');
    expect((await session.withFolder()).on).toBe('lern_domain_driven');
  });

  it('should send nothing and show the same patterns when no folder is picked', async () => {
    const { session, addOverlayFolder } = await patterns(['cdd_architecture'], []);
    expect([(await session.withFolder()).on, addOverlayFolder.mock.calls]).toEqual(['cdd_architecture', []]);
  });
});
