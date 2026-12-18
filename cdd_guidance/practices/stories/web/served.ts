// What a server mounts to serve a Story UI page, kept by hand in the Stories web package: the generated routes of the
// story map's objects, the graph's batch route, which every add and its move into place is sent through, the formats
// chosen for a fidelity, FixSending, which shows an acceptance-test file in the chat bar's file viewer of the chat chosen
// for messages and tells that chat of the page's failures, and what the running calls report, which a long load or save
// shows. The page keeps no routes, no store and no domain of its own: every edit is a story map tool. Server side only:
// a browser imports the package's index.
import { cddProgressRoutes, type CddRoute } from '@cdd/cdd-shared'
import { graphPaths, graphRoutes } from '@cdd/harness/graph/graph'
import { fixSendingRoutes } from '@cdd/space/session/fix-sending'
import { fidelitySessionOutputRoutes } from '@cdd/space/session/practices/fidelity-session-output'
import { epicRoutes } from './generated/model/epic'
import { exampleRoutes } from './generated/model/example'
import { incrementRoutes } from './generated/model/increment'
import { scenarioRoutes } from './generated/model/scenario'
import { stepRoutes } from './generated/model/step'
import { storyRoutes } from './generated/model/story'
import { storyMapRoutes } from './generated/model/story-map'

// The one route of the graph a story map page calls: graph.batch.
const graphBatchRoutes = graphRoutes.filter(route => route.path === graphPaths.batch)

export const STORY_MAP_SERVED: CddRoute[] = [...graphBatchRoutes, ...storyMapRoutes, ...epicRoutes, ...storyRoutes, ...scenarioRoutes, ...stepRoutes, ...exampleRoutes, ...incrementRoutes, ...fidelitySessionOutputRoutes, ...fixSendingRoutes, ...cddProgressRoutes]
