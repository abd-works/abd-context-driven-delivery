/** @jsxRuntime automatic @jsxImportSource react */
import { EpicClientGenerated, type EpicData } from '@cdd/practices/stories/model/epic';
import { EpicViewGenerated } from '@cdd/practices/stories/model/epic-views';
import { ExampleClientGenerated, type ExampleData } from '@cdd/practices/stories/model/example';
import { ExampleViewGenerated } from '@cdd/practices/stories/model/example-views';
import { IncrementClientGenerated, type IncrementData } from '@cdd/practices/stories/model/increment';
import { IncrementViewGenerated } from '@cdd/practices/stories/model/increment-views';
import { ScenarioClientGenerated, type ScenarioData } from '@cdd/practices/stories/model/scenario';
import { ScenarioViewGenerated } from '@cdd/practices/stories/model/scenario-views';
import { StepClientGenerated, type StepData } from '@cdd/practices/stories/model/step';
import { StepViewGenerated } from '@cdd/practices/stories/model/step-views';
import { StoryClientGenerated, type StoryData } from '@cdd/practices/stories/model/story';
import { StoryViewGenerated } from '@cdd/practices/stories/model/story-views';
import { StoryMapClientGenerated, type StoryMapData } from '@cdd/practices/stories/model/story-map';
import { StoryMapViewGenerated } from '@cdd/practices/stories/model/story-map-views';
import type { ReactNode } from 'react';
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';
import type { NodeGraphViews } from '@graph-app/graph/node-graph-views';

// What the graph answers of any node is all the page knows of a Stories node before one of its operations answers. Its
// generated view reads the rest of the node's fields too, so the fields the answer does not hold are left out of it.
function known<Data>(node: NodeData): Data {
  return { ...node, file: node.file_named_by_tools, read_path: node.path } as Data;
}

// Draws nothing in place of each field named, whose value the page does not know, where an empty value would read as none.
function leftOut<Field extends string>(...fields: Field[]): Record<Field, () => null> {
  return Object.fromEntries(fields.map((field) => [field, () => null])) as Record<Field, () => null>;
}

type Drawn = () => ReactNode;

// Draws nothing in place of every operation but those named, which need no value typed. An operation that takes a value
// would show an empty box for one the page cannot read, and saving it empty could wipe out what the file holds. The page
// cannot read them until an operation answers a node's current values (card 8f6e2ceaf242). Remove is left out
// too: the ✕ on the node's tree entry removes it, and asks first, where this view's button would not.
function onlyWithoutValues<Operation extends string>(...kept: Operation[]): Partial<Record<Operation, Drawn>> {
  return new Proxy({}, { get: (_operations, name) => (kept.includes(name as Operation) ? undefined : () => null) });
}

// A node's view, then what it cannot show yet.
function saying(view: ReactNode): ReactNode {
  return (
    <>
      {view}
      <p className="node-editor-note">The node's other values, such as its description, cannot be shown or changed here yet.</p>
    </>
  );
}

// The Stories nodes as the Knowledge Graph Explorer draws and edits them: each node type's generated client, its
// generated whole view, the children the + on its entry offers, each added by the node's own Stories node tool through graph.batch, and the
// types it moves under when dropped on one, as its move_under tool takes it (an epic or a story under an epic or a
// sub-epic, a scenario under a story).
export function registerStoriesNodeViews(views: NodeGraphViews): NodeGraphViews {
  const epic = {
    tools: 'epic',
    client: EpicClientGenerated.named,
    whole: (api: CddApi, node: NodeData) => saying(<EpicViewGenerated client={new EpicClientGenerated(api, known<EpicData>(node))} fields={leftOut('descriptionText', 'epics', 'stories')} operations={onlyWithoutValues()} />),
    children: [
      { label: 'Sub-epic', tool: 'epic.new_epic' },
      { label: 'Story', tool: 'epic.new_story' },
    ],
    movesUnder: ['Epic', 'SubEpic'],
  };
  return views
    .register('StoryMap', {
      tools: 'story-map',
      client: (api, file) => StoryMapClientGenerated.named(api, file),
      whole: (api, node) => saying(<StoryMapViewGenerated client={new StoryMapClientGenerated(api, known<StoryMapData>(node))} fields={leftOut('descriptionText', 'formats', 'formatStates', 'refusal', 'textLeft', 'scenariosLeft', 'codeTaken', 'codeLeft')} operations={onlyWithoutValues('show', 'openInSession')} />),
      children: [
        { label: 'Epic', tool: 'story-map.new_epic', byFileAlone: true },
        { label: 'Increment', tool: 'story-map.new_increment', byFileAlone: true },
      ],
    })
    .register('Epic', epic)
    .register('SubEpic', epic)
    .register('Story', {
      tools: 'story',
      client: StoryClientGenerated.named,
      whole: (api, node) => saying(<StoryViewGenerated client={new StoryClientGenerated(api, known<StoryData>(node))} fields={leftOut('descriptionText', 'scenarios', 'storyType', 'actor', 'acceptanceTests', 'scenariosFiles')} operations={onlyWithoutValues('writeMissingScenarios')} />),
      children: [{ label: 'Scenario', tool: 'story.new_scenario' }],
      movesUnder: ['Epic', 'SubEpic'],
    })
    .register('Scenario', {
      tools: 'scenario',
      client: ScenarioClientGenerated.named,
      whole: (api, node) => saying(<ScenarioViewGenerated client={new ScenarioClientGenerated(api, known<ScenarioData>(node))} fields={leftOut('descriptionText', 'steps', 'examples')} operations={onlyWithoutValues('makeOutline', 'makePlain')} />),
      children: [],
      movesUnder: ['Story'],
    })
    .register('Step', {
      tools: 'step',
      client: StepClientGenerated.named,
      whole: (api, node) => saying(<StepViewGenerated client={new StepClientGenerated(api, known<StepData>(node))} fields={leftOut('descriptionText', 'text', 'ands', 'keyword')} operations={onlyWithoutValues()} />),
      children: [],
    })
    .register('Example', {
      tools: 'example',
      client: ExampleClientGenerated.named,
      whole: (api, node) => saying(<ExampleViewGenerated client={new ExampleClientGenerated(api, known<ExampleData>(node))} fields={leftOut('descriptionText', 'row', 'namedByItsPlace')} operations={onlyWithoutValues()} />),
      children: [],
    })
    .register('Increment', {
      tools: 'increment',
      client: IncrementClientGenerated.named,
      whole: (api, node) => saying(<IncrementViewGenerated client={new IncrementClientGenerated(api, known<IncrementData>(node))} fields={leftOut('descriptionText', 'stories')} operations={onlyWithoutValues()} />),
      children: [],
    });
}
