# Route whiteboard arrows around class cards

The whiteboard render of pml-web's src/.context/domain-model.whiteboard (board https://claude.ai/artifact/JE1TNeZnkcTyE6UtQ1nPEe) draws arrows on top of each other and straight through class cards, so the domain model cannot be read.

Permanent fix, in the whiteboard format's router:
- Route each arrow at right angles around every card.
- Give arrows that share a side of a card their own attach points and lanes, so no two segments overlap.
- Keep labels off cards.

Add a spec that renders a model with many cross-aggregate arrows and fails when any segment crosses a card or overlaps another segment.

For now the domain-objects-stop-calling-repositories chat is fixing that one board by hand with a script.
