---
name: answer-board-comment
description: >-
  Answer a comment a person left on a board in Claude that CDD published: a whiteboard a render published, or a version of the UX practice's design canvas.
---

Answer a comment a person left on a board in Claude that CDD published: a whiteboard a render published, or a version of the UX practice's design canvas. board: the board's address, the claude.ai artifact link the comment came from. anchor: for a design canvas, where the comment sits, as the comment shows it: the text of the story explorer row, with the paths the row ends with (id:sell-books/fill-cart/add-book-to-cart/add-one-book), which name the epic, story, scenario, steps or outline example it shows, and its location; leave it empty for a whiteboard. Make the change the comment asks for in the file the board is drawn from, which the answer names, following the rules below, never on the board alone, which the next render would undo. For a whiteboard, then render that file to claude_artifact with paths set to it and follow publish_board. For a design canvas, the knowledge graph finds the story, scenario, step or example at each path the anchor writes, never by its words, the file that holds it and the screens and interactions that show it, and says when a step was reworded since the canvas was published; for a story row, a change inside the story goes in its scenarios file and a rename in both its story map line and its scenarios heading, each under the rules the answer hands over for it; change that file, keep the story test that holds it in code in step, render the canvas again with the UX practice's render_story_canvas, the MCP tool the answer names, and tell the person the canvas is ready to publish, and when the change also needs a screen changed; publish it, as versions.json says, only when the person says so in chat. Then reply on the comment's thread saying what changed.

If you are using an active agent queuing system or agent workflow, queue these instructions using that tool (for example /queue "these instructions").

Use MCP tool: `render.answer_board_comment(board: 'str', anchor: 'str' = '')`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
