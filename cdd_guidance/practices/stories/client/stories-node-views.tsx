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
import type { NodeGraphViews } from '@graph-app/graph/node-graph-views';

// The Stories nodes as the Knowledge Graph Explorer draws and edits them: each node type's generated client, its
// generated whole view, and the children Add Child To offers, each added by the node's own Stories operation.
export function registerStoriesNodeViews(views: NodeGraphViews): NodeGraphViews {
  const epic = {
    client: EpicClientGenerated.named,
    whole: (client: EpicClientGenerated) => <EpicViewGenerated client={client} />,
    children: [
      { label: 'Sub-epic', add: (client: EpicClientGenerated, name: string) => client.newEpic(name) },
      { label: 'Story', add: (client: EpicClientGenerated, name: string) => client.newStory(name) },
    ],
  };
  return views
    .register('StoryMap', {
      client: (api, file) => StoryMapClientGenerated.named(api, file),
      whole: (client: StoryMapClientGenerated) => <StoryMapViewGenerated client={client} />,
      children: [
        { label: 'Epic', add: (client, name) => client.newEpic(name) },
        { label: 'Increment', add: (client, name) => client.newIncrement(name) },
      ],
    })
    .register('Epic', epic)
    .register('SubEpic', epic)
    .register('Story', {
      client: StoryClientGenerated.named,
      whole: (client: StoryClientGenerated) => <StoryViewGenerated client={client} />,
      children: [{ label: 'Scenario', add: (client, name) => client.newScenario(name) }],
    })
    .register('Scenario', {
      client: ScenarioClientGenerated.named,
      whole: (client: ScenarioClientGenerated) => <ScenarioViewGenerated client={client} />,
      children: [],
    })
    .register('Step', {
      client: StepClientGenerated.named,
      whole: (client: StepClientGenerated) => <StepViewGenerated client={client} />,
      children: [],
    })
    .register('Example', {
      client: ExampleClientGenerated.named,
      whole: (client: ExampleClientGenerated) => <ExampleViewGenerated client={client} />,
      children: [],
    })
    .register('Increment', {
      client: IncrementClientGenerated.named,
      whole: (client: IncrementClientGenerated) => <IncrementViewGenerated client={client} />,
      children: [],
    });
}
