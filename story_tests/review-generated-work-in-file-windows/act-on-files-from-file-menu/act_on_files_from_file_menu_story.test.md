---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Act On Files From File Menu

Map: [story-map.md](../../../.context/story-map.md#e-act-on-files-from-file-menu). Acceptance tests: `space/session/files/session_files_spec.py` (delete, every file in the session's folders), `space/session/validation/changed_artifact_spec.py` (validate a folder), `space/kanban/report_within_spec.py` (violations of a path), `space/session/practices/practice_session_output_spec.py` (add to a practice) for what the session answers; `harness/files_app/app/files/file-menu.spec.ts` for what only the page shows.

Requested (the person, 2026-11-26): "a right-click menu on the file viewer's folder/file tree, on files and folders": Delete, Validate, Display violations, and Add to practice ▸ with the session's practices. The menu already offers Add to chat context and Open in the file browser ([Open File In File Browser](../../interact-with-generated-content-using-guidance-panel/work-in-a-session/list-session-files/list_session_files_story.test.md#story-open-file-in-file-browser)).

### Domain terms

- root: a file or a folder a practice's fidelity reads and writes under, kept in session.json relative to the folder the session works in (`FidelitySessionOutput.roots`). A practice holds many; only the folder it writes its documents under (`PracticeSessionOutput.choose_root`) must be a folder. The person (2026-11-26): "practice roots can take multiple folders and files; all folders and files get added to the whole of the practice at the point where added."
- the session's roots: the folder the session works in, and every root its practices write under (`SessionFiles.in_root`).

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

| path | refusal |
|---|---|
| notes.md, outside the session's roots | PathOutsideRootsError |
| board, a root itself | RootDeleteRefused |
| board/deep, a folder holding the root board/deep/nested/root a person added | RootDeleteRefused, naming the root it holds |
| board/notes.md, a file a person added to a practice | RootDeleteRefused, saying it is a file a practice reads as a root |
| .sessions/checkout-flow/session.json | SessionRecordWriteRefused |
| .sessions/checkout-flow, the folder holding session.json | SessionRecordWriteRefused |
| board/.git/config | VersionControlPathRefused |
| board/vendor, a folder holding a nested repository's .git | VersionControlPathRefused, naming the .git folder it holds |
| board/ro, a folder holding a read-only file | ReadOnlyDeleteRefused, naming the read-only file |
| board/missing.md, not there | NamedPathNotFoundError |

## Story: Add File Or Folder To Area

#### Scenario: Add a file to an area

*Given* the session's [areas](../../../space/session/.context/session-model.md#sessionfilter) impacted hold the story Pay, at sell-books/fill-cart/pay  
  *And* the file *shop/cart.py* declares the class Cart, at shop/cart  
*When* the Person opens the file menu on *shop/cart.py*  
*Then* the menu offers Add to area, with Primary area of change, Areas impacted and Areas depended on, in that order  
*When* the Person adds *shop/cart.py* to the areas impacted  
*Then* the areas impacted hold Pay, then Cart at shop/cart  
  *And* the page says *Cart added to Areas impacted*

#### Scenario Outline: Add what a file or folder holds

*Given* the session's primary area of change holds nothing  
  *And* {path} is {what it is}  
*When* the Person adds {path} to the primary area of change  
*Then* the primary area of change holds {what it holds}, and nothing under it on its own

##### Examples

| path | what it is | what it holds |
| --- | --- | --- |
| shop | a package of two classes | the package shop, at shop |
| shop/orders.py | a code file of the classes Order and Refund | the class Order at shop/order and the class Refund at shop/refund |
| story_tests/sell-books/fill-cart/fill_cart_story.test.md | a scenarios file of the scenario Add one book | the scenario Add one book, at sell-books/fill-cart/add-book/add-one-book |
| .context/story-map.md | the story map of the epic Sell Books | the epic Sell Books, at sell-books |

#### Scenario: Keep what the area already holds once

*Given* the session's areas impacted hold the class Cart, which *shop/cart.py* declares  
*When* the Person adds *shop/cart.py* to the areas impacted again  
*Then* the areas impacted hold Cart once  
  *And* the page says *Cart is already in Areas impacted*

#### Scenario: Add a file the graph has not read yet

*Given* *shop/returns.py*, which declares the class Returns, was written after the knowledge graph was last read  
*When* the Person adds *shop/returns.py* to the primary area of change  
*Then* the primary area of change holds the class Returns, at shop/returns

#### Scenario: Refuse a file the graph reads nothing from

*Given* the session's areas depended on hold the class Cart  
  *And* *docs/notes.md* holds notes no practice reads  
*When* the Person adds *docs/notes.md* to the areas depended on  
*Then* the page says *docs/notes.md was not added to Areas depended on: the knowledge graph reads nothing from it*  
  *And* the areas depended on hold only Cart

#### Scenario: Refuse a file deleted since it was listed

*Given* *shop/old_cart.py* was deleted after the Files app listed it  
*When* the Person adds *shop/old_cart.py* to the areas impacted  
*Then* the page says *shop/old_cart.py was not added to Areas impacted*, saying the file is not there  
  *And* the areas impacted hold what they held before
