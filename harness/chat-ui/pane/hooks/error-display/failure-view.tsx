import type { EngineInterface } from 'claude-code'

import { BRAND } from '../shared/brand'
import { GlyphButtonView } from '../shared/glyph-button-view'
import { FIX_STAGES_SAID, dismissFailure, fixFailure, toggleFailure, type FailureClient } from './failure-client'

type ElementTable = ReturnType<EngineInterface['ui']['resolve']>

// A failure's colour as it stands: green once the chat reports it fixed, yellow while the chat reports it fixing, red
// while nobody sent it to be fixed.
function colourOf(failure: FailureClient): string {
  if (failure.isFixed) return BRAND.success
  return failure.fix ? BRAND.warning : BRAND.error
}

// The wash of a failure's colour behind its icon on each lit beat of its pulse.
function washOf(failure: FailureClient): string {
  if (failure.isFixed) return BRAND.successWash
  return failure.fix ? BRAND.warningWash : BRAND.errorWash
}

// The icon of a failure that just arrived pulses: its colour's wash lights behind it on every other beat for a moment,
// then the icon sits still. A failure already held when the line draws does not pulse.
function PulsingIconView(elements: ElementTable, failure: FailureClient, icon: unknown) {
  const { Box } = elements
  if (!failure.isPulsing) return icon
  return <Box key="failure-icon-pulse" backgroundColor={failure.isPulseLit ? washOf(failure) : undefined}>{icon}</Box>
}

// The failure as one icon on the line, beside the health mark, in its colour. The surface has no tooltip, so hovering
// the icon reveals a card above it with the failure's words, as hovering an app icon does; a press opens the failure's
// message above the line and a second press closes it, pulsing or not. A Button holds only strings and Text, so the card sits beside
// the icon in its Box, never inside it.
export function FailureIconView($: EngineInterface, elements: ElementTable, failure: FailureClient | null) {
  const { Box, Text } = elements
  if (!failure) return null
  return (
    <Box key="failure-icon-part" flexDirection="row">
      {PulsingIconView(elements, failure, GlyphButtonView(elements, 'failure-icon', '▲', colourOf(failure), () => toggleFailure($, failure), failure.isOpen))}
      <Box position="absolute" bottom={1} right={0} paddingX={1} backgroundColor={BRAND.raised} display="none" hover={{ display: 'flex' }}>
        <Text color={BRAND.text} wrap="truncate-end">{failure.failure}</Text>
      </Box>
    </Box>
  )
}

// The failure's message above the chat bar's line, once its icon opened it: what failed in red, the context it failed in beneath it, Fix to send both to the
// chat, and ✕ to dismiss it. Once Fix is pressed, a running bar stands in its place until the fix is in the chat; then
// the line turns yellow while the chat reports it fixing the failure, with the root cause once found, and green once
// the chat reports it fixed, saying whether to reload or reinstall.
export function FailureView($: EngineInterface, elements: ElementTable, failure: FailureClient | null) {
  const { Box, Button, Progress, Text } = elements
  if (!failure?.isOpen) return null
  const fix = failure.fix
  const color = colourOf(failure)
  return (
    <Box key="failure" flexDirection="column">
      <Box key="failure-line" flexDirection="row" gap={1} alignItems="center">
        <Text color={color}>{failure.failure}</Text>
        {failure.isFixing ? (
          <Progress key="fixing-failure" label="Sending the fix to Claude" />
        ) : fix ? null : (
          <Button key="fix-failure" label="Fix" variant="primary" onPress={() => fixFailure($, failure)} />
        )}
        {GlyphButtonView(elements, 'dismiss-failure', '✕', BRAND.muted, () => dismissFailure($, failure))}
      </Box>
      {fix && <Text key="failure-fix-stage" color={color}>{FIX_STAGES_SAID[fix.state] ?? fix.state}</Text>}
      {fix?.root_cause ? <Text key="failure-root-cause" color={color}>{`Root cause: ${fix.root_cause}`}</Text> : null}
      {fix?.note ? <Text key="failure-fix-note" color={BRAND.muted}>{fix.note}</Text> : null}
      <Text key="failure-context" color={BRAND.muted}>{failure.context}</Text>
    </Box>
  )
}
