// The text fields the Story UI's cards, lanes and increments edit a node's words in, and when what a person left in one
// is an edit to send.
import { useCallback, useEffect, useRef } from 'react';

// Whether what a person left in a field is an edit to send: it differs from what the map holds and from what they typed
// there in an edit that was refused, which the field shows until it saves and only Retry sends again, so leaving a
// refused field untouched sends nothing. Escape in a field puts back what it showed (typed ?? held), the refused words
// included, since it takes back only what is being typed now.
export const isNewEntry = (entered: string, held: string, refused: string | undefined): boolean => entered !== held && entered !== refused;

// A field holds its words as its value, or, content-editable, as its text.
export type HoldsWords = HTMLInputElement | HTMLTextAreaElement | HTMLElement;
const wordsIn = (field: HoldsWords): string => ('value' in field ? field.value : field.textContent ?? '');
const putWords = (field: HoldsWords, words: string) => { if ('value' in field) field.value = words; else field.textContent = words; };

// A text field the browser keeps what is typed into, showing shown, and shown anew whenever shown changes unless the
// person is in it. A field keyed by what it shows was made anew at each change, the person's own entry drawn on the map
// included, so the field they had just entered words in lost its focus and caret (card 023f562ce304). A change of shown
// while the person is in the field is drawn as they leave it, when they left the words it showed untouched, before the
// page's handler of leaving it reads them (focusout, heard on the field before the page hears it), so it sends nothing
// and shows what the map holds now rather than what it held when they came in. A content-editable field is drawn first
// from shown, since it has no default value.
export function useShownIn(shown: string): (field: HoldsWords | null) => void {
  const held = useRef<HoldsWords | null>(null);
  const latest = useRef(shown);
  const drawn = useRef(shown);
  const draw = (field: HoldsWords) => { putWords(field, latest.current); drawn.current = latest.current; };
  useEffect(() => {
    latest.current = shown;
    const field = held.current;
    if (field && field !== document.activeElement && wordsIn(field) !== shown) draw(field);
  }, [shown]); // eslint-disable-line react-hooks/exhaustive-deps -- draw reads the refs only
  const drawnOnLeaving = useCallback((event: Event) => {
    const field = event.currentTarget as HoldsWords;
    if (wordsIn(field) === drawn.current && drawn.current !== latest.current) draw(field);
  }, []); // eslint-disable-line react-hooks/exhaustive-deps -- draw reads the refs only
  return useCallback((field: HoldsWords | null) => {
    held.current?.removeEventListener('focusout', drawnOnLeaving);
    if (field && !held.current && !('value' in field)) field.textContent = latest.current;
    field?.addEventListener('focusout', drawnOnLeaving);
    held.current = field;
  }, [drawnOnLeaving]);
}

type ShownFieldProps<Field> = { shown: string } & Omit<Field, 'defaultValue' | 'value' | 'ref'>;

export function ShownInput({ shown, ...props }: ShownFieldProps<React.InputHTMLAttributes<HTMLInputElement>>) {
  return <input ref={useShownIn(shown)} defaultValue={shown} {...props} />;
}

export function ShownTextArea({ shown, ...props }: ShownFieldProps<React.TextareaHTMLAttributes<HTMLTextAreaElement>>) {
  return <textarea ref={useShownIn(shown)} defaultValue={shown} {...props} />;
}
