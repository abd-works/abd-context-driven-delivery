---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Delete File Or Folder From File Menu

#### Scenario: Delete a file after confirming

*Given* the Files app lists *board/.context/notes.md*, under the session's roots
*When* the Person right-clicks *notes.md* and chooses *Delete*
*Then* the page asks *Delete board/.context/notes.md? This cannot be undone.*
*When* the Person confirms
*Then* the session deletes *board/.context/notes.md* (`session.delete_file`)
*And* the file list is read again, without it

#### Scenario: Keep the file when the Person does not confirm

*Given* the page asks to confirm deleting *notes.md*
*When* the Person cancels
*Then* nothing is deleted and the menu closes

#### Scenario: Delete a folder and every file in it

*Given* the folder *board/drafts* holds two files
*When* the Person deletes *board/drafts* from its menu and confirms
*Then* the folder and both files are gone

#### Scenario: Delete a link, keeping what it points to

*Given* *board/link-in* is a link (a junction on Windows) to the folder *board/drafts*, which holds two files
*When* the Person deletes *board/link-in* from its menu and confirms
*Then* the link is gone, and the session answers *board/link-in*
*And* *board/drafts* and both its files stay

#### Scenario: Keep what a link in a deleted folder points to

*Given* the folder *board/drafts* holds a link to the folder *outside*, outside every root
*When* the Person deletes *board/drafts* and confirms
*Then* *board/drafts* is gone, and every file in *outside* stays

#### Scenario Outline: Refuse what may not be deleted

*Given* the session works in *board*
*When* the Person deletes <path>
*Then* the session refuses it with <refusal>, and nothing is deleted
*And* the chat that opened the Files app is told *<path> was not deleted*, with the reason

##### Examples

| path | refusal |
|---|---|
| notes.md, outside the session's roots | PathOutsideRootsError |
| board, a root itself | RootDeleteRefused |
| board/deep, a folder holding board/deep/stories, the folder the repository's config names for Stories | RootDeleteRefused, naming the folder it holds |
| .sessions/checkout-flow/session.json | SessionRecordWriteRefused |
| .sessions/checkout-flow, the folder holding session.json | SessionRecordWriteRefused |
| board/.git/config | VersionControlPathRefused |
| board/vendor, a folder holding a nested repository's .git | VersionControlPathRefused, naming the .git folder it holds |
| board/ro, a folder holding a read-only file | ReadOnlyDeleteRefused, naming the read-only file |
| board/missing.md, not there | NamedPathNotFoundError |
| board/pay.md, while the session has areas and none of them holds it | PathOutsideAreasError, saying to put it in an area first |
