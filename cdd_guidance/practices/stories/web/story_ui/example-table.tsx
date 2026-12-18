// How the Story UI draws a scenario's examples, kept by hand in its presentation of Stories nodes: one table, a column for
// every field any example has and a row per example, with each row's Delete last. Which cell may be changed, and what
// a changed cell sends, is the app's.
import type { ReactNode } from 'react';
import type { ExampleData } from '@practices/stories/web/generated/model/example';

import { ShownInput } from './shown-fields';

// columns: the table's columns; cell: what one example shows under one column; removal: one example's Delete.
export function ExampleTable({ columns, examples, cell, removal }: {
  columns: readonly string[];
  examples: readonly ExampleData[];
  cell: (example: ExampleData, column: string) => ReactNode;
  removal: (example: ExampleData) => ReactNode;
}) {
  if (!examples.length) return null;
  return (
    <div className="examples-section">
      <div className="section-heading indent"><span>Examples</span></div>
      <div className="example-block">
      <table>
        <thead>
          <tr>{columns.map((column) => <th key={column}>{column}</th>)}<th aria-label="Remove" /></tr>
        </thead>
        <tbody>
          {examples.map((example) => (
            <tr key={example.read_path}>
              {columns.map((column) => <td key={column}>{cell(example, column)}</td>)}
              <td>{removal(example)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      </div>
    </div>
  );
}

// A cell of an example's row that is not changed here, such as the name of a row its table names by its place.
export function ExampleCellShown({ label, value }: { label: string; value: string | undefined }) {
  return <span className="example-cell-read-only" aria-label={label}>{value}</span>;
}

// A cell of an example's row in a field, showing shown, what the person typed in an edit that was refused, else what the
// row holds; onLeft has what the field holds when the person leaves it or presses Enter.
export function ExampleCellField({ label, shown, onLeft }: { label: string; shown: string; onLeft: (text: string) => void }) {
  return (
    <ShownInput
      shown={shown}
      className="example-cell-input"
      aria-label={label}
      onClick={(e) => e.stopPropagation()}
      onKeyDown={(e) => { if (e.key === 'Enter') { e.preventDefault(); onLeft(e.currentTarget.value); } if (e.key === 'Escape') e.currentTarget.value = shown; }}
      onBlur={(e) => onLeft(e.currentTarget.value)}
    />
  );
}
