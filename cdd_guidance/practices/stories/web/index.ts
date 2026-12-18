// The Stories web package as a page takes it (panel/apps/story_ui): what a page needs to open a story map, say its
// failures and be told its session's edits, kept by hand. A page imports from here and from its presentation
// (web/<app>/), never from the generated files or the shared base directly, so a change to either is made in one place.
export { chatOfPage, type CddApi } from '@cdd/cdd-shared'
export { ChatToldFailures, type FailureFixData } from '@cdd/cdd-page-failures'
export type { ChangesShown, ChangesSpan, GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed'
export type { ChangedNodeData } from '@cdd/space/session/session'
export { CALLED_AGAIN_UNTIL_DELIVERED, StoryMapApi } from './story-map-api'
export { followedAlone, type ChangesFollowing, type PageFailures } from './story-map-page'
export { PageFramingContext, ScenariosShownContext, type PageFraming } from './story-map-shown'
export { scenariosShownAmong } from './stories-on-the-map'
