// @vitest-environment node
import type { EnvironmentModuleNode, HotUpdateOptions } from 'vite';
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';

import { QUIET_BEFORE_RELOAD_MS, wholePageReload } from './whole-page-reload';

const sent: unknown[] = [];
const environmentNamed = (name: string) => ({ name, hot: { send: (payload: unknown) => void sent.push(payload) } });
const changed = (file: string, runs: boolean) =>
  ({ type: 'update', file, timestamp: 0, modules: runs ? [{ id: file } as EnvironmentModuleNode] : [], read: async () => '', server: {} }) as unknown as HotUpdateOptions;

function hotUpdate(environment: string, options: HotUpdateOptions) {
  const hook = wholePageReload().hotUpdate as { handler: (this: unknown, options: HotUpdateOptions) => unknown };
  return hook.handler.call({ environment: environmentNamed(environment) }, options);
}

describe('the whole page reload of the guidance page', () => {
  beforeEach(() => {
    sent.length = 0;
    vi.useFakeTimers();
  });
  afterEach(() => vi.useRealTimers());

  describe('with a changed file the page does not run', () => {
    it('leaves the open pages as they are', async () => {
      expect(hotUpdate('client', changed('notes.md', false))).toBeUndefined();
      await vi.advanceTimersByTimeAsync(QUIET_BEFORE_RELOAD_MS * 2);
      expect(sent).toEqual([]);
    });
  });

  describe('with a changed file of another environment than the page', () => {
    it('leaves that environment to Vite', async () => {
      expect(hotUpdate('ssr', changed('page.tsx', true))).toBeUndefined();
      await vi.advanceTimersByTimeAsync(QUIET_BEFORE_RELOAD_MS * 2);
      expect(sent).toEqual([]);
    });
  });

  describe('that is applied', () => {
    it('serves only a page Vite serves, not a build or a test run', () => {
      const apply = wholePageReload().apply as (config: object, env: { command: string; mode: string }) => boolean;
      expect([
        apply({}, { command: 'serve', mode: 'development' }),
        apply({}, { command: 'build', mode: 'production' }),
        apply({}, { command: 'serve', mode: 'test' }),
      ]).toEqual([true, false, false]);
    });
  });
});
