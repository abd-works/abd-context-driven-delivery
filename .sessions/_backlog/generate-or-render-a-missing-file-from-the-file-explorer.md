# Generate or render a missing file from the File Explorer

Story for the guidance page's File Explorer, asked for by the person on 2026-12-15: clicking a file shown as "not generated yet" gives small Generate and/or Render buttons: Render when the content already exists in another format, Generate when it exists in none.

The File Explorer lists each file a chosen stage and practice would write, such as story-map.drawio, the story-map whiteboard and thin-slice.md, in grey with "not generated yet". Today nothing can be done with one from there.

- Click story-map.drawio while story-map.md exists: a small Render button shows, and it renders the drawing from the markdown.
- Click thin-slice.md while no format of the thin slice exists: a small Generate button shows, and it generates it.
- Once the file is written, its line turns into an ordinary file and opens in the Content Viewer.

To settle when the story is written: whether the button sends the command to the chat chosen in the panel, following Send fixes directly, and what shows on the line while the file is being made.

Before building: add the story to .context/story-map.md under the File Explorer's stories, write its scenarios, and draw the buttons in harness/.context/ux/guidance-page/FileExplorerView.dc.html.
