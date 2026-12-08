import { fileURLToPath } from 'node:url'

import { cddProgressRoutes, type CddRoute } from '@cdd/cdd-shared'
import { chatRoutes } from '@cdd/harness/chat/chat'
import { epicRoutes } from '@cdd/practices/stories/model/epic'
import { exampleRoutes } from '@cdd/practices/stories/model/example'
import { incrementRoutes } from '@cdd/practices/stories/model/increment'
import { scenarioRoutes } from '@cdd/practices/stories/model/scenario'
import { stepRoutes } from '@cdd/practices/stories/model/step'
import { storyRoutes } from '@cdd/practices/stories/model/story'
import { storyMapRoutes as storyMapObjectRoutes } from '@cdd/practices/stories/model/story-map'
import { fidelitySessionOutputRoutes } from '@cdd/space/session/practices/fidelity-session-output'

// What a server mounts to serve the Story UI editor: the generated routes of the story map's objects, of the formats
// chosen for a fidelity, and of the chat the page was opened beside, which shows an acceptance-test file in its chat
// bar's file viewer, and what the running calls report, which a long load or save shows, under STORY_MAP_API; and the built page, under STORY_MAP_PAGE. The editor keeps no routes, no
// store and no domain of its own: every edit is a story map tool.
export const storyMapRoutes: CddRoute[] = [...storyMapObjectRoutes, ...epicRoutes, ...storyRoutes, ...scenarioRoutes, ...stepRoutes, ...exampleRoutes, ...incrementRoutes, ...fidelitySessionOutputRoutes, ...chatRoutes, ...cddProgressRoutes]

// The page `npm run build` writes, which the server serves as static files, answering index.html for every other path.
export const storyMapBuild = fileURLToPath(new URL('./dist', import.meta.url))
