// The comment box's own specs, run with the guidance page's installed packages, since this folder holds only the shared
// components the guidance page and the board build into their pages:
//   cd panel/apps/guidance_panel; npx vitest run --config ../../../harness/chat/web/vitest.config.mjs
import { fileURLToPath } from 'node:url'

const fromGuidancePage = path => fileURLToPath(new URL(`../../../panel/apps/guidance_panel/node_modules/${path}`, import.meta.url))

export default {
  root: fileURLToPath(new URL('.', import.meta.url)),
  esbuild: { jsx: 'automatic' },
  resolve: {
    alias: {
      react: fromGuidancePage('react'),
      'react-dom': fromGuidancePage('react-dom'),
      '@testing-library/react': fromGuidancePage('@testing-library/react'),
    },
  },
  test: { environment: 'jsdom', include: ['**/*.spec.tsx'] },
}
