// How the Story UI draws a scenario on an opened story, kept by hand in its presentation of Stories nodes: its header
// with its name and Delete, its steps with the And and But lines chained onto each, each dragged to reorder, and its
// examples. What a drop, an add, the name field and Delete send are the app's, handed in.
import type React from 'react';
import type { ReactNode } from 'react';

import { ShownInput } from './shown-fields';
import { nameLeftIn } from './name-fields';

// A step's line as the panel draws it: what drags it among its own, the line itself, and the lines chained onto it.
export interface StepRowShown {
  key: string;
  drag: React.HTMLAttributes<HTMLLIElement>;
  line: ReactNode;
  chained: readonly StepRowShown[];
}

function StepRow({ step }: { step: StepRowShown }) {
  return (
    <li className="step-row" {...step.drag}>
      <span className="drag-handle" aria-hidden="true">⠿</span>
      {step.line}
      {step.chained.length > 0 && (
        <ol className="step-list step-ands">
          {step.chained.map((chained) => <StepRow key={chained.key} step={chained} />)}
        </ol>
      )}
    </li>
  );
}

// header: the scenario's name and Delete; onAddStep: the Steps heading's +; examples: its table of examples.
export function ScenarioPanelShown({ header, onAddStep, steps, examples }: {
  header: ReactNode;
  onAddStep: () => void;
  steps: readonly StepRowShown[];
  examples: ReactNode;
}) {
  return (
    <div className="scenario-panel">
      <div className="scenario-header">
        <span className="drag-handle" aria-hidden="true">⠿</span>
        {header}
      </div>

      <div className="steps-section">
        <div className="section-heading indent">
          <span>Steps</span>
          <button className="node-btn plus-btn" title="Add Step" onClick={onAddStep}>+</button>
        </div>
        <ol className="step-list">
          {steps.map((step) => <StepRow key={step.key} step={step} />)}
        </ol>
      </div>

      {examples}
    </div>
  );
}

// A scenario's name, handed on on Enter or Tab or when the person leaves the field; a name cleared to nothing is not
// handed on and the field shows shown again.
export function ScenarioNameField({ shown, onNamed }: { shown: string; onNamed: (name: string) => void }) {
  return (
    <ShownInput
      shown={shown}
      className="scenario-name-input"
      placeholder="Scenario name…"
      onClick={(e) => e.stopPropagation()}
      onDoubleClick={(e) => { e.stopPropagation(); e.currentTarget.select(); }}
      onKeyDown={(e) => {
        if (e.key === 'Enter' || e.key === 'Tab') { e.preventDefault(); nameLeftIn(e.currentTarget, shown, onNamed); }
        if (e.key === 'Escape') e.currentTarget.value = shown;
      }}
      onBlur={(e) => nameLeftIn(e.currentTarget, shown, onNamed)}
    />
  );
}
