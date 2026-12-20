import type { FormatsData } from '../../../../harness/guidance/web/generated/formats'

// The chat bar's glyph for each group of formats (harness/chat-ui/pane/hooks/chat-bar/bar-columns.ts FORMAT_GLYPHS), so
// a format looks the same on the bar and here. A group with no glyph shows its first and last letter, as it does there.
const FORMAT_GLYPHS: Record<string, string> = { markdown: 'M↓', diagram: '◇', code: '</>' }

export const formatGlyphOf = (label: string): string => FORMAT_GLYPHS[label] ?? `${label.charAt(0).toUpperCase()}${label.slice(-1)}`

// One chip as the guidance panel draws it, read from the session's formats: its name, how many fidelities in view
// offer it, whether it is on and shown as the master (Formats.enabled, Formats.leading), and the changes its fidelities'
// formats have not written, as many as the one furthest behind, with what failed on the last write.
export type FormatChip = { label: string; offered: number; is_chosen: boolean; is_master: boolean; behind: number; failure: string }

export function formatChipOf(formats: FormatsData, name: string): FormatChip {
  const named = formats.every.filter(format => format.name === name)
  return {
    label: name,
    offered: named.length,
    is_chosen: formats.enabled.includes(name),
    is_master: formats.leading.includes(name),
    behind: Math.max(0, ...named.map(format => format.behind)),
    failure: named.find(format => format.failure)?.failure ?? '',
  }
}
