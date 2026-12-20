import { fileURLToPath } from 'node:url'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const resolved = (path: string): string => fileURLToPath(new URL(path, import.meta.url))

// The generated clients and views sit in the project's install, outside this package, so they take React from here, and
// the page reaches them by @cdd as the type check does (tsconfig.json).
export default defineConfig({
  plugins: [react()],
  resolve: {
    alias: {
      '@cdd': resolved('../../../{{install}}/language-adapters/typescript'),
      react: resolved('./node_modules/react'),
    },
  },
  server: { fs: { allow: [resolved('../../..')] } },
})
