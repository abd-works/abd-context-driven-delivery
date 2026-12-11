import type { EngineInterface } from 'claude-code'

import type { StepDirection } from '../../types'
import { TipLabelView } from './icon-button-view'

type ElementTable = ReturnType<EngineInterface['ui']['resolve']>

// The chat bar's marks, so a task's direction reads as the chat bar's: its stage icons (harness/chat-ui's
// stage-client.ts), its action icons (action-button-view.tsx) and its format glyphs (bar-columns.ts). The chat bar is
// another plugin, so the band keeps its own copy; a mark the chat bar has none for shows a dot, as there.
const STAGE_ICONS: Record<string, string> = { discovery: '⌕', specification: '▤', implementation: '⚙', hardening: '⛨' }
const ACTION_ICONS: Record<string, string> = { generate: '▶', validate: '✓', iterate: '↻', sketch: '✎', render: '↗', document: '▯', partition: '⊞' }
const FORMAT_GLYPHS: Record<string, string> = { markdown: 'M↓', drawio: '◇', diagram: '◇', code: '</>', python: '</>', typescript: '</>', canvas: '▦' }
const NO_MARK = '•'

/** A task's CDD direction beside its text, drawn from the direction the cdd server keeps on the step, never from its
 * words: for each practice its fidelity's stage icon and its short name in the practice's colour, then a mark for each
 * action and each format, all on the task's first line, with the direction in words on a tip while the pointer is over
 * them; nothing for a task given no direction. The practice is coloured words with no box behind them, since a box
 * stretched to a wrapped task's height. */
export function DirectionMarksView(elements: ElementTable, key: string, direction: StepDirection | undefined, isDim: boolean) {
  if (!direction) return null
  const { Box, Text } = elements
  return (
    <Box key={key} position="relative" flexShrink={0} alignSelf="flex-start">
      <Box key={`${key}-marks`} flexDirection="row" gap={1}>
        {direction.marks.flatMap((mark, place) => [
          ...(mark.stage ? [<Text key={`${key}-stage-${place}`} dimColor={isDim}>{STAGE_ICONS[mark.stage] ?? NO_MARK}</Text>] : []),
          <Text key={`${key}-practice-${place}`} bold color={mark.colour} dimColor={isDim}>{mark.practice}</Text>,
        ])}
        {(direction.actions ?? []).map(action => <Text key={`${key}-action-${action}`} dimColor={isDim}>{ACTION_ICONS[action] ?? NO_MARK}</Text>)}
        {(direction.formats ?? []).map(format => <Text key={`${key}-format-${format}`} dimColor={isDim}>{FORMAT_GLYPHS[format] ?? NO_MARK}</Text>)}
      </Box>
      {TipLabelView(elements, direction.words, 'right')}
    </Box>
  )
}
