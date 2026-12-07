import type { EngineInterface } from 'claude-code'

import { BRAND } from '../shared/brand'
import { GlyphButtonView } from '../shared/glyph-button-view'
import { FIX_STAGES_SAID, dismissFailure, fixFailure, type FailureClient } from './failure-client'

type ElementTable = ReturnType<EngineInterface['ui']['resolve']>

// A failure above the chat bar's line: what failed in red, the context it failed in beneath it, Fix to send both to the
// chat, and ✕ to dismiss it. Once Fix is pressed, a running bar stands in its place until the fix is in the chat; then
// the line turns yellow while the chat reports it fixing the failure, with the root cause once found, and green once
// the chat reports it fixed, saying whether to reload or reinstall.
export function FailureView($: EngineInterface, elements: ElementTable, failure: FailureClient | null) {
  const { Box, Button, Progress, Text } = elements
  if (!failure) return null
  const fix = failure.fix
  const color = failure.isFixed ? BRAND.success : fix ? BRAND.warning : BRAND.error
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
