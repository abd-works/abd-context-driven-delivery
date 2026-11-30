# Keep concept groups in class-model renders

In pml-web's `src/.context/domain-model.md`, each class's properties and operations are grouped by concept, with a blank line between groups. The markdown parser reads the groups correctly and keeps their order. The whiteboard render drops the blank lines, and drawio likely does too, so every card shows one unbroken list.

For now, the domain-objects-stop-calling-repositories chat puts the breaks back with a script after each render.

Fix: carry each group break from the markdown member list into the card's text: a blank line on whiteboard cards and a separator in drawio.

Spec: render a class with two property groups and two operation groups, and check that the breaks are still there in the rendered card.
