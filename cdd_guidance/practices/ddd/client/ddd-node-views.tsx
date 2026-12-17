/** @jsxRuntime automatic @jsxImportSource react */
import { AggregateClientGenerated } from '@cdd/practices/ddd/model/aggregate';
import { AggregateViewGenerated } from '@cdd/practices/ddd/model/aggregate-views';
import { BoundedContextClientGenerated } from '@cdd/practices/ddd/model/bounded-context';
import { BoundedContextViewGenerated } from '@cdd/practices/ddd/model/bounded-context-views';
import { DomainClassClientGenerated } from '@cdd/practices/ddd/model/domain-class';
import { DomainClassViewGenerated } from '@cdd/practices/ddd/model/domain-class-views';
import { DomainEventClientGenerated } from '@cdd/practices/ddd/model/domain-event';
import { DomainEventViewGenerated } from '@cdd/practices/ddd/model/domain-event-views';
import type { CddApi } from '@cdd/cdd-shared';
import type { NodeData } from '@cdd/harness/graph/graph';
import { offeredBeside, type ChildAdding, type NodeGraphViews } from '@graph-app/graph/node-graph-views';

// Every building block of an aggregate is a domain class, edited through domain-class's tools whatever its stereotype.
const DOMAIN_CLASS_TYPES = ['EntityRoot', 'Entity', 'ValueObject', 'Repository', 'DomainService', 'Factory', 'Specification'];

// The DDD nodes as the Knowledge Graph Explorer draws and edits them: each node type's generated client, its generated
// whole view over the client named by the node's place, which reads the node (its show operation) before drawing it, and
// the children the + on its entry offers, each added by the node's own DDD node tool through graph.batch. None moves
// under another parent from the tree, since each DDD move_under names the parent by its path.
export function registerDddNodeViews(views: NodeGraphViews): NodeGraphViews {
  const domainClass = {
    tools: 'domain-class',
    client: DomainClassClientGenerated.named,
    whole: (api: CddApi, node: NodeData) => (
      <DomainClassViewGenerated client={DomainClassClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder')} />
    ),
    children: [] as ChildAdding[],
  };
  const registered = views
    .register('BoundedContext', {
      tools: 'bounded-context',
      client: BoundedContextClientGenerated.named,
      whole: (api, node) => (
        <BoundedContextViewGenerated client={BoundedContextClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveUnder', 'newAggregate', 'newBoundedContext')} />
      ),
      children: [
        { label: 'Aggregate', tool: 'bounded-context.new_aggregate' },
        { label: 'Bounded context', tool: 'bounded-context.new_bounded_context' },
      ],
    })
    .register('Aggregate', {
      tools: 'aggregate',
      client: AggregateClientGenerated.named,
      whole: (api, node) => (
        <AggregateViewGenerated
          client={AggregateClientGenerated.named(api, node.file_named_by_tools, node.path)}
          operations={offeredBeside('rename', 'remove', 'moveBefore', 'moveUnder', 'newEntity', 'newValueObject', 'newRepository', 'newDomainEvent')}
        />
      ),
      children: [
        { label: 'Entity', tool: 'aggregate.new_entity' },
        { label: 'Value object', tool: 'aggregate.new_value_object' },
        { label: 'Repository', tool: 'aggregate.new_repository' },
        { label: 'Domain event', tool: 'aggregate.new_domain_event' },
      ],
    })
    .register('DomainEvent', {
      tools: 'domain-event',
      client: DomainEventClientGenerated.named,
      whole: (api, node) => <DomainEventViewGenerated client={DomainEventClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveUnder')} />,
      children: [],
    });
  return DOMAIN_CLASS_TYPES.reduce((each, nodeType) => each.register(nodeType, domainClass), registered);
}
