import type { PageFailures } from '@practices/stories/web'

import type { FramingPage } from './story-map-framing'

// What failed on the Story UI page, which is only ever a pane of the guidance page: each failure goes to that page's
// error icon, where every pane's failures are listed and Fix sends one to the chat (the person, 2026-12-17: "why are
// erros showing here they belong in the pnel"). openedFrom is the chat whose ?chat= link opened the page, whose file
// viewer shows a story's acceptance tests; empty for a page no chat opened.
export class StoryMapFailures implements PageFailures {
  constructor(readonly openedFrom: string, private readonly framing: FramingPage) {}

  // Arrows, so an api and the window's listeners can be handed them as they are.
  readonly fail = (failure: string, context: string): void => this.framing.showFailure(failure, context)

  // A thrown failure, said in its own words.
  readonly failWith = (failure: unknown, context: string): void => this.fail(failure instanceof Error ? failure.message : String(failure), context)
}
