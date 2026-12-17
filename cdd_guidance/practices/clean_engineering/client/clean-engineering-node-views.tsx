/** @jsxRuntime automatic @jsxImportSource react */
import { ModuleClientGenerated } from '@cdd/practices/clean_engineering/model/module';
import { ModuleViewGenerated } from '@cdd/practices/clean_engineering/model/module-views';
import { OoadClassClientGenerated } from '@cdd/practices/clean_engineering/model/ooad-class';
import { OoadClassViewGenerated } from '@cdd/practices/clean_engineering/model/ooad-class-views';
import { PackageClientGenerated } from '@cdd/practices/clean_engineering/model/package';
import { PackageViewGenerated } from '@cdd/practices/clean_engineering/model/package-views';
import { offeredBeside, type ChildAdding, type NodeGraphViews } from '@graph-app/graph/node-graph-views';

// What a module or a package holds, each added by its own node tool: a class, a module, a package.
const FOLDER_CHILDREN = (tools: string): ChildAdding[] => [
  { label: 'Class', tool: `${tools}.new_class` },
  { label: 'Module', tool: `${tools}.new_module` },
  { label: 'Package', tool: `${tools}.new_package` },
];

// The Clean Engineering nodes as the Knowledge Graph Explorer draws and edits them: each node type's generated client,
// its generated whole view over the client named by the node's place, which reads the node (its show operation) before
// drawing it, and the children the + on its entry offers, each added by the node's own node tool through graph.batch. A
// class moves before another; a module or package moves under another parent by its path, which the tree does not send.
export function registerCleanEngineeringNodeViews(views: NodeGraphViews): NodeGraphViews {
  return views
    .register('Module', {
      tools: 'module',
      client: ModuleClientGenerated.named,
      whole: (api, node) => <ModuleViewGenerated client={ModuleClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveUnder', 'newClass', 'newModule', 'newPackage')} />,
      children: FOLDER_CHILDREN('module'),
    })
    .register('Package', {
      tools: 'package',
      client: PackageClientGenerated.named,
      whole: (api, node) => <PackageViewGenerated client={PackageClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveUnder', 'newClass', 'newModule', 'newPackage')} />,
      children: FOLDER_CHILDREN('package'),
    })
    .register('OoadClass', {
      tools: 'ooad-class',
      client: OoadClassClientGenerated.named,
      whole: (api, node) => <OoadClassViewGenerated client={OoadClassClientGenerated.named(api, node.file_named_by_tools, node.path)} operations={offeredBeside('rename', 'remove', 'moveBefore')} />,
      children: [],
    });
}
