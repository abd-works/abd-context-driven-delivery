import { fileURLToPath } from 'node:url'

import { STORY_MAP_SERVED } from '@practices/stories/web/served'

// What a server mounts to serve the Story UI editor under STORY_MAP_API (the Stories web package's STORY_MAP_SERVED),
// and the built page, under STORY_MAP_PAGE.
export const storyMapRoutes = STORY_MAP_SERVED

// The page `npm run build` writes, which the server serves as static files, answering index.html for every other path.
export const storyMapBuild = fileURLToPath(new URL('./dist', import.meta.url))
