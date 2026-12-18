import { STORY_MAP_PAGE } from '../../../../cdd_guidance/practices/stories/client/story_editor/story-map-page'
import { API_ROOT, PAGE_FILES, STORY_DEMO_ROOT } from '../shared/files/files-paths'

// What the page's Vite server passes on to the web server on port: the calls the page makes, and the files an HTML page
// shown in the Content Viewer names, which its frame asks of the page's own address, and the Story UI pane's page.
export const servedByWeb = (port: number): Record<string, string> =>
  Object.fromEntries([API_ROOT, PAGE_FILES, STORY_DEMO_ROOT, STORY_MAP_PAGE].map(root => [root, `http://localhost:${port}`]))
