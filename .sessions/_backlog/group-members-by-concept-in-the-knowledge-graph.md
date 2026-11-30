# Group members by concept in the knowledge graph

Grouping a class's attributes and operations by the concept they serve becomes a distinct step of modelling, or a core part of the knowledge graph, rather than something only written in a model file.

Where it came from (2026-11-29, ticket story-explorer-class-boxes-docked-below-with-examples): pml-web's Cart now gathers its members under `// concept` comments at the start of a line (Lines, Price, Voucher, Steps, Placing the order, Storing), named as its responsibility bullets name them. The Clean Engineering class card reader skips those lines instead of reading them as notes, and markdown, draw.io and whiteboard render them back; code formats do not yet.

To decide: whether the concept is a node or a fact on each member in the graph, so rules, the story explorer's class boxes, and every format can read and write it; and whether grouping members by concept is a step of the model fidelity's guidance.
