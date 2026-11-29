# Story Explorer class boxes docked below with examples

Enhancement to the Story Explorer UX mockup.

Class box placement
- Clicking a term opens its class box at the bottom of the Story Explorer section in the main area, below the stories (beneath the bottom of the screen), not among the stories.
- The box can still be resized by dragging.
- Each box is only as wide as a card today: narrow, not the full width of the screen.
- Adding another term, or clicking a term inside a class box (every class has associations to other classes), opens a second box to the right of the first, then a third, a fourth, and so on. There is no limit on the number of boxes until they fill the width; they stop at the right-hand edge of the Story Explorer.
- An associated class inside a class box can be clicked exactly as clicking it in the Story Explorer would be.

Class box sections
The class box has three explicit areas, in this order:
1. Language
2. Examples
3. Model (as today)

Examples are filtered by what was clicked in the Story Explorer: clicking a story shows every example for the whole story; clicking a specific scenario outline example, or a step that has its own example, shows only that example. Take the examples from the markdown where possible, since they are tables, just as the classes are.

Generate with:
/actions-generate stories-story-map clean-engineering-modules stories-scenarios clean-engineering-model stories-acceptance-tests clean-engineering-code session=.sessions/main/session.json format=drawio,whiteboard,markdown,python
