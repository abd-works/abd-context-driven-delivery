# Knowledge Graph remove asks with the browser's own confirm box

Found by Slices on the walk of card 8b9213ee7496: the tree's ✕ asks with window.confirm, a box in the browser's own look rather than the panel's shared look, and the Claude browser pane answers it No without showing it, so a remove there silently does nothing. Use the panel's own confirm (or an undo) in the shared look. Also seen once: after a vite restart the Knowledge Graph pane stayed empty although its trees request answered, until Force reload; watch for it again.
