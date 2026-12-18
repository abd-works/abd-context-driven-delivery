// The story map a page shows, kept by hand in the Stories sub-type (layer 5, logic-is-sub-typed-once): how a page reads
// its map, how its edits fail and are repeated, and how it is told the edits of its session's graph when no framing page
// hands them on. The page only says which file and where its failures go; the Story UI's presentation draws what this
// answers (web/story_ui/story-map-canvas.tsx).
import { useCallback, useEffect, useMemo, useRef, useSyncExternalStore } from 'react'

import type { FailureFixData } from '@cdd/cdd-page-failures'
import { GraphChangesFollowed, type GraphChangesJoined } from '@cdd/harness/graph/graph-changes-followed'
import { RefusedEntries } from '@cdd/harness/graph/node-view'
import { useRootEdits, type RootEditsRepeated } from '@cdd/harness/graph/root-edits'
import { useRootReading, type RootRead, type RootReadCalls } from '@cdd/harness/graph/root-reading'
import { FixSendingClientGenerated } from '@cdd/space/session/fix-sending'
import { SessionClientGenerated, type ChangedNodeData } from '@cdd/space/session/session'

import { StoryMapApi, isServerAway } from './story-map-api'
import { AddedButNotPlaced, StoryMapClient } from './story-map-client'

// Where a page's failures go: shown on the page and sent to the chat that opened it (the page's ChatToldFailures).
export interface PageFailures {
  readonly openedFrom: string
  readonly shown: string | null
  readonly fix: FailureFixData | null
  readonly isSentByHand: boolean
  readonly subscribe: (listener: () => void) => () => void
  readonly fail: (failure: string, context: string) => void
  readonly failWith: (failure: unknown, context: string) => void
  sendShownToChat(): Promise<void>
  dismiss(): void
}

// How the page is told the edits of its session's graph: the page framing it hands on its one following of the graph,
// as the Graph app does; a page opened alone follows the session of the map it shows itself (followedAlone).
export type ChangesFollowing = (api: StoryMapApi, session: string, failed: (reason: string, doing: string) => void) => GraphChangesJoined<ChangedNodeData>

// A page opened alone follows its session's graph itself, with one call held open.
export const followedAlone: ChangesFollowing = (api, session, failed) => new GraphChangesFollowed(() => SessionClientGenerated.named(api, session), failed, 'the Story UI')

// What a page's reads and edits share, made once for its failures (RootReadCalls), with what the person typed in every
// refused edit on the page's node views, let go together once the failure is dismissed.
interface StoryMapPageCalls extends RootReadCalls<StoryMapApi> {
  refusedEntries: RefusedEntries
}

// How the Story UI reads its map: the file its link names, else the story map of the session open in the project.
const STORY_MAP_READ: RootRead<StoryMapApi, StoryMapClient> = {
  read: (api, file) => (file ? new StoryMapClient(api, null, file).show() : StoryMapClient.inOpenSession(api)),
  what: 'the story map',
  page: 'the Story UI',
}

// How the Story UI's edits fail and are repeated: a node added whose move into place was refused is in the file, so its
// Retry repeats only the move; one refused only because the server was away is repeated once it answers.
const STORY_MAP_EDITS_REPEATED: RootEditsRepeated<StoryMapClient> = {
  page: 'the Story UI',
  repeatedAfter: (thrown, change) => (thrown instanceof AddedButNotPlaced ? thrown.placedAgain : change),
  isServerAway,
}

// The story map a page shows: the file its link names, else the story map of the session open in the project. Every
// failure, from a call, a read or an edit, goes through failures.fail: shown on the page and sent to the opening chat.
export function useStoryMapPage(file: string | null, failures: PageFailures, following: ChangesFollowing | null = null) {
  const failure = useSyncExternalStore(failures.subscribe, () => failures.shown)
  const fix = useSyncExternalStore(failures.subscribe, () => failures.fix)
  const editing = useRef(false)
  const refusal = useRef<string | null>(null)
  const serverAnswered = useRef<() => void>(() => {})
  const calls = useMemo<StoryMapPageCalls>(() => {
    const refused = (message: string, context: string) => {
      refusal.current = message
      failures.fail(message, context)
    }
    return { api: new StoryMapApi(refused), failures, editing, refusal, serverAnswered, refusedEntries: new RefusedEntries() }
  }, [failures])
  const { api } = calls
  const { root: client, failedRead, catchingUp, followed, readAgain } = useRootReading(file, calls, STORY_MAP_READ, following)
  const { edit, retryOf, repeatOnceServerAnswers } = useRootEdits(client, calls, STORY_MAP_EDITS_REPEATED)
  useEffect(() => { serverAnswered.current = repeatOnceServerAnswers ?? (() => {}) })
  // Every failure shown has a Retry: a refused edit saves again, a failed read reads again.
  const retry = retryOf(failure) ?? (failure !== null && failure === failedRead ? readAgain : null)

  // A story's acceptance-test file is read in the chat bar's file viewer of the chat chosen for messages, never here:
  // the chat takes it at its next check-in.
  const showInChat = useCallback((path: string) => {
    new FixSendingClientGenerated(api).showFile(path, failures.openedFrom)
      .catch((thrown: unknown) => failures.failWith(thrown, `Showing ${path} in the chat from the Story UI`))
  }, [api, failures])

  const sentToChat = useSyncExternalStore(failures.subscribe, () => failures.isSentByHand)
  // The page sends the failure it shows to the chat chosen for messages again from the failure band.
  const sendToChat = () => void failures.sendShownToChat()

  // What the person typed in a refused edit follows its node where an answer moves it, as the map's record of places names it.
  useEffect(() => (client ? calls.refusedEntries.namedBy(client.places) : undefined), [client, calls])
  // A failure dismissed lets go of what the person typed in an edit it refused: each field shows the map again.
  const dismissFailure = () => { failures.dismiss(); calls.refusedEntries.letGo() }
  return { client, failure, fix, edit, retry, sendToChat, sentToChat, showInChat, catchingUp, dismissFailure, refusedEntries: calls.refusedEntries, followed, failed: failures.fail }
}

export type StoryMapPage = ReturnType<typeof useStoryMapPage>
