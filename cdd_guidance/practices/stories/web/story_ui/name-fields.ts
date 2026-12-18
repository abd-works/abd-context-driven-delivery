// How the Story UI's name fields take the pointer and read what was typed, kept by hand in its presentation of Stories
// nodes. What is sent once a name is read is the app's.
import type React from 'react';

/** Inline-edit name fields cover nearly the whole surface of a draggable card/lane
 *  (Epic, SubEpic, Story, Increment). A mousedown inside a text input starts caret
 *  placement / text selection, which suppresses the draggable ancestor's HTML5 drag —
 *  so the card looks undraggable everywhere except its tiny ⠿ handle. The fields are
 *  therefore pointer-transparent until focused (see .node-label / .story-name-input /
 *  .increment-name-input in workspace.css); this hands the pointer back on double-click
 *  so the whole card stays a drag source while the name is still editable in place. */
export function focusNameFieldOnDoubleClick(doubleClick: React.MouseEvent<Element>) {
  const field = doubleClick.currentTarget.querySelector<HTMLElement>('.node-label, .story-name-input, .increment-name-input');
  if (!field) return;
  field.focus();
  selectWholeName(field);
}

/** An epic's and a sub-epic's name is a text area and an increment's an input, each of which selects its own text; a
 *  story's name is a content-editable div, which has no select(), so its text is selected through the document's
 *  selection. A document selection put inside a text area leaves it focused but deaf to the keys typed into it. */
export function selectWholeName(field: HTMLElement) {
  if (field instanceof HTMLInputElement || field instanceof HTMLTextAreaElement) {
    field.select();
    return;
  }
  const whole = document.createRange();
  whole.selectNodeContents(field);
  window.getSelection()?.removeAllRanges();
  window.getSelection()?.addRange(whole);
}

// A name typed into a lane's or an increment's field, made one line. Every node on the map has a name, so a name
// cleared to nothing is not handed on and the field shows again what it showed (shown), as Escape puts back, rather
// than a nameless node the map file does not have.
export function nameLeftIn(field: HTMLInputElement | HTMLTextAreaElement, shown: string, onNamed: (name: string) => void): void {
  const name = field.value.replace(/\s*\n\s*/g, ' ').trim();
  if (!name) { field.value = shown; return; }
  onNamed(name);
}
