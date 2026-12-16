# Let go of graph files not used for a while

Level 5, from card 4a865abfa95a (part 5 of 300fb6bcbc31). The cdd server keeps every graph file it opened. The server log shows 500 to 1,133 MB for one repository against its 500 MB target, with no wait or failure beside it. Let go of a file's nodes when no call has used them for a while, and read them again when one does.
