# Stray '-' or '|' can vanish on a redraw

A lone '-' or '|' a person left in a document can vanish without a note when a new line the redraw writes contains it (ExistingText.lines_not_in, harness/guidance/practice_formats.py; review of card 402c0e743f72, commit a835da9d8). Fix with a minimum length or whole-word match only if seen in practice.
