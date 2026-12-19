// Scratch config of card 9b39e3b56078, removed before commit: every file of the install's adapters that a template
// writes is taken from harness/installation/templates instead, so the tests run the base as the next install writes it.
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { mergeConfig, type Plugin } from 'vite';
import base from './vite.config';

const here = dirname(fileURLToPath(import.meta.url));
const slashed = (path: string): string => path.replace(/\\/g, '/');
const templates = slashed(resolve(here, '../../../harness/installation/templates/typescript'));
const adapters = slashed(resolve(here, '../../../.claude/language-adapters/typescript'));
// The adapters written from the Python as it stands now into a scratch folder (ADAPTERS_9B39), never into this checkout.
const written = slashed(process.env.ADAPTERS_9B39 ?? adapters);
const found = (path: string): string | null => ['', '.ts', '.tsx', '/index.ts'].map((ext) => path + ext).find((each) => existsSync(each) && !each.endsWith('/')) ?? null;
// A template whose imports the install fills in ("__FIX_SENDING__") is taken from the adapters, as the install wrote it.
const filled = (path: string | null): string | null => (path && !/from ['"]__[A-Z_]+__['"]/.test(readFileSync(path, 'utf-8')) ? path : null);

function templatesFirst(): Plugin {
  return {
    name: 'templates-first',
    enforce: 'pre',
    async resolveId(source, importer, options) {
      if (importer && source.startsWith('.') && slashed(importer).startsWith(templates)) {
        const wanted = slashed(resolve(dirname(importer), source));
        return filled(found(wanted)) ?? found(join(written, wanted.slice(templates.length)));
      }
      const resolvedId = await this.resolve(source, importer, { ...options, skipSelf: true });
      if (!resolvedId) return null;
      const id = slashed(resolvedId.id);
      const inAdapters = id.startsWith(adapters) ? id.slice(adapters.length) : id.startsWith(written) ? id.slice(written.length) : null;
      if (inAdapters === null) return resolvedId;
      const bare = inAdapters.replace(/\.(ts|tsx)$/, '');
      return filled(found(templates + bare)) ?? found(written + bare) ?? resolvedId;
    },
  };
}

export default mergeConfig(base, { plugins: [templatesFirst()] });
