# One Model Many Formats

A model a person generates is one model, kept in more than one format: markdown, drawio, whiteboard, code. Each load of the knowledge graph reads that model in one format, and the graph shows the model exactly as that format writes it. Changing the format changes only which files the load reads.

The practice and its overlays set the graph's schema: the kinds of nodes, edges, facts and rules. The format sets where the content comes from. A load is one schema plus one format, and gives one model. Loading the same schema from two formats gives two models of one shape, so the formats can be compared node by node and fact by fact, and then reconciled.

## Stories

1. **Load a model in one format.** A graph load (read, load files, load practice roots) takes the format to read: one the caller names, else the practice's default format, else the format last used. It reads only that format's files and joins nothing across formats.
2. **Ask for the delta between two formats of one model.** Under one schema, list what each format holds that the other lacks, and what both hold but write differently (a member, an edge, a fact).
3. **Merge Formats.** An agentic action, led by AI, reads that delta, goes through each difference with the person to decide which way it goes, updates the files of one format or both under the rules of the fidelity that writes them, and loads again to confirm the delta is empty.

## Where it came from

The backlog item One Thing Is One Node In The Graph (2026-11-22). Its fix, commit 5e53d12d6 (2026-11-24), joins a class's model document and code into one node, and e87eeec84 reports where Clean Engineering's model and code differ in a heavy test of this repository. Neither lets a load choose a format, answers the delta on request, or reconciles formats. That item's full text, with its decisions and what was settled, is in git at .sessions/_backlog/one-thing-one-node-in-the-graph.md.
