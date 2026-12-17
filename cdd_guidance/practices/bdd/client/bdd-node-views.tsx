/** @jsxRuntime automatic @jsxImportSource react */
import { BddModelClientGenerated } from '@cdd/practices/bdd/model/spec';
import { BddModelViewGenerated } from '@cdd/practices/bdd/model/spec-views';
import { ContextClientGenerated } from '@cdd/practices/bdd/model/context';
import { ContextViewGenerated } from '@cdd/practices/bdd/model/context-views';
import { DescriptionClientGenerated } from '@cdd/practices/bdd/model/description';
import { DescriptionViewGenerated } from '@cdd/practices/bdd/model/description-views';
import { ObservationClientGenerated } from '@cdd/practices/bdd/model/observation';
import { ObservationViewGenerated } from '@cdd/practices/bdd/model/observation-views';
import { offeredBeside, type ChildAdding, type NodeGraphViews } from '@graph-app/graph/node-graph-views';

// What a describe or a context holds, each added by its own node tool: a nested context and an it should.
const BLOCK_CHILDREN = (tools: string): ChildAdding[] => [
  { label: 'Context', tool: `${tools}.new_context` },
  { label: 'Observation', tool: `${tools}.new_observation` },
];

// The BDD nodes as the Knowledge Graph Explorer draws and edits them: each node type's generated client, its generated
// whole view over the client named by the node's place, which reads the node (its show operation) before drawing it, and
// the children the + on its entry offers, each added by the node's own BDD node tool through graph.batch. A block moves
// before a sibling; none moves under another parent from the tree, since its move_under names the parent by its path.
export function registerBddNodeViews(views: NodeGraphViews): NodeGraphViews {
  return views
    .register('Spec', {
      tools: 'spec',
      client: BddModelClientGenerated.named,
      whole: (api, node) => <BddModelViewGenerated client={BddModelClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'newDescription')} />,
      children: [{ label: 'Description', tool: 'spec.new_description' }],
    })
    .register('Description', {
      tools: 'description',
      client: DescriptionClientGenerated.named,
      whole: (api, node) => <DescriptionViewGenerated client={DescriptionClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore', 'newContext', 'newObservation')} />,
      children: BLOCK_CHILDREN('description'),
    })
    .register('Context', {
      tools: 'context',
      client: ContextClientGenerated.named,
      whole: (api, node) => <ContextViewGenerated client={ContextClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder', 'newContext', 'newObservation')} />,
      children: BLOCK_CHILDREN('context'),
    })
    .register('Observation', {
      tools: 'observation',
      client: ObservationClientGenerated.named,
      whole: (api, node) => <ObservationViewGenerated client={ObservationClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder')} />,
      children: [],
    });
}
