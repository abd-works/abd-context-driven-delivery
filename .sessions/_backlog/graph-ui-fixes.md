# graph-ui-fixes

Small fixes for the guidance panel's master app, gathered here so they do not delay its stories (the person, 2026-12-15). None of them stops anyone from working. Start it after the graph-ui work is on main.

1. A session just picked can switch back to the one before. It happens only when the person picks a session while the page is still asking which one is open, so it is rare. The same late answer can put a pane's switch back. Drop an answer older than the person's last choice. Where: GuidancePanel open, refresh, openNamed and turnPaneOn in space/guidance_panel/app/guidance-panel.ts (lines 67 to 114 at commit 3b9261e2d), called on focus from guidance-page.tsx. Done when a test that answers the older call last keeps the person's choice.

2. The story map and some design notes describe what is gone: the button to choose a repository folder, reopening the last folder, and the old folder harness/graph/app. Where, at 3b9261e2d: .context/story-map.md lines 736, 2089 and 2093; .context/main-sketch.md line 440; harness/.context/editor-apps/.context/editor-apps-model.md line 13; comments in harness/.context/ux/guidance-page/*.dc.html. Done when none of them names these, each story map change made under the Stories rules.

Found by the review of card 640fa174abff.
