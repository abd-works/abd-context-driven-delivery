# File Explorer empty list names the branch for every files choice

When the File Explorer's list is empty it always says "The branch changed none of these files." (panel/apps/file_explorer/file-list-view.tsx line 90), whichever files choice the guidance panel holds. With Changes chosen the list counts the files changed since the last commit, not what the branch changed against main, so the words are wrong there; with Session files or All files they name the branch for no reason. The empty note should say what the choice shown lists, such as "No file changed since the last commit." for Changes.

Found walking the guidance panel's List Session Files (card 693e8979e4f3, session graph-fixes). Level 5: cosmetic, the list itself is right.
