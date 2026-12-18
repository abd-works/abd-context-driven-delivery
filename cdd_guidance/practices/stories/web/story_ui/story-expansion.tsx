// How the Story UI draws an opened story, kept by hand in its presentation of Stories nodes: its description, its
// acceptance tests, then, while scenarios show, the Scenarios heading with its add and each scenario on a row dragged to
// reorder. Which scenarios a story holds, where an add puts a new one and what a drop sends are the app's, handed in.
import type React from 'react';
import type { ReactNode } from 'react';

// One scenario's row: key, its file and path; drag, what makes the row draggable; panel, the scenario drawn.
export type ScenarioRowShown = { key: string; drag: React.HTMLAttributes<HTMLDivElement>; panel: ReactNode };

export function StoryExpansionShown({ description, acceptanceTests, scenariosShown, onAddScenario, scenarios }: {
  description: ReactNode;
  acceptanceTests: ReactNode;
  scenariosShown: boolean;
  onAddScenario: () => void;
  scenarios: readonly ScenarioRowShown[];
}) {
  return (
    <div className="story-expansion-panel">
      {description}
      {acceptanceTests}
      {scenariosShown && <div className="section-heading">
        <span>Scenarios</span>
        <button className="node-btn plus-btn" title="Add Scenario" onClick={onAddScenario}>+</button>
      </div>}
      {scenariosShown && scenarios.map(({ key, drag, panel }) => (
        <div key={key} className="scenario-row-drag" {...drag}>{panel}</div>
      ))}
    </div>
  );
}
