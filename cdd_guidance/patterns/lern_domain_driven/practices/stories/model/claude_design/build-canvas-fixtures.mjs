// Bundles canvas fixtures for the browser. Run from the workspace root:
//   node build-canvas-fixtures.mjs <entry.ts> <out.js> [--test]
// The node tier (`*-node` modules, lowdb, node built-ins) stays out: each node module becomes a stand-in that
// exports the same names, so the domain repositories load and the node repositories are never reached.
// Vitest becomes a no-op in the normal bundle: shared stories import `expect` for their Thens, which it never runs.
// With --test, vitest becomes canvas-expect.mjs beside this script, a real expect, and the bundle, CanvasTests, runs the
// Thens with test(story, scenario); the real expect and chai add about half again to the bundle, so only it carries them.
// Each shared story file loads as identified-stories.json beside the entry holds it, with each scenario call that carries
// an identity written as scenario.identified(...), so the story runtime registers the call by its identity.
import { build } from 'esbuild';
import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const [entry, outfile, mode] = process.argv.slice(2);
const testBuild = mode === '--test';
const IDENTIFIED_FILE = path.join(path.dirname(path.resolve(entry)), 'identified-stories.json');
const IDENTIFIED = existsSync(IDENTIFIED_FILE) ? JSON.parse(readFileSync(IDENTIFIED_FILE, 'utf8')) : {};
// The key a source is kept under: its whole path, in lower case on Windows, as Python's os.path.normcase writes it.
const sourceKey = (file) => (process.platform === 'win32' ? path.resolve(file).toLowerCase() : path.resolve(file));
const REAL_EXPECT = fileURLToPath(new URL('./canvas-expect.mjs', import.meta.url));
const NODE_TIER = /-node$|^lowdb(\/.*)?$|^node:|^(fs|path|url|os|crypto|express)$/;
const EXPORTED = /export\s+(?:declare\s+)?(?:abstract\s+)?(?:const|let|var|class|function\*?|async\s+function)\s+([A-Za-z_$][\w$]*)/g;

const VITEST = `
const chain = new Proxy(function () { return chain; }, { get: () => chain, apply: () => chain });
export const expect = chain;
export const vi = chain;
export const describe = () => {};
export const it = () => {};
export const test = () => {};
export const beforeEach = () => {};
export const afterEach = () => {};
export const beforeAll = () => {};
export const afterAll = () => {};
`;

const identifiedStories = {
  name: 'canvas-identified-stories',
  setup(builder) {
    builder.onLoad({ filter: /\.story\.shared\.ts$/ }, (args) => {
      const contents = IDENTIFIED[sourceKey(args.path)];
      return contents === undefined ? undefined : { contents, loader: 'ts' };
    });
  },
};

const browserOnly = {
  name: 'canvas-browser-only',
  setup(builder) {
    builder.onResolve({ filter: /^vitest$/ }, () => (testBuild ? { path: REAL_EXPECT } : { path: 'vitest', namespace: 'canvas-stub' }));
    builder.onResolve({ filter: NODE_TIER }, async (args) => {
      if (args.pluginData?.real) return undefined;
      const resolved = await builder.resolve(args.path, { resolveDir: args.resolveDir, kind: args.kind, pluginData: { real: true } });
      return { path: resolved.path || args.path, namespace: 'canvas-stub' };
    });
    builder.onLoad({ filter: /.*/, namespace: 'canvas-stub' }, (args) => {
      if (args.path === 'vitest') return { contents: VITEST, loader: 'js' };
      let source = '';
      try { source = readFileSync(args.path, 'utf8'); } catch { source = ''; }
      const names = [...new Set([...source.matchAll(EXPORTED)].map((match) => match[1]))];
      // A capitalised name is a class: an empty class keeps `instanceof` checks on node types false instead of throwing.
      const contents = names.map((name) => (/^[A-Z]/.test(name) ? `export class ${name} {}` : `export const ${name} = undefined;`)).join('\n') + '\nexport default undefined;';
      return { contents, loader: 'js' };
    });
  },
};

await build({
  entryPoints: [entry],
  bundle: true,
  format: 'iife',
  // The test build sits beside the normal one on a canvas, with stores of its own, so a test run never changes a screen.
  globalName: testBuild ? 'CanvasTests' : 'CanvasFixtures',
  platform: 'browser',
  target: 'es2020',
  tsconfig: 'tsconfig.json',
  outfile,
  jsx: 'automatic',
  loader: { '.css': 'empty', '.svg': 'dataurl', '.png': 'dataurl' },
  define: { 'process.env.NODE_ENV': '"production"', __CANVAS_TEST_BUILD__: String(testBuild) },
  plugins: [identifiedStories, browserOnly],
  logLevel: 'warning',
});
