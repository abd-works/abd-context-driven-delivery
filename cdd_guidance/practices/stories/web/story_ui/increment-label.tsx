// How the Story UI draws an increment's name bar, kept by hand in its presentation of Stories nodes: its drag handle,
// fold and focus, its name and its Delete. What fold, focus and Delete do, and what is sent when the name is left, are
// the app's, handed in.
import type React from 'react';
import type { ReactNode } from 'react';

import { FocusButton, FoldButton, UPWARDS } from './row-buttons';
import { ShownInput } from './shown-fields';
import { focusNameFieldOnDoubleClick, nameLeftIn } from './name-fields';

// The bar, dragged to reorder the increments; a double-click puts the pointer in its name.
export function IncrementLabelShown({ drag, children }: { drag: React.HTMLAttributes<HTMLDivElement>; children: ReactNode }) {
  return <div className="increment-label" onDoubleClick={focusNameFieldOnDoubleClick} {...drag}>{children}</div>;
}

// The bar's controls. name: the increment's; shown: what its name field shows; onNamed: the name, made one line, when
// the person presses Enter or leaves the field, never a name cleared to nothing.
export function IncrementControls({ name, shown, isFolded, onToggleFold, onFocus, onNamed, removal }: {
  name: string;
  shown: string;
  isFolded: boolean;
  onToggleFold: () => void;
  onFocus: () => void;
  onNamed: (name: string) => void;
  removal: ReactNode;
}) {
  return (<>
    <span className="drag-handle" aria-hidden="true">⠿</span>
    <FoldButton kind="increment" name={name} isFolded={isFolded} onToggle={onToggleFold} glyphs={UPWARDS} />
    <FocusButton name={name} onFocus={onFocus} />
    <ShownInput
      shown={shown}
      className="increment-name-input"
      size={Math.max(1, shown.length)}
      aria-label={`Increment name for ${name}`}
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.select(); }}
      onInput={(e) => { e.currentTarget.size = Math.max(1, e.currentTarget.value.length); }}
      onKeyDown={(e) => {
        if (e.key === 'Enter') { e.preventDefault(); nameLeftIn(e.currentTarget, shown, onNamed); }
        if (e.key === 'Escape') e.currentTarget.value = shown;
      }}
      onBlur={(e) => nameLeftIn(e.currentTarget, shown, onNamed)}
    />
    {removal}
  </>);
}
