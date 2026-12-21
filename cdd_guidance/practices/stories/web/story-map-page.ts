// The story map a page shows, kept by hand in the Stories sub-type (layer 5, logic-is-sub-typed-once): how a page reads
// its map and how its edits fail and are repeated. The page only says which file and where its failures go; the Story UI's presentation draws what this
// answers (web/story_ui/story-map-canvas.tsx).
import { useCallback, useMemo } from 'react'

import type { GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed'
import { RefusedEntries } from '@cdd/harness/graph/node-view'
import { useRootPage, type RootEditsRepeated, type RootPageCalls } from '@cdd/harness/graph/root-edits'
import type { RootRead, RootReadFailures } from '@cdd/harness/graph/root-reading'
import { FixSendingClientGenerated } from '../../../../space/session/web/generated/fix-sending'
import type { ChangedNodeData } from '../../../../space/session/web/generated/session'

import { StoryMapApi, isServerAway } from './story-map-api'
import { AddedButNotPlaced, StoryMapClient } from './story-map-client'

// Where a page's failures go, as every root's page says them (the base's RootReadFailures): the Story UI, a pane of the
// guidance page, hands each to that page's error icon; with the chat that opened the page, empty for none.
export interface PageFailures extends RootReadFailures {
  readonly openedFrom: string
}

// How the page is told the edits of its session's graph: the guidance page framing it hands on its one following of the
// graph, as the Graph app does.
export type ChangesFollowing = (api: StoryMapApi, session: string, failed: (reason: string, doing: string) => void) => GraphChangesJoined<ChangedNodeData>

// How the Story UI reads its map: the file its link names, else the story map of the session open in the project.
const STORY_MAP_READ: RootRead<StoryMapApi, StoryMapClient> = {
  read: (api, file) => (file ? StoryMapClient.ofFile(api, file) : StoryMapClient.inOpenSession(api)),
  what: 'the story map',
  page: 'the Story UI',
}

// How the Story UI's edits fail and are repeated: one refused only because the server was away is repeated once it
// answers, and of a node added whose move into place was refused, which is in the file, only the move is repeated.
const STORY_MAP_EDITS_REPEATED: RootEditsRepeated<StoryMapClient> = {
  page: 'the Story UI',
  repeatedAfter: (thrown, change) => (thrown instanceof AddedButNotPlaced ? thrown.placedAgain : change),
  isServerAway,
}

// The story map a page shows: the file its link names, else the story map of the session open in the project. Every
// failure, from a call, a read or an edit, goes through failures.fail.
export function useStoryMapPage(file: string | null, failures: PageFailures, following: ChangesFollowing | null = null) {
  const calls = useMemo<RootPageCalls<StoryMapApi>>(() => {
    const refusal: { current: string | null } = { current: null }
    const refused = (message: string, context: string) => {
      refusal.current = message
      failures.fail(message, context)
    }
    return { api: new StoryMapApi(refused), failures, editing: { current: false }, refusal, serverAnswered: { current: () => {} }, refusedEntries: new RefusedEntries() }
  }, [failures])
  const { api } = calls
  const { root: client, ...page } = useRootPage(file, calls, STORY_MAP_READ, STORY_MAP_EDITS_REPEATED, following)

  // A story's acceptance-test file is read in the chat bar's file viewer of the chat chosen for messages, never here:
  // the chat takes it at its next check-in.
  const showInChat = useCallback((path: string) => {
    new FixSendingClientGenerated(api).showFile(path, failures.openedFrom)
      .catch((thrown: unknown) => failures.failWith(thrown, `Showing ${path} in the chat from the Story UI`))
  }, [api, failures])
  return { client, ...page, showInChat, failed: failures.fail }
}

export type StoryMapPage = ReturnType<typeof useStoryMapPage>
