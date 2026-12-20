// What a server mounts to serve the Stories practice, kept by hand in the Stories web package: the routes of every node
// class of the practice, which the installer lists (STORIES_NODE_ROUTES); and for a Story UI page, those routes with the
// graph's batch route, which every add and its move into place is sent through, the formats chosen for a fidelity,
// FixSending, which shows an acceptance-test file in the chat bar's file viewer of the chat chosen for messages, and
// what the running calls report, which a long load or save shows. The page keeps no routes, no store and no domain of
// its own: every edit is a story map tool. Server side only: a browser imports the package's index.
import { cddProgressRoutes, type CddRoute } from '@cdd/cdd-shared'
import { graphPaths, graphRoutes } from '../../../../harness/graph/web/generated/graph'
import { fixSendingRoutes } from '../../../../space/session/web/generated/fix-sending'
import { fidelityRoutes } from '../../../../harness/guidance/web/generated/fidelity'

import { STORIES_NODE_ROUTES } from './generated/stories-node-routes'

export { STORIES_NODE_ROUTES }

// The one route of the graph a story map page calls: graph.batch.
const graphBatchRoutes = graphRoutes.filter(route => route.path === graphPaths.batch)

export const STORY_MAP_SERVED: CddRoute[] = [...graphBatchRoutes, ...STORIES_NODE_ROUTES, ...fidelityRoutes, ...fixSendingRoutes, ...cddProgressRoutes]
