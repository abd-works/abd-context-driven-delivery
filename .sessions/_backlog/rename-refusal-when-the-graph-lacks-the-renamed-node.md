# Rename refusal when the graph lacks the renamed node

From card 967f33d57d1f (review of dbf63ade5): MovedInGraph._held_for_renames answers None when NodeNames.taken says another node holds the id a rename gives, and the file is then read again with no refusal. Not seen to happen: a rename the graph does not take is read from the file before the answer, and NodeRename now refuses a sibling's name before anything is written. Make it fail before building anything.
