import { useLayoutEffect, useRef, useState, type FocusEvent, type KeyboardEvent } from 'react';

// The + on a tree entry: a plain plus sign that opens what can be added under its node, as buttons in a line to its
// right, and closes when the mouse or the focus leaves them. The line lies over the tree, so opening it moves no entry.
export function NodeAddView({ name, labels, onChoose }: { name: string; labels: string[]; onChoose: (label: string) => void }) {
  const [open, setOpen] = useState(false);
  const plus = useRef<HTMLButtonElement>(null);
  const choices = useRef<HTMLSpanElement>(null);
  // It grows to its own width, so the whole animation shows. In a narrow pane it would run past the pane's right edge, so
  // it is moved left by as much.
  useLayoutEffect(() => {
    if (!choices.current) return;
    choices.current.style.maxWidth = open ? `${choices.current.scrollWidth}px` : '';
    if (open) choices.current.style.marginLeft = `${-pastThePane(choices.current)}px`;
  }, [open]);
  const leave = (event: FocusEvent<HTMLSpanElement>) => {
    if (!event.currentTarget.contains(event.relatedTarget)) setOpen(false);
  };
  const press = (event: KeyboardEvent) => {
    if (event.key !== 'Escape' || !open) return;
    event.stopPropagation();
    setOpen(false);
    plus.current?.focus();
  };
  return (
    <span className={`node-add ${open ? 'is-open' : ''}`} onMouseLeave={() => setOpen(false)} onBlur={leave} onKeyDown={press}>
      <button ref={plus} type="button" className="node-edit" data-testid="node-add-child" title="Add" aria-label={`Add to ${name}`} aria-expanded={open} onClick={() => setOpen(!open)}>+</button>
      <span ref={choices} className="node-add-choices" role="group" aria-label={`What can be added to ${name}`} aria-hidden={!open}>
        {labels.map((label) => (
          <button key={label} type="button" tabIndex={open ? 0 : -1} aria-label={`Add ${label} to ${name}`} onClick={() => onChoose(label)}>{label}</button>
        ))}
      </span>
    </span>
  );
}

// How far the whole line of choices, open, reaches past the right edge of the pane that scrolls the tree.
function pastThePane(choices: HTMLElement): number {
  const pane = choices.closest('.panel');
  if (!pane) return 0;
  const right = pane.getBoundingClientRect().left + pane.clientLeft + pane.clientWidth;
  return Math.max(0, choices.getBoundingClientRect().left + choices.scrollWidth - right);
}
