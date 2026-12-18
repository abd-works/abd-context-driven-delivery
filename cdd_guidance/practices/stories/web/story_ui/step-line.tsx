// How the Story UI draws a step of a scenario, kept by hand in its presentation of Stories nodes: the keyword picked from
// a list, written as the step's line writes it (Then), the step's text in a field, and the step's Delete beside them.
// What is sent when a keyword is picked or the field is left is the app's, through the step's edits.
import type { ReactNode } from 'react';

import { ShownInput } from './shown-fields';

const writtenKeyword = (keyword: string): string => keyword[0]!.toUpperCase() + keyword.slice(1);

// keyword: the step's own; keywords: those its line may open with; shown: the text the field shows; onPicked: a keyword
// picked, as written; onLeft: the text in the field when the person leaves it or presses Enter or Tab; removal: its Delete.
export function StepLine({ keyword, keywords, shown, onPicked, onLeft, removal }: {
  keyword: string;
  keywords: readonly string[];
  shown: string;
  onPicked: (picked: string) => void;
  onLeft: (text: string) => void;
  removal: ReactNode;
}) {
  return (<>
    <span className="step-editor">
      <select className="step-type-select" aria-label="Step keyword" value={writtenKeyword(keyword)} onChange={(e) => onPicked(e.target.value)}>
        {keywords.map((each) => <option key={each} value={writtenKeyword(each)}>{each.toLowerCase()}</option>)}
      </select>
      <ShownInput
        shown={shown}
        className="step-text-input"
        onKeyDown={(e) => { if (e.key === 'Enter' || e.key === 'Tab') { e.preventDefault(); onLeft(e.currentTarget.value); } if (e.key === 'Escape') e.currentTarget.value = shown; }}
        onBlur={(e) => onLeft(e.currentTarget.value)}
      />
    </span>
    {removal}
  </>);
}
