// Scratch config of card 9b39e3b56078, removed before commit: the base taken from harness/installation/templates where
// it writes a file, else from the install's adapters.
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { mergeConfig, type Plugin } from 'vite';
import base from './vite.config';

const here = dirname(fileURLToPath(import.meta.url));
const templates = resolve(here, '../../../harness/installation/templates/typescript');
const adapters = resolve(here, '../../../.claude/language-adapters/typescript');
const found = (path: string): string | null => ['', '.ts', '.tsx', '/index.ts'].map((ext) => path + ext).find((each) => existsSync(each) && !each.endsWith('/')) ?? null;

function templatesFirst(): Plugin {
  return {
    name: 'templates-first',
    enforce: 'pre',
    resolveId(source, importer) {
      if (source.startsWith('@cdd/')) {
        const rest = source.slice(5);
        return found(join(templates, rest)) ?? found(join(adapters, rest));
      }
      if (importer && source.startsWith('.') && importer.replace(/\\/g, '/').startsWith(templates.replace(/\\/g, '/'))) {
        const wanted = resolve(dirname(importer), source);
        const inTemplates = found(wanted);
        if (inTemplates) return inTemplates;
        return found(join(adapters, wanted.slice(templates.length)));
      }
      return null;
    },
  };
}

export default mergeConfig(base, { plugins: [templatesFirst()] });
