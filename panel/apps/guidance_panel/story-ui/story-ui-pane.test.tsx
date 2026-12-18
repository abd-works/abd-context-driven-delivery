import { act, cleanup, render } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';

import type { Look } from '../shared/page-look';
import { FRAMED_LOOK, FRAMED_READY } from '../../story_ui/story-map/story-map-framing';
import { StoryUiPane } from './story-ui-pane';

afterEach(cleanup);

// The guidance page's look as the pane reads it: the one worn, and a press of the panel's toggle wearing another.
class LookShown {
  private readonly listeners = new Set<() => void>();
  constructor(public worn: Look) {}
  onChanged(listener: () => void): () => void {
    this.listeners.add(listener);
    return () => void this.listeners.delete(listener);
  }
  wear(look: Look): void {
    this.worn = look;
    for (const listener of this.listeners) listener();
  }
}

const NO_CHANGES = { join: () => ({ leave: () => undefined }) };

// The Story UI pane framed under the guidance panel, with what it posts to the Story UI's window.
function shown(look: LookShown) {
  render(<StoryUiPane failed={() => undefined} said={() => undefined} graphFilter={null} changes={NO_CHANGES} look={look} />);
  const frame = document.querySelector('iframe.story-ui-pane') as HTMLIFrameElement;
  const posted = vi.spyOn(frame.contentWindow!, 'postMessage');
  const ready = () => act(() => void window.dispatchEvent(new MessageEvent('message', { data: { cdd: FRAMED_READY }, origin: window.location.origin, source: frame.contentWindow })));
  const looksTold = () => posted.mock.calls.map(([message]) => message as { cdd: string; look?: Look }).filter((message) => message.cdd === FRAMED_LOOK).map((message) => message.look);
  return { ready, looksTold };
}

// The Story UI wears the guidance page's look, one look for the whole page (the person, 2026-12-18: "dark mode light
// mode same").
describe('the Story UI pane in the guidance page', () => {
  it('should tell the Story UI the look the page wears once it says it is ready', () => {
    const { ready, looksTold } = shown(new LookShown('engineering'));
    ready();
    expect(looksTold()).toEqual(['engineering']);
  });

  it('should tell it the look again each time the panel changes it', () => {
    const look = new LookShown('light');
    const { ready, looksTold } = shown(look);
    ready();
    act(() => look.wear('engineering'));
    expect(looksTold()).toEqual(['light', 'engineering']);
  });
});
