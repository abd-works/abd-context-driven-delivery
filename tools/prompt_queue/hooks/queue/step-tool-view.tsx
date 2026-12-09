import type { EngineInterface } from 'claude-code'

import type { StepTool } from '../../types'

type ElementTable = ReturnType<EngineInterface['ui']['resolve']>

// The chat bar's marks, so a task's tool reads as the chat bar's: its stage icons (harness/chat-ui's stage-client.ts),
// its action icons (action-button-view.tsx) and its format glyphs (bar-columns.ts). The chat bar is another plugin, so
// the band keeps its own copy; a mark the chat bar has none for shows a dot, as there.
const STAGE_ICONS: Record<string, string> = { discovery: '⌕', specification: '▤', implementation: '⚙', hardening: '⛨' }
const ACTION_ICONS: Record<string, string> = { generate: '▶', validate: '✓', iterate: '↻', sketch: '✎', render: '↗', document: '▯', partition: '⊞' }
const FORMAT_GLYPHS: Record<string, string> = { markdown: 'M↓', drawio: '◇', diagram: '◇', code: '</>', python: '</>', typescript: '</>', canvas: '▦' }
const NO_MARK = '•'
// The practice chip's words, dark on the practice's colour, as a board ticket's practice chip reads.
const CHIP_INK = '#111113'

/** A task's CDD tool beside its text: its stage icon, its practice as a chip in the practice's colour, and its action
 * and format marks; nothing for a task naming no tool. */
export function StepToolView(elements: ElementTable, key: string, tool: StepTool | undefined, isDim: boolean) {
  if (!tool) return null
  const { Box, Text } = elements
  return (
    <Box key={key} flexDirection="row" gap={1} flexShrink={0}>
      <Text dimColor={isDim}>{STAGE_ICONS[tool.stage] ?? NO_MARK}</Text>
      <Box backgroundColor={tool.colour} paddingX={1}>
        <Text color={CHIP_INK}>{tool.practice}</Text>
      </Box>
      <Text dimColor={isDim}>{ACTION_ICONS[tool.action] ?? NO_MARK}</Text>
      <Text dimColor={isDim}>{FORMAT_GLYPHS[tool.format] ?? NO_MARK}</Text>
    </Box>
  )
}
