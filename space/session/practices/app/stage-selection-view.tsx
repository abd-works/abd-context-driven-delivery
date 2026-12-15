import type { StageSelectionData } from '@cdd/space/session/session'

// The chat bar's icon for each stage (harness/chat-ui/pane/hooks/chat-bar/stage-client.ts STAGE_ICONS), so a stage looks
// the same on the bar and here. A page short of room, as the Files app's bar, hides the name in its own styles.
const STAGE_ICONS: Record<string, string> = { Discovery: '⌕', Specification: '▤', Implementation: '⚙', Hardening: '⛨' }

// One stage, as the chat bar's stage buttons: filled orange while selected. A press selects the stage beside those
// selected, or no longer, in every open UI.
export function StageSelectionView({ stage, onToggle }: { stage: StageSelectionData; onToggle: () => void }) {
  return (
    <button
      type="button"
      className={`stage-toggle ${stage.is_selected ? 'is-shown' : ''}`}
      aria-pressed={stage.is_selected}
      title={`${stage.title}: ${stage.is_selected ? 'selected, press to hide its files here and on the chat bar' : 'press to show its files here and on the chat bar'}`}
      onClick={onToggle}
    >
      {STAGE_ICONS[stage.title] ?? ''}
      <span className="stage-name">{stage.title}</span>
    </button>
  )
}
