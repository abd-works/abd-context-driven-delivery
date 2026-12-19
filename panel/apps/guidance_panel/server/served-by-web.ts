import type { ProxyOptions } from 'vite'
import { STORY_MAP_PAGE } from '../../story_ui/story-map-page'
import { API_ROOT, PAGE_FILES, STORY_DEMO_ROOT } from '../shared/files/files-paths'

// What the page's Vite server passes on to the web server on port: the calls the page makes, with the socket it holds
// its calls that wait for news on (HeldCallsChannel, under /api), and the files an HTML page shown in the Content Viewer
// names, which its frame asks of the page's own address, and the Story UI pane's page.
export const servedByWeb = (port: number): Record<string, ProxyOptions> =>
  Object.fromEntries([API_ROOT, PAGE_FILES, STORY_DEMO_ROOT, STORY_MAP_PAGE].map(root => [root, { target: `http://localhost:${port}`, ws: root === API_ROOT }]))
