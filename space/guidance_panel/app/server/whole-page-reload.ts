import type { Plugin } from 'vite';

// How long the page's files stay unchanged before the open pages load again: a checkout writes its files over a moment,
// and a page loaded part way through would run some files of each commit.
export const QUIET_BEFORE_RELOAD_MS = 300;

// The open guidance pages load again in full whenever a file they run changes, once the files stop changing, in place of
// Vite swapping each changed module into the running page. A hot deploy moves the served worktree to another commit and
// changes many of the page's files at once; a component swapped in with hooks of another shape stops React with
// 'Should have a queue', so a swap leaves the page broken where a reload leaves it running the new code.
export function wholePageReload(quietMs = QUIET_BEFORE_RELOAD_MS): Plugin {
  let waiting: ReturnType<typeof setTimeout> | undefined;
  return {
    name: 'cdd-whole-page-reload',
    apply: (_config, { command, mode }) => command === 'serve' && mode !== 'test',
    hotUpdate: {
      order: 'pre',
      handler({ modules }) {
        if (this.environment.name !== 'client' || modules.length === 0) return;
        const hot = this.environment.hot;
        clearTimeout(waiting);
        waiting = setTimeout(() => {
          waiting = undefined;
          hot.send({ type: 'full-reload' });
        }, quietMs);
        return [];
      },
    },
  };
}
