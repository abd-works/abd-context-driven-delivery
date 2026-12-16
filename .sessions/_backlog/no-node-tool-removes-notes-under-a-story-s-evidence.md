# No node tool removes notes under a story's Evidence

From the review of card 4a77ae0b0333 (ebea76d65). Free text a story keeps under its Evidence table, such as an "Intended" line, is no node of its own: story.edit_description rewrites only the paragraph above Evidence, so no node tool can remove or change those notes, and the robot removed one stale line by hand. Give the Stories node tools a way to edit a story's trailing notes. Rare; found once.
