/** @jsxRuntime automatic @jsxImportSource react */
import { ContentTypeClientGenerated } from '@cdd/practices/ux/model/content-type';
import { ContentTypeViewGenerated } from '@cdd/practices/ux/model/content-type-views';
import { ControlClientGenerated } from '@cdd/practices/ux/model/control';
import { ControlViewGenerated } from '@cdd/practices/ux/model/control-views';
import { InteractionClientGenerated } from '@cdd/practices/ux/model/interaction';
import { InteractionViewGenerated } from '@cdd/practices/ux/model/interaction-views';
import { NavComponentClientGenerated } from '@cdd/practices/ux/model/nav-component';
import { NavComponentViewGenerated } from '@cdd/practices/ux/model/nav-component-views';
import { RegionClientGenerated } from '@cdd/practices/ux/model/region';
import { RegionViewGenerated } from '@cdd/practices/ux/model/region-views';
import { ScreenClientGenerated } from '@cdd/practices/ux/model/screen';
import { ScreenViewGenerated } from '@cdd/practices/ux/model/screen-views';
import { TransitionClientGenerated } from '@cdd/practices/ux/model/transition';
import { TransitionViewGenerated } from '@cdd/practices/ux/model/transition-views';
import { UxContextClientGenerated } from '@cdd/practices/ux/model/ux-context';
import { UxContextViewGenerated } from '@cdd/practices/ux/model/ux-context-views';
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';
import { offeredBeside, type ChildAdding, type NodeGraphViews } from '@graph-app/graph/node-graph-views';

// The UX nodes as the Knowledge Graph Explorer draws and edits them: each node type's generated client, its generated
// whole view over the client named by the node's place, which reads the node (its show operation) before drawing it, and
// the children the + on its entry offers, each added by the node's own UX node tool through graph.batch. A UX node moves
// before a sibling; none moves under another parent from the tree, since its move_under names the parent by its path.
export function registerUxNodeViews(views: NodeGraphViews): NodeGraphViews {
  const control = {
    tools: 'control',
    client: ControlClientGenerated.named,
    whole: (api: CddApi, node: NodeData) => (
      <ControlViewGenerated client={ControlClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder')} />
    ),
    children: [] as ChildAdding[],
  };
  return views
    .register('Screen', {
      tools: 'screen',
      client: ScreenClientGenerated.named,
      whole: (api, node) => <ScreenViewGenerated client={ScreenClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore', 'newRegion')} />,
      children: [{ label: 'Region', tool: 'screen.new_region' }],
    })
    .register('Region', {
      tools: 'region',
      client: RegionClientGenerated.named,
      whole: (api, node) => <RegionViewGenerated client={RegionClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder', 'newControl')} />,
      children: [{ label: 'Control', tool: 'region.new_control' }],
    })
    .register('Control', control)
    .register('StoryDemoControl', control)
    .register('Interaction', {
      tools: 'interaction',
      client: InteractionClientGenerated.named,
      whole: (api, node) => <InteractionViewGenerated client={InteractionClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder')} />,
      children: [],
    })
    .register('Transition', {
      tools: 'transition',
      client: TransitionClientGenerated.named,
      whole: (api, node) => <TransitionViewGenerated client={TransitionClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore')} />,
      children: [],
    })
    .register('ContentType', {
      tools: 'content-type',
      client: ContentTypeClientGenerated.named,
      whole: (api, node) => <ContentTypeViewGenerated client={ContentTypeClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore')} />,
      children: [],
    })
    .register('NavComponent', {
      tools: 'nav-component',
      client: NavComponentClientGenerated.named,
      whole: (api, node) => <NavComponentViewGenerated client={NavComponentClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore')} />,
      children: [],
    })
    .register('UxContext', {
      tools: 'ux-context',
      client: UxContextClientGenerated.named,
      whole: (api, node) => <UxContextViewGenerated client={UxContextClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove')} />,
      children: [],
    });
}
