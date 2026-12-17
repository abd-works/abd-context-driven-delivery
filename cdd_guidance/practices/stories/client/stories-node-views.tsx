/** @jsxRuntime automatic @jsxImportSource react */
import { EpicClientGenerated } from '@cdd/practices/stories/model/epic';
import { EpicViewGenerated } from '@cdd/practices/stories/model/epic-views';
import { ExampleClientGenerated } from '@cdd/practices/stories/model/example';
import { ExampleViewGenerated } from '@cdd/practices/stories/model/example-views';
import { IncrementClientGenerated } from '@cdd/practices/stories/model/increment';
import { IncrementViewGenerated } from '@cdd/practices/stories/model/increment-views';
import { ScenarioClientGenerated } from '@cdd/practices/stories/model/scenario';
import { ScenarioViewGenerated } from '@cdd/practices/stories/model/scenario-views';
import { StepClientGenerated } from '@cdd/practices/stories/model/step';
import { StepViewGenerated } from '@cdd/practices/stories/model/step-views';
import { StoryClientGenerated } from '@cdd/practices/stories/model/story';
import { StoryViewGenerated } from '@cdd/practices/stories/model/story-views';
import { StoryMapClientGenerated } from '@cdd/practices/stories/model/story-map';
import { StoryMapViewGenerated } from '@cdd/practices/stories/model/story-map-views';
import { ReadOnlyField } from '@cdd/cdd-views';
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';
import type { NodeGraphViews } from '@graph-app/graph/node-graph-views';

// A node's children, drawn by their names: the tree beside the Node Editor draws each child as an entry of its own.
const childrenNamed = (label: string, children: readonly { name: string }[]) => <ReadOnlyField label={label} value={children.map((child) => child.name)} />;

// Draws nothing in place of each operation a node's entry in the tree, or the Node Editor around the view, already offers:
// Rename in the Node Editor, the ✕ that removes a node and asks first, the drag that moves it, and Add Child To. Two
// controls for one operation soon disagree.
function offeredBeside<Operation extends string>(...operations: Operation[]): Partial<Record<Operation, () => null>> {
  return Object.fromEntries(operations.map((operation) => [operation, () => null])) as Partial<Record<Operation, () => null>>;
}

// The Stories nodes as the Knowledge Graph Explorer draws and edits them: each node type's generated client, its
// generated whole view over the client named by the node's place, which reads the node's own values (its show operation)
// before drawing them and again after an edit that answers the story map, the children the + on its entry offers, each
// added by the node's own Stories node tool through graph.batch, and the types it moves under when dropped on one, as
// its move_under tool takes it (an epic or a story under an epic or a sub-epic, a scenario under a story).
export function registerStoriesNodeViews(views: NodeGraphViews): NodeGraphViews {
  const epic = {
    tools: 'epic',
    client: EpicClientGenerated.named,
    whole: (api: CddApi, node: NodeData) => (
      <EpicViewGenerated
        client={EpicClientGenerated.named(api, node.file_named_by_tools, node.path)}
        fields={{ epics: (each) => childrenNamed('Sub-epics', each.epics), stories: (each) => childrenNamed('Stories', each.stories) }}
        operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder', 'newEpic', 'newStory')}
      />
    ),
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
      whole: (api, node) => (
        <StoryMapViewGenerated
          client={StoryMapClientGenerated.named(api, node.file_named_by_tools)}
          fields={{ epics: (map) => childrenNamed('Epics', map.epics), increments: (map) => childrenNamed('Increments', map.increments) }}
          operations={offeredBeside('rename', 'newEpic', 'newIncrement')}
        />
      ),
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
      whole: (api, node) => (
        <StoryViewGenerated
          client={StoryClientGenerated.named(api, node.file_named_by_tools, node.path)}
          fields={{ scenarios: (story) => childrenNamed('Scenarios', story.scenarios) }}
          operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder', 'newScenario')}
        />
      ),
      children: [{ label: 'Scenario', tool: 'story.new_scenario' }],
      movesUnder: ['Epic', 'SubEpic'],
    })
    .register('Scenario', {
      tools: 'scenario',
      client: ScenarioClientGenerated.named,
      whole: (api, node) => (
        <ScenarioViewGenerated
          client={ScenarioClientGenerated.named(api, node.file_named_by_tools, node.path)}
          fields={{ steps: (scenario) => childrenNamed('Steps', scenario.steps), examples: (scenario) => childrenNamed('Examples', scenario.examples) }}
          operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder')}
        />
      ),
      children: [],
      movesUnder: ['Story'],
    })
    .register('Step', {
      tools: 'step',
      client: StepClientGenerated.named,
      whole: (api, node) => (
        <StepViewGenerated
          client={StepClientGenerated.named(api, node.file_named_by_tools, node.path)}
          fields={{ ands: (step) => childrenNamed('And', step.ands) }}
          operations={offeredBeside('rename', 'remove', 'moveBefore')}
        />
      ),
      children: [],
    })
    .register('Example', {
      tools: 'example',
      client: ExampleClientGenerated.named,
      whole: (api, node) => <ExampleViewGenerated client={ExampleClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove')} />,
      children: [],
    })
    .register('Increment', {
      tools: 'increment',
      client: IncrementClientGenerated.named,
      whole: (api, node) => (
        <IncrementViewGenerated
          client={IncrementClientGenerated.named(api, node.file_named_by_tools, node.path)}
          fields={{ stories: (increment) => <ReadOnlyField label="Stories" value={increment.stories.map((story) => story.read_path)} /> }}
          operations={offeredBeside('rename', 'remove', 'moveBefore')}
        />
      ),
      children: [],
    });
}
