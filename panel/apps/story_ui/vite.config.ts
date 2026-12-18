import { fileURLToPath } from 'node:url'

import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

import { STORY_MAP_PAGE } from './story-map-page'

const resolved = (path: string): string => fileURLToPath(new URL(path, import.meta.url))

// The board's server, which serves this page at /story-map and answers its /api calls (space/kanban's ports.json).
const BOARD = 'http://127.0.0.1:8778'

// Where the story tests of the stories the Story UI draws sit: the epic Author Story Maps under story_tests.
const STORY_UI_STORY_TESTS = '../../../story_tests/author-story-maps'

// The Stories practice's web package, whose hand-written sub-type of the generated Stories classes the Story UI draws on,
// and the Story UI's presentation of Stories nodes (story_ui/), with the specs of each beside it.
const STORIES_WEB = '../../../cdd_guidance/practices/stories/web'

// The generated story map classes sit in the Stories practice's web package, and what every practice shares in the
// install, both outside this package, so they take React from here.
export default defineConfig({
  base: `${STORY_MAP_PAGE}/`,
  plugins: [react()],
  resolve: {
    alias: {
      '@cdd': resolved('../../../.claude/language-adapters/typescript'),
      '@practices': resolved('../../../cdd_guidance/practices'),
      react: resolved('./node_modules/react'),
      '@monaco-editor/react': resolved('./node_modules/@monaco-editor/react'),
      // The page-tier story tests of the Story UI's stories sit in story_tests, outside this package, and take its test
      // library from here.
      '@testing-library/react': resolved('./node_modules/@testing-library/react'),
    },
  },
  build: { outDir: 'dist', emptyOutDir: true },
  // The page's own folder, as vite serves it by default, and the story tests of the Story UI's stories, served to the test
  // run from story_tests.
  server: { proxy: { '/api': BOARD }, fs: { allow: [resolved('.'), resolved(STORY_UI_STORY_TESTS), resolved(STORIES_WEB)] } },
  test: {
    // The page's own specs, the page-tier story tests of the Story UI's stories in story_tests (*.story.ui.test.tsx;
    // the *.story.ui.spec.ts beside them are Playwright's), and the specs of the Stories web package's sub-type.
    include: ['**/*.{test,spec}.?(c|m)[jt]s?(x)', `${STORY_UI_STORY_TESTS}/**/*.story.ui.test.tsx`, `${STORIES_WEB}/**/*.spec.{ts,tsx}`],
    environment: 'jsdom',
    // Node 25 and later give every process a localStorage of their own, which is undefined without a file to keep it in
    // and hides jsdom's, so the tests run with it off and read jsdom's.
    poolOptions: { forks: { execArgv: ['--no-experimental-webstorage'] } },
  },
})
