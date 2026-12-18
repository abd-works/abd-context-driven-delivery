import { describe, expect, it } from 'vitest';
import { isBrowserNotice } from './browser-notices';

describe('an error event the page hears', () => {
  it('is a browser notice when a ResizeObserver could not deliver every change in one frame', () => {
    expect(isBrowserNotice({ error: null, message: 'ResizeObserver loop completed with undelivered notifications.' })).toBe(true);
  });

  it('is a browser notice for the older wording of the same notice', () => {
    expect(isBrowserNotice({ error: null, message: 'ResizeObserver loop limit exceeded' })).toBe(true);
  });

  it('is a failure when it carries an error the page threw', () => {
    expect(isBrowserNotice({ error: new Error('ResizeObserver loop completed with undelivered notifications.'), message: 'ResizeObserver loop completed with undelivered notifications.' })).toBe(false);
  });

  it('is a failure for any other message', () => {
    expect(isBrowserNotice({ error: null, message: 'Script error.' })).toBe(false);
  });
});
