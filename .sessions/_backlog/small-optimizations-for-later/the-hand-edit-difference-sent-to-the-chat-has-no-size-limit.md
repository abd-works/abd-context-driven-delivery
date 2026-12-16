# The hand-edit difference sent to the chat has no size limit

From the review of card 556ebd3823f5 (b2c847b5b). FileWaits.said ends with the whole unified difference between the text the graph read and the file now, so a large hand edit sends a very long chat message. Cap it (e.g. first N lines plus a count of the rest).
