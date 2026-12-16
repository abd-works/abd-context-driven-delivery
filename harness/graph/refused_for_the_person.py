"""RefusedForThePerson: a refusal written for the person who asked for the edit, in plain words with no tool named."""

from __future__ import annotations


class RefusedForThePerson:
    """*RefusedForThePerson* marks a refusal whose words were written on purpose for the person who asked for the edit,
    such as "the story map already holds an epic called Sell Books": it sets them in ``for_the_person``. graph.batch
    answers those words alone as an edit's refusal (``EditAnswered.refusal``), which a page shows beside what the person
    did; any other failure, a refusal that names its tool included, goes to the failure pane by its kind, since its
    words were written for whoever reads the log."""

    for_the_person: str = ""
