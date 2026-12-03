"""The node a practice holds for a whole markdown file it reads (``PracticeNodes.file_node``), and the relationship from
it to each node read from that file: a File node holds the nodes read from it. Kept apart from the graph, so code the
graph imports, and code outside it, can name them without importing the graph."""

FILE_NODE_TYPE = "File"
HOLDS = "holds"
