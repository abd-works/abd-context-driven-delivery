// How the Story UI draws a scenario of an opened story and what is under it, kept by hand in its presentation of
// Stories nodes: its name and Delete, its steps and their keyword, text and Delete, and its examples' cells, each on
// the Stories practice's base node view, edited through the map the Stories sub-type lends it (useOnMap) and sent
// through the node's own generated edits (sentOn, removedOn, renamedOn, the base's).
import { useRef } from 'react';
import { StoriesNodeViewGenerated } from '@practices/stories/web/generated/stories-node-view';
import { ExampleEdits, type ExampleData } from '@practices/stories/web/generated/model/example';
import { ScenarioEdits, type ScenarioData } from '@practices/stories/web/generated/model/scenario';
import { StepEdits, type StepData } from '@practices/stories/web/generated/model/step';
import { isNewEntry, onRoot, removedOn, renamedOn, sentOn } from '@cdd/harness/graph/root-shown-whole';
import { reorderHandlers } from '@cdd/harness/graph/sibling-drag';
import { useOnMap, type Edit } from '@practices/stories/web/story-map-shown';
import { NEW_NAMES, newStep } from '@practices/stories/web/stories-on-the-map';

import { RemoveButton } from './node-buttons';
import { ScenarioNameField, ScenarioPanelShown, type StepRowShown } from './scenario-panel';
import { StepLine } from './step-line';
import { ExampleCellField, ExampleCellShown, ExampleTable } from './example-table';
import { exampleColumns } from './lanes';

// A scenario on an opened story, drawn by ScenarioPanelShown: a dragged step reorders the steps of its scenario, and an
// And or But line those chained onto its own step only, so each keeps a ref of its own.
export function ScenarioPanel({ scenario, edit }: { scenario: ScenarioData; edit: Edit }) {
  const map = useOnMap();
  const stepDragRef = useRef<string | null>(null);
  const andDragRef = useRef<string | null>(null);
  const rowOf = (step: StepData, among: StepData[], dragRef: { current: string | null }, chained: boolean): StepRowShown => ({
    key: step.read_path,
    drag: reorderHandlers(dragRef, step.read_path, () => among.map((s) => s.read_path), (ids) => edit(() => map.reorder(among, ids))),
    line: <StepEditor step={step} chained={chained} />,
    chained: chained ? [] : step.ands.map((and) => rowOf(and, step.ands, andDragRef, true)),
  });
  return (
    <ScenarioPanelShown
      header={<ScenarioHeaderControls scenario={scenario} />}
      onAddStep={() => edit(() => map.added({ ...newStep(scenario, 'given'), name: NEW_NAMES.step }))}
      steps={scenario.steps.map((step) => rowOf(step, scenario.steps, stepDragRef, false))}
      examples={<ExampleTableView scenario={scenario} />}
    />
  );
}

// A scenario's name, drawn by ScenarioNameField, sent through its rename when it is new, and its Delete.
function ScenarioHeaderControls({ scenario }: { scenario: ScenarioData }) {
  const map = useOnMap();
  return (
    <StoriesNodeViewGenerated node={onRoot(map, scenario)} kind="scenario">{(edited) => (<>
      <ScenarioNameField shown={edited.refused('name') ?? scenario.name} onNamed={renamedOn(edited, map, scenario, ScenarioEdits)} />
      <RemoveButton title="Delete Scenario" node={scenario} onRemove={removedOn(edited, map, scenario, ScenarioEdits)} />
    </>)}</StoriesNodeViewGenerated>
  );
}

// A step, drawn by StepLine: a keyword is saved through the step's edit_keyword as soon as it is picked, the text
// through its rename when the field is left or Enter pressed. chained: an And or But line chained onto a step, rather
// than a step of its scenario.
function StepEditor({ step }: { step: StepData; chained: boolean }) {
  const map = useOnMap();
  return (
    <StoriesNodeViewGenerated node={onRoot(map, step)} kind="step">{(edited) => {
      const typed = edited.refused('text');
      const left = (text: string) => {
        if (isNewEntry(text, step.text, typed)) sentOn(edited, map, step, { field: 'text', value: text }, StepEdits, (edits) => edits.rename(text));
      };
      const picked = (picked: string) => {
        if (picked.toLowerCase() !== step.keyword.toLowerCase()) sentOn(edited, map, step, { field: 'keyword', value: picked }, StepEdits, (edits) => edits.editKeyword(picked));
      };
      return (
        <StepLine
          keyword={step.keyword}
          keywords={step.keywords_allowed}
          shown={typed ?? step.text}
          onPicked={picked}
          onLeft={left}
          removal={<RemoveButton title="Delete Step" node={step} onRemove={removedOn(edited, map, step, StepEdits)} />}
        />
      );
    }}</StoriesNodeViewGenerated>
  );
}

// A scenario's examples as the story model holds them: a row per example. Each cell its row has is edited through that
// example's edit_field when it changes and the person leaves it or presses Enter; a column only other rows have stays
// empty and read only.
function ExampleTableView({ scenario }: { scenario: ScenarioData }) {
  const map = useOnMap();
  const cell = (example: ExampleData, column: string) => {
    if (!(column in example.row)) return null;
    const label = `${column} of ${example.name}`;
    const value = example.row[column]!;
    if (example.read_only_cells.includes(column)) return <ExampleCellShown label={label} value={value} />;
    return (
      <StoriesNodeViewGenerated node={onRoot(map, example)} kind="example">{(edited) => {
        const shown = edited.refused(column) ?? value;
        const left = (text: string) => { if (isNewEntry(text, value, shown)) sentOn(edited, map, example, { operation: 'editField', values: { field: column, text } }, ExampleEdits, (edits) => edits.editField(column, text)); };
        return <ExampleCellField label={label} shown={shown} onLeft={left} />;
      }}</StoriesNodeViewGenerated>
    );
  };
  const removal = (example: ExampleData) => (
    <StoriesNodeViewGenerated node={onRoot(map, example)} kind="example">{(edited) => <RemoveButton title="Delete Example" node={example} onRemove={removedOn(edited, map, example, ExampleEdits)} />}</StoriesNodeViewGenerated>
  );
  return <ExampleTable columns={exampleColumns(scenario)} examples={scenario.examples} cell={cell} removal={removal} />;
}
