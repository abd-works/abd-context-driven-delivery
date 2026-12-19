import { reasonOf, type MapFramed, type PageFailures } from '@practices/stories/web'

// What failed on the Story UI page, which is only ever a pane of the guidance page: each failure goes to that page's
// error icon, where every pane's failures are listed and Fix sends one to the chat (the person, 2026-12-17: "why are
// erros showing here they belong in the pnel"). A failure the person dismisses there is told back, and the page lets go
// of what the person typed in the edits it refused (useRootEdits). openedFrom is the chat whose ?chat= link opened the page, whose file
// viewer shows a story's acceptance tests; empty for a page no chat opened.
export class StoryMapFailures implements PageFailures {
  constructor(readonly openedFrom: string, private readonly framing: MapFramed) {}

  // Arrows, so an api and the window's listeners can be handed them as they are.
  readonly fail = (failure: string, context: string): void => this.framing.showFailure(failure, context)

  // A thrown failure, said in its own words.
  readonly failWith = (failure: unknown, context: string): void => this.fail(reasonOf(failure), context)

  // follower is told each time the person dismissed on the guidance page's error icon a failure this page handed it.
  onDismissed(follower: () => void): () => void {
    return this.framing.onDismissed(follower)
  }
}
