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
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';
import type { NodeGraphViews } from '@graph-app/graph/node-graph-views';

// What the graph answers of any node is all the page knows of a Stories node before one of its operations answers. Its
// generated view reads the rest of the node's fields too, so the fields the answer does not hold are left out of it.
function known<Data>(node: NodeData): Data {
  return { ...node, file: node.source?.file ?? '', read_path: node.path } as Data;
}

// Draws nothing in place of each field named, whose value the page does not know, where an empty value would read as none.
function leftOut<Field extends string>(...fields: Field[]): Record<Field, () => null> {
  return Object.fromEntries(fields.map((field) => [field, () => null])) as Record<Field, () => null>;
}

// The Stories nodes as the Knowledge Graph Explorer draws and edits them: each node type's generated client, its
// generated whole view, and the children Add Child To offers, each added by the node's own Stories operation.
export function registerStoriesNodeViews(views: NodeGraphViews): NodeGraphViews {
  const epic = {
    client: EpicClientGenerated.named,
    whole: (api: CddApi, node: NodeData) => <EpicViewGenerated client={new EpicClientGenerated(api, known<EpicData>(node))} fields={leftOut('descriptionText', 'epics', 'stories')} />,
    children: [
      { label: 'Sub-epic', add: (client: EpicClientGenerated, name: string) => client.newEpic(name) },
      { label: 'Story', add: (client: EpicClientGenerated, name: string) => client.newStory(name) },
    ],
  };
  return views
    .register('StoryMap', {
      client: (api, file) => StoryMapClientGenerated.named(api, file),
      whole: (api, node) => <StoryMapViewGenerated client={new StoryMapClientGenerated(api, known<StoryMapData>(node))} fields={leftOut('descriptionText', 'formats', 'formatStates', 'refusal', 'textLeft', 'scenariosLeft', 'codeTaken', 'codeLeft')} />,
      children: [
        { label: 'Epic', add: (client, name) => client.newEpic(name) },
        { label: 'Increment', add: (client, name) => client.newIncrement(name) },
      ],
    })
    .register('Epic', epic)
    .register('SubEpic', epic)
    .register('Story', {
      client: StoryClientGenerated.named,
      whole: (api, node) => <StoryViewGenerated client={new StoryClientGenerated(api, known<StoryData>(node))} fields={leftOut('descriptionText', 'scenarios', 'storyType', 'actor', 'acceptanceTests', 'scenariosFiles')} />,
      children: [{ label: 'Scenario', add: (client, name) => client.newScenario(name) }],
    })
    .register('Scenario', {
      client: ScenarioClientGenerated.named,
      whole: (api, node) => <ScenarioViewGenerated client={new ScenarioClientGenerated(api, known<ScenarioData>(node))} fields={leftOut('descriptionText', 'steps', 'examples')} />,
      children: [],
    })
    .register('Step', {
      client: StepClientGenerated.named,
      whole: (api, node) => <StepViewGenerated client={new StepClientGenerated(api, known<StepData>(node))} fields={leftOut('descriptionText', 'text', 'ands', 'keyword')} />,
      children: [],
    })
    .register('Example', {
      client: ExampleClientGenerated.named,
      whole: (api, node) => <ExampleViewGenerated client={new ExampleClientGenerated(api, known<ExampleData>(node))} fields={leftOut('descriptionText', 'row', 'namedByItsPlace')} />,
      children: [],
    })
    .register('Increment', {
      client: IncrementClientGenerated.named,
      whole: (api, node) => <IncrementViewGenerated client={new IncrementClientGenerated(api, known<IncrementData>(node))} fields={leftOut('descriptionText', 'stories')} />,
      children: [],
    });
}
