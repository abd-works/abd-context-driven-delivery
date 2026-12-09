import type { EngineInterface } from 'claude-code'

import type { StepTool } from '../../types'
import { TipLabelView } from './icon-button-view'

type ElementTable = ReturnType<EngineInterface['ui']['resolve']>

// The chat bar's marks, so a task's tool reads as the chat bar's: its stage icons (harness/chat-ui's stage-client.ts),
// its action icons (action-button-view.tsx) and its format glyphs (bar-columns.ts). The chat bar is another plugin, so
// the band keeps its own copy; a mark the chat bar has none for shows a dot, as there.
const STAGE_ICONS: Record<string, string> = { discovery: '⌕', specification: '▤', implementation: '⚙', hardening: '⛨' }
const ACTION_ICONS: Record<string, string> = { generate: '▶', validate: '✓', iterate: '↻', sketch: '✎', render: '↗', document: '▯', partition: '⊞' }
const FORMAT_GLYPHS: Record<string, string> = { markdown: 'M↓', drawio: '◇', diagram: '◇', code: '</>', python: '</>', typescript: '</>', canvas: '▦' }
const NO_MARK = '•'

/** A task's CDD tool beside its text: its stage icon, its practice's short name in the practice's colour, and its action
 * and format marks, all on the task's first line, with the tool in words on a tip while the pointer is over them;
 * nothing for a task naming no tool. The practice is coloured words with no box behind them, since a box stretched to a
 * wrapped task's height. */
export function StepToolView(elements: ElementTable, key: string, tool: StepTool | undefined, isDim: boolean) {
  if (!tool) return null
  const { Box, Text } = elements
  return (
    <Box key={key} position="relative" flexShrink={0} alignSelf="flex-start">
      <Box key={`${key}-marks`} flexDirection="row" gap={1}>
        <Text dimColor={isDim}>{STAGE_ICONS[tool.stage] ?? NO_MARK}</Text>
        <Text bold color={tool.colour} dimColor={isDim}>{tool.practice}</Text>
        <Text dimColor={isDim}>{ACTION_ICONS[tool.action] ?? NO_MARK}</Text>
        <Text dimColor={isDim}>{FORMAT_GLYPHS[tool.format] ?? NO_MARK}</Text>
      </Box>
      {TipLabelView(elements, tool.words, '', 'right')}
    </Box>
  )
}
