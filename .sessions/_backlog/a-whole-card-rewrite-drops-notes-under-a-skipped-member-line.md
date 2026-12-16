# A whole-card rewrite drops notes under a skipped member line

Level 4-5, from the review of card 171c6d1d8bae (2080926a9). The class card reader skips private properties and properties written among operations; since the fix, a note or call line under such a line no longer lands on the member above (wrongly), but belongs to nothing. A card rewritten whole from the model leaves them out of the card; line-by-line edits are unaffected. Fix by reading the skipped member lines as members (private properties, properties among operations) so their notes have a home.

Checked 2026-12-16 by card 000cde8f6b65 (robot Reader), on scratch copies of the Operation card (ooad-model.md) and kanban-model.md: **no note is lost, so this stays on the Backlog.**

- Node edits (a member added, removed or renamed just above or below the skipped line) write only the lines they change (*RenderedOver*): the skipped line and its notes stay where they were.
- A whole render (the Render action, `MarkdownOoadClass.card_rendered`) leaves them out of the card, and *KeptDocument* sets each apart under "Kept from this file, no longer in the model" and names it in `migrate`: moved to the end of the document for someone to put back, not lost.
- The one silent loss found was a member line another card of the same document also writes (Ticket's `+ next_place: StagePlace` in kanban-model.md): the whole render dropped it without naming it, since a line counted as written when its text stood anywhere in the render. Fixed in c168baa63 (`ExistingText.lines_not_in` counts copies). 25 such lines in 13 cards; none was found lost in the logs, which show no whole markdown render of a class model.

What is left is the move to the end of the document on a whole render, a nuisance a person or agent fixes by reading `migrate`.
