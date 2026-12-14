import type { FormatGroupData } from '@cdd/space/session/session'

import { formatGlyphOf } from './format-chips'

// One format group the selected fidelities offer, with the chat bar's glyph: filled orange while chosen. A press chooses
// it or no longer, in every open UI; while any is chosen, only files in the formats chosen show.
export function FormatGroupView({ format, onToggle }: { format: FormatGroupData; onToggle: () => void }) {
  return (
    <button
      type="button"
      className={`format-toggle ${format.is_chosen ? 'is-chosen' : 'is-not-made'}`}
      aria-pressed={format.is_chosen}
      title={`${format.label}: offered by ${format.offered}; ${format.is_chosen ? 'selected, press to show every format' : 'press to show only the formats selected'}`}
      onClick={onToggle}
    >
      {formatGlyphOf(format.label)}
    </button>
  )
}
