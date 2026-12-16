# A class with no code carded in two documents is two nodes

From card e477126c485d (fddf2f9dc). A class with no code, carded in two model documents of one module, is read as two separate nodes at one path and never joined; each tool edit writes only the card it names. 3 classes are carded this way in this repository: Nodes and Edges in harness/graph, Constraint in space/guidance_panel. Choice later: join them by path when the module is read.
