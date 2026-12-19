## Language

The *File Explorer* and the *Content Viewer* show the files of the session open in the guidance panel and turn a person's reading into work for the chat that opened it. It keeps no state of its own on disk: the session owns its practices, its files and their comments, and the page only shows what the session answers and asks it to change. Classes are TypeScript in the master app (`panel/apps/guidance_panel`) unless named otherwise; *Session*, *PracticeSessionOutput*, *FileComments* and *Chat* are the Python owners, reached through their generated clients.

# space/guidance_panel

The Files app's classes, TypeScript in the master app (`panel/apps/guidance_panel`).

## FilesLink (shared/files/files-link.ts)

- What the page's File Explorer and Content Viewer are about: the session open in the panel (its name and its `session.json`), and from the page's address the project it is opened on (`?project=`, `project`), the file to open first, the line or heading to open it at, and the chat that opened the page. It names no fidelity and no folder: the guidance panel gives which files to list.
- A diagram's link names `project`, the one every call of the page names, since the File Explorer names a file from that project's top; never the session's root, which is a sub-folder when the session works in one, so the draw.io viewer opens the file the session checked. On a page opened without `?project=` it names none, and the Files server names the project it started in (`drawioPageOf`), the one the page shows, so the viewer is never left to read the path in whichever project it was started from.

## FilesPage (shared/files/files-page.ts)

- The page: the files its link names, read once and kept by fidelity; the session's practices; the one file open; and what went wrong. Holds its *FilesStore*, its session client, and the parts that each do one job on it: *FileBar*, *GuidanceSelector* (`guidance`), *FileCommentsActions* (`comments`), *FileMenu* (`menu`, with its *FileBrowser*), *SessionAreas* (`areas`), *ChatContext* (`chatContext`), *OpenFiles* (`openFiles`), *FilesFoldKeys* (`foldKeys`), and *FilesNotices* (`notices`). Its own operations are reading and showing the files: `start`, `showScope`, `open`, and `attempt`; `chosenRules` says which rules it reads them with.
- `start()` lists the files and reads the practices; it reads the practices and the selection again every second while the page shows, so a practice turned on or off on the chat bar or the board hides or shows its files here, and whenever the person comes back to the page it reads the open file and the practices again.
  - -> Session.folderFiles, or FidelityProgress.files for each fidelity the link names
  - -> Session.show
- `readPractices()` (private) keeps the session's practices, on and off, each with its colour, short name and fidelities, and lists the files of the practices turned on.
  - -> Session.show
- The page follows the chat bar of the chat that opened it: while fidelities it lists are selected there (the chat bar's dots), it shows only their files and its toggles show their practices, disabled, `isFollowingChatBar`; with none selected, the practices turned on. `isShown(practice)` says which a toggle shows.
  - -> Chat.show (`selected_fidelities`: the one selection cdd holds for the chat; the chat bar's dots write it through `Chat.select` and draw it from `Chat.show` at each check-in)
- `guidance` (*GuidanceSelector*, `shared/files/guidance-selector.ts`) holds the guidance selection the panel last read, the stages, practices and formats selected. The panel reads and changes it; the page only takes what the panel hands it (`accept`), lists the files of the selection's fidelities, reading a stage's files the first time it shows, and only those in the formats selected while any is.
- `showScope(scope)`: All session files (▤) lists every file under the session's workpath, read once as the page opens (`Ticket.files_under_workpath`), with the files the fidelities listed declare but have not generated yet; This session (Δ with its count), the default, lists those the session's branch changed against main and any design canvas published at a link. The stages, practices and formats selected narrow both: a file shows in a format selected while any is, and when it belongs to a fidelity listed; a file of no fidelity shows only while no practice is selected (`rootFilesShown`). The two buttons sit first along the top, before the stages, orange while selected. Nothing is read again.
  - -> Ticket.files_under_workpath (each file's format and the fidelities it belongs to come from Python)
- `chosenRules` (*ChosenRules*, the base's `harness/graph/node-rules.ts`, from `harness/installation/templates/typescript/`) is the guidance panel's one choice of rules, read from the session's guidance selection; the File Explorer has no rules control of its own. While any collection of rules is on (`isRead`), the open file is read with its own broken rules, on its own under a second (`SessionGraph.alone`, a *DocumentGraph*); while Cross-file is on (`isCrossFile`), with the rules that compare files beside them (`SessionGraph.holding`). Both are off until the person turns one on in the panel, so opening a file never waits for a rule. Every read asks for the file's folds, with or without rules (*FileCallouts*, `folds` always true): its classes and members, and a markdown file's heading sections, which the source view folds by and a link's anchor opens at (`memberFoldLines`, `headingLineOf`).
  - -> Session.file(path, rules, cross_file, folds, follows_selection)
- `refreshOpen()` (private) reads the open file again. Nothing reads it on a timer: `readShownAgain()` reads the open file, those beside it, the linked file and the chosen nodes again when *ShownContentFollowed* (`shared/files/shown-content-followed.ts`, joined to the page's one *GraphChangesFollowed* through the base's *EditsMadeElsewhere*) is told an edit made elsewhere that names a chosen node or a node under it by path, or a node held in a file shown (`ChangedNode.files`); when an edit of the page's own wrote a file shown; and when *SessionComments* reads a comment on a file shown that changed state, as a chat processing it does (a chat's hand edit never reaches the change log). The trees of the graph list read again read nothing; coming back to the page reads it again, for a file changed by hand (card 17d7688e8ff0).
  - -> Session.graph_changes_after (through the page's following), FileComments.show
- While the File Explorer is a child of a pane of the same page, such as the Knowledge Graph app, what that pane selected shows already, since the page's panes share the chosen nodes; `markFilesOf(selection)` (private) marks the files that hold it (`followedFiles`, read with the open file as `markedFiles`), the files the selection names or, for nodes alone, the file each node's lines are in (`ChosenNodes.filesOf`: `session.graph_source`, else `session.graph_node_ranges` for a node of no lines of its own, both naming files from the project as the page lists them), and opens the folders above them (`FileBar.openAbove`). Nothing opens and nothing is said back; a file the person opens clears them (card 9a1f2d152e84).
  - -> Graph.source, Session.graph_node_ranges
- `attempt(what, work)` runs a call a person started; its failure is a toast naming what failed, and the open file is read again after it.

## FileMembers (shared/files/file-members.ts)

- The classes, operations and properties each open file's lines reach, by the file's path: `read(path)` asks the session for them once the file shows, and `of(path)` answers them, none while they are not read.
- **Invariant:** the members of one file are never shown for another.

## OpenFiles (shared/files/open-files.ts)

- The files open in the source view: the first, and each other one below it, such as those of the nodes selected in the graph view. Keeps the ones a person collapsed to their names in the page's *FilesStore* (`collapsedFiles`).
- `toggle(path)` collapses one file or expands it again; `collapseAll()` and `expandAll()` do it to every open file; `isCollapsed(path)` says which it is.

## FilesFoldKeys (shared/files/files-fold-keys.ts)

- The fold shortcuts the page binds in its source views: VS Code's (*FoldKeys*, `@source-view/source-folding`), each replaced by the key the project's `.context/files-app-keybindings.json` gives its command. `read()` reads the file once as the page opens; `bindIn(monaco)` binds the keys in the Monaco a source view loaded, again once the file is read. A wrong file keeps VS Code's keys and is told in a toast through *FilesNotices*.
  - -> Session.read_file

## FileBar (shared/files/file-bar.ts)

- The page's side bar: collapsed to its buttons or expanded, showing the files the page lists as one list or in their folder tree, as Windows Explorer shows it. Holds no files of its own; reads the page's *FilesStore* and keeps what it shows there (`fileBar`: open, view, folders closed). It shows folders by default, and every folder starts open: the bar keeps the folders a person closed, so a folder a filter change brings is open and one closed stays closed.
- `tree` is the folder tree of the listed files (`treeOf`): each folder nested in the folder it is in, folders before files, each sorted by name; a folder holding only one folder and no files shows joined to it as one row (`src/checkout`).
- `toggle()` collapses or expands the bar.
- `show(view)` shows the files as a list or in their folder tree.
  - **Invariant:** shown as folders, every folder down to the open file is open.
- `entries` are the files the bar lists: under This session, those the session's branch changed and any design canvas published at a link; under All session files, every listed file. `changedCount` counts the changed ones for the This session button. The list and the tree both show `entries`.
- `toggleFolder(path)` opens or closes one folder; `isOpen(folder)` says which it is.

## FileMenu (shared/files/file-menu.ts)

- The menu a right-click on a file or folder shows where the person clicked; it keeps what it is on in the page's *FilesStore* (`menu`). `open(path, left, top)` shows it and `close()` hides it.
- `addToContext()` adds the file it is on, whole, to the chat's context through *ChatContext*.
- `reveal()` shows the file or folder in the system's file browser through *FileBrowser*.
- `addToArea(area)` adds what the file or folder holds to one of the session's three areas through *SessionAreas*.

## SessionAreas (shared/files/session-areas.ts)

- The session's areas as the Files app changes them. `AREAS` names the three, primary area of change first, as the board's areas dialog names them. `add(path, area)` adds the nodes the session reads from the file or folder, a practice at a time, and tells the person in a toast what was added, what the area held already, or that the knowledge graph reads nothing from the file. The graph view is read again once a node is added, since the session shows only its areas there.
  - -> Session.file_nodes, Session.areas, Session.add_to_area
  - **Invariant:** it only adds. Taking a node out, or adding one that has no file, is done in the board's areas dialog.

## FileBrowser (shared/files/file-browser.ts)

- The system's file browser on this machine: Explorer, Finder, or the desktop's file manager. `reveal(path)` has the session start it on the file or folder through the session client's `revealFile` (`session.reveal_file`, which refuses a path outside the session's folders); a browser that does not open, or a refused path, is a failure told to the chat.

## PageFrames (shared/files/page-frames.ts)

- The frames an HTML page of the session shows in. `pageOf(path, html)` gives the page a base address in its own folder of the project, under the key the Files server made for the folder the session names (`/page-files`, asked once, naming the session; the server asks `session.page_files_folder`, which refuses a folder no session works in), so the scripts, styles and images it names, and a UX mockup's Story Demo scripts, come from the Files server; the frame runs them with no origin, apart from the page.

## ChatContext (shared/files/chat-context.ts)

- The context of the chat that opened the page. `add(path, lines?)` has the session put a file, or lines of it, in that chat's prompt box, to go with the person's next prompt; the source view's Add to context calls it for the selected lines.
  - -> Session.add_to_chat_context

## FilesNotices (shared/files/files-notices.ts)

- What the page tells the person. `toast(text)` shows a toast once while it shows, for what happened, never for a failure; `fail(failure, context)` puts a failure in the failure pane (*FailureFixes*, built on the base's list *FailuresShown* in `cdd-page-failures.ts`, which shows, counts, limits and takes off every failure list's lines) and tells it to the chat chosen for messages, once while it shows, so its chat bar shows it too; met again while it shows, it is counted on its line, up to the base's 99 (`MOST_REPEATS_COUNTED`), after which a repeat changes nothing and the pane is not drawn again; taken off by the person, it is forgotten, so meeting it again shows it and tells the chat again. While no chat is chosen, "The chat was not told" goes to the failure pane too (`FailureFixes.showNotTold`), with no Fix, since Fix would send to the chat that could not be told.
  - -> FixSending.tell_failure

## FidelityFiles (shared/files/files-state.ts)

- One fidelity's files as the link names them, kept apart so a practice turned off hides its own. A session folder is one *FidelityFiles* of no fidelity.
- The files of a fidelity are the ones a person reviews for it (`FidelityProgress.files`): UX's front-end code lists its IA's and mockup's files, not its view code, which Clean Engineering's code lists with every other code file the branch changed. A design canvas's `canvas.json` comes with the link its version is published at, and the file bar shows it as a link that opens the canvas in Claude Design.
- The page restates no rule of what it lists: each file the session answers says whether the page lists it for the stages, practices and formats selected and the fidelities the link names (`is_listed`), and whether it changed since the last commit, which Changes lists (`is_in_changes`). The page asks for the files of the fidelities its link names and those the selection covers (`asked`), and reads them again whenever the selection changes.
  - -> Ticket.fidelity_files(fidelities, linked), Ticket.files_under_workpath(linked), FileListing (space/session)

## FilesStore (shared/files/files-state.ts)

- The one place the page's state is held and changed: practices, files by fidelity, the files shown, the open path and its file, the problem, the toasts, and what the file bar shows. A view subscribes and reads it whole.

## FileCommentsActions (shared/files/file-comments-actions.ts)

- The comment operations a person presses on lines of the open file: add, add and send, edit, edit and send, send and remove, each through `FilesPage.attempt` on the page's one *SessionComments* client, so the guidance panel and every pane show them at once. Send all and Clear processed are the guidance panel's (*SessionCommentsView*).
  - -> FileComments.add, edit, send, remove

## FileExplorerPane (panel/apps/file_explorer/file-explorer-pane.tsx)

- The page drawn, in the dark engineering look unless the person turned on the light one with the header's ☀ (`shared/files/files-theme.ts`, kept in this browser): the header with the ticket and one toggle per practice, filled in its colour while on and an outline while off; the file list; the toasts. The open file and its comment buttons are the *ContentViewerPane*'s.

## ContentViewerPane (panel/apps/content_viewer/content-viewer-pane.tsx)

- Drawn with the *FileExplorerPane* as one page, in the same look: the open file, its comments on lines and its Add to context. Send all and Clear processed are the guidance panel's, for every pane (*SessionCommentsView*).

## SessionComments

Every comment of the session open in the page, on lines of a file or on a node, held in one FileComments client the FilesPage makes once (`sessionComments`, shared/files/session-comments.ts) and every pane uses: the Content Viewer's FileCommentsActions keep and send through it, a node of any pane is commented on through it (`targetOn`, `composingOn`, kept with FileComments.add_about on the node's path), and the guidance panel counts, sends and clears them all through it (`sendOpen`, `clearProcessed`), so a comment made in one pane shows and goes from every other. `follow()` reads them and keeps reading them every two seconds while a comment is with a chat, for as long as something shows them (the guidance panel's SessionCommentsView, a FilesPage started by a pane); the answer it gives stops that follower, and once none is left no ask is made again, even by an ask already on its way when it stopped. `read()` reads them once more, as the page reads the shown files again. A read that fails is said ("The session's comments were not read", counted once in the failures) and asked again while a comment was with a chat, so a comment the chat processes still shows processed once the server answers. `sayTakesNoComment(node)` tells the person why a node with no path takes none. -> FileComments.show, add_about, edit, send, send_open, remove, clear_processed

## SessionCommentsView

The guidance panel's comments, on its last line after the chat chosen (shared/files/session-comments-view.tsx): how many of the session's comments are not sent, Send all, which sends every comment not sent from every pane to the chosen chat in one message, and Clear processed with its count, for the whole panel; no pane draws them again. -> SessionComments.sendOpen, clearProcessed

## NodeCommentView

A node any pane draws, commented on as the Content Viewer comments on lines (shared/files/node-comment-view.tsx): right-click, Add comment; the comment on it shows as a marker by its state. The page hands every pane the one SessionComments through SessionCommentsContext, so a pane draws a node in it and needs nothing of its own; the Knowledge Graph's tree wraps each node's name in it. A node with no path, such as an area of a tree, takes no comment: a right-click on it says so, "<name> takes no comment: a comment is kept on a node's path, and the graph gives it none", and offers no menu. -> SessionComments.targetOn, composingOn, sayTakesNoComment

# Collaborators

The Python owners the page reaches through their generated clients.

## Session (space/session/session.py)

- `Session.show()` answers the session as it stands, changing nothing; its `practices` are every practice, on or off.

## PracticeSessionOutput (space/session/practices/practice_session_output.py)

- *PracticeSessionOutput* sends `short_name`, `colour` and `fidelity_slugs` from the practice's guidance beside `enabled`; `enable(is_enabled)` saves the change in session.json.

## Chat (harness/chat/chat.py)

- `send("refresh", text)` queues a refresh; the chat's chat bar takes it at its next check-in and reads the board again, with no toast (`check-in-client.ts` `refreshed`).
