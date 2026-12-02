// The comment box's own specs, run with the Files app's installed packages, since this folder holds only the shared
// components the Files app and the board build into their pages:
//   cd harness/files_app/app; npx vitest run --config ../../chat/app/vitest.config.mjs
import { fileURLToPath } from 'node:url'

const fromFilesApp = path => fileURLToPath(new URL(`../../files_app/app/node_modules/${path}`, import.meta.url))

export default {
  root: fileURLToPath(new URL('.', import.meta.url)),
  esbuild: { jsx: 'automatic' },
  resolve: {
    alias: {
      react: fromFilesApp('react'),
      'react-dom': fromFilesApp('react-dom'),
      '@testing-library/react': fromFilesApp('@testing-library/react'),
    },
  },
  test: { environment: 'jsdom', include: ['**/*.spec.tsx'] },
}
