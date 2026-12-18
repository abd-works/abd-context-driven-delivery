# Story map render: set-apart cards overlap; Miro edits overwritten

From the review of card 4700fe424d01 (243c9244d). Level 5: rare. (1) set_apart (harness/guidance/second_cards.py) compares a kept card only with drawn cards, so two of a person's cards that cover drawn cards and share a left edge land on the same spot below the map; count boxes already set apart. (2) On Miro the whole board is redrawn, so a person's edit to a shape a render draws under the same id is overwritten and not named in the answer; decide to name it or keep the person's version.
