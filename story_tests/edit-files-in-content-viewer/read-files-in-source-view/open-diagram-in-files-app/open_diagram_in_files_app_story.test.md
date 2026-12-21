---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Open Diagram In Files App

### Domain terms

- [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets): the guidance page's File Explorer and Content Viewer panes, opened beside the chat by a link that names the session, the panes to turn on, the file to open first and the chat that opened it (`panel/apps/guidance_panel/page-link.ts`); the guidance panel, not the link, chooses which files are listed. It never reads the board.

Requested (the person, 2026-11-15): the app's browser pane opens no tab of its own from a page, so a diagram opened in a new tab took the Files app's place there. It opens beside the file list instead.

#### Scenario: Open a diagram beside the file list

*Given* the [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) lists *story-map.drawio*
*When* the Person opens *story-map.drawio*
*Then* the draw.io editor shows *story-map.drawio* in the Files app's file view
*And* the file list still shows beside it
*And* a ↗ link beside it opens *story-map.drawio* in the draw.io editor in a tab of its own, where the browser opens one
*And* nothing is sent to the chat

#### Scenario: Say so when the draw.io viewer does not start

Required by the cdd_architecture rule `fail-loud-on-mcp` this session overlays: when a call fails, the page shows the person what failed instead of an empty view.

*Given* the [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) lists *story-map.drawio*
*But* the draw.io viewer does not start
*When* the Person opens *story-map.drawio*
*Then* the file view says *story-map.drawio did not open in the draw.io viewer*, with the reason
*And* the chat that opened the Files app is told the same

#### Scenario: Open another project's diagram from the project the Files app is opened on

*Given* the [Files app](../../../../space/guidance_panel/.context/files-app-model.md#filespage-sharedfilesfiles-pagets) is opened on ++another project++ and lists design-review's *story-map.drawio*  
  *And* the draw.io viewer is already running from a folder of its own, which holds no *story-map.drawio*
*When* the Person opens *story-map.drawio*
*Then* the draw.io editor shows the cell *Place Order*, from the project the Files app is opened on  
  *And* its page is named *Checkout Story Map*, not a blank *Page-1*

#### Scenario: Refuse a diagram's link to a file outside the session's folders

*Given* *story-map.drawio* holds a link to *../../Windows/win.ini*, a file outside every folder the session works in  
*When* the Person presses that link in the draw.io editor  
*Then* the tab says the link names a file outside the session's roots  
  *And* the Files app does not open, so nothing of that file is shown

#### Scenario: Refuse a diagram's link into a .git folder

*Given* *story-map.drawio* holds a link to *.git/config*, inside the .git folder of the repository the session works in  
*When* the Person presses that link in the draw.io editor  
*Then* the tab says the link names a file inside a .git folder  
  *And* the Files app does not open, so nothing of that file is shown

#### Scenario: Refuse a diagram's link through a folder link that leads outside the session's folders

*Given* the folder *notes*, in the folder the session works in, is a link to a folder outside every folder the session works in, which holds *win.ini*  
  *And* *story-map.drawio* holds a link to *notes/win.ini*  
*When* the Person presses that link in the draw.io editor  
*Then* the tab says the link names a file outside the session's roots, judged where the folder link leads  
  *And* the Files app does not open, so nothing of that file is shown

#### Scenario: Refuse to open a diagram outside the session's folders in the draw.io editor

*Given* a request to the Files server asks for the draw.io editor on *C:/Users/Public/plan.drawio*, outside every folder the session works in  
*When* the Files server answers it  
*Then* it is refused, saying *C:/Users/Public/plan.drawio* is outside the session's roots  
  *And* the draw.io viewer is not started

#### Scenario Outline: Refuse a diagram the draw.io viewer is asked for outside a session's folders or inside .git

*Given* the draw.io viewer serves the project the session works in  
*When* a request asks it to <request> *<diagram>*  
*Then* it is refused, saying *<diagram>* <refusal>  
  *And* the diagram is neither read nor written

##### Examples

| request | diagram | refusal |
| --- | --- | --- |
| open | C:/Users/Public/plan.drawio | is in no folder a session works in |
| save | C:/Users/Public/plan.drawio | is in no folder a session works in |
| open | .git/plan.drawio | is inside a .git folder |
| save | .git/plan.drawio | is inside a .git folder |

#### Scenario: Open a diagram of a session that works in a sub-folder

*Given* the session works in the sub-folder *src* of the project the Files app is opened on, and the Files app lists *src/.context/story-map.drawio*  
*When* the Person opens *src/.context/story-map.drawio*  
*Then* the draw.io editor shows *src/.context/story-map.drawio* from the project's top, the file the session checked, not a *src/src/.context/story-map.drawio* that is not there  
  *And* the session is asked for *src/.context/story-map.drawio* through the project the Files app is opened on, never through *src* as if it were a project of its own

#### Scenario: Open a diagram from a Files page opened without its project

*Given* the Files app is opened with no project in its address, so it shows the project its Files server started in, and lists *.context/story-map.drawio*  
*When* the Person opens *.context/story-map.drawio*  
*Then* the draw.io editor is asked for *.context/story-map.drawio* by its whole path in the project the Files server started in, so a viewer already running from a folder of its own still opens that file
