---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Open File From Another Page

### Domain terms

- [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets): the guidance page's File Explorer and Content Viewer panes, opened beside the chat by a link that names the session, the panes to turn on, the file to open first and the chat that opened it (`panel/apps/guidance_panel/page-link.ts`); the guidance panel, not the link, chooses which files are listed. It never reads the board.

#### Scenario: Open the file a page sent the chat

*Given* the Story UI editor was opened from *checkout-chat* on checkout-flow's story map
*And* the story *Open Story UI* has its acceptance test at *move-work-forward-from-chat-bar/open_story_ui_story.test.py*
*When* the Person opens the acceptance-test link of *Open Story UI* there
*Then* *checkout-chat* gets an open_file naming *move-work-forward-from-chat-bar/open_story_ui_story.test.py*
*And* the guidance page opens on checkout-flow's session, its [File Explorer and Content Viewer](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) on, with *open_story_ui_story.test.py* open
*But* the Story UI editor opens no file of its own
