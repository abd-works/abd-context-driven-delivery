# One component for the story explorer and the file viewer

Merge the story explorer's view functionality and the plain file viewer into one component, so both offer the same things: filtering, clickable links, folding of classes, and the rest.

Where it came from (2026-11-29, ticket story-explorer-class-boxes-docked-below-with-examples): the story explorer's class boxes now fold their Language, Examples and Model sections, each concept and each member, open associated classes from clickable terms, and filter examples by what was picked. The Files app's file viewer already opens a markdown line's linked heading in place (callouts), folds calls, classes, stories, scenarios and steps, and filters the explorer tree by node type (`files/file-view.tsx`, `source/call-expansion.ts`). The two grew apart and each has what the other lacks.

To decide: which of the two becomes the shared component, and whether the story explorer's design canvas page (`explorer.dc.html`, drawn by Claude Design) can use it or keeps its own copy of the same behaviour.
