// The Stories web package as a page takes it (panel/apps/story_ui): what a page needs to open a story map, say its
// failures and be told its session's edits, kept by hand. A page imports from here and from its presentation
// (web/<app>/), never from the generated files or the shared base directly, so a change to either is made in one place.
export { chatOfPage, type CddApi } from '@cdd/cdd-shared'
export { reasonOf } from '@cdd/cdd-page-failures'
export type { ChangesShown, ChangesSpan, GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed'
export type { ChangedNodeData } from '../../../../space/session/web/generated/session'
export { StoryMapApi } from './story-map-api'
export { type ChangesFollowing, type PageFailures } from './story-map-page'
export { PageFramingContext, ScenariosShownContext, type PageFraming } from './story-map-shown'
export { FRAMED_CHOSEN, FRAMED_DISMISSED, FRAMED_FAILURE, FRAMED_FILES_CHANGED, FRAMED_GRAPH_CHANGES, FRAMED_LOOK, FRAMED_OPENED, FRAMED_READY, FRAMED_SAID, FRAMED_SCENARIOS_SHOWN, FRAMED_SHOWN_WHOLE, MapFramed, type FramedLook, type FramedMessage, type FramedNode } from './map-framed'
