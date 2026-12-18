import { fileURLToPath } from 'node:url'

import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

const resolved = (path: string): string => fileURLToPath(new URL(path, import.meta.url))

export const aliases = {
  '@src': resolved('./src'),
  '@cdd': resolved('../../../.claude/language-adapters/typescript'),
  // The Story UI's routes the board serves import the Stories web package by this name, as the Story UI's own config does.
  '@practices': resolved('../../../cdd_guidance/practices'),
  // The comment box the Files app comments with too, kept beside the chat it sends to.
  '@comment-box': resolved('../../../harness/chat/app/comment-box'),
  // The generated views sit outside this package, so they reach React through this application's own copy.
  react: resolved('./node_modules/react'),
  'test-utils': resolved('./test-utils'),
}

export default defineConfig({ plugins: [react()], resolve: { alias: aliases }, build: { outDir: 'dist' } })
