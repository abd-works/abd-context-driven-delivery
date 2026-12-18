// How the Story UI draws what the story map says about an epic or a story, kept by hand in its presentation of Stories
// nodes: a field under its heading. What is sent when the person leaves it is the app's, through the node's edits.
import { ShownTextArea } from './shown-fields';

// name: the node's; shown: what the field shows; onLeft: what the field holds when the person leaves it.
export function DescriptionField({ name, shown, onLeft }: { name: string; shown: string; onLeft: (text: string) => void }) {
  return (
    <div className="description-section">
      <div className="section-heading"><span>Description</span></div>
      <ShownTextArea
        shown={shown}
        className="description-input"
        aria-label={`Description of ${name}`}
        placeholder="What the story map says about it…"
        onClick={(e) => e.stopPropagation()}
        onBlur={(e) => onLeft(e.currentTarget.value)}
        onKeyDown={(e) => { if (e.key === 'Escape') e.currentTarget.value = shown; }}
      />
    </div>
  );
}
