# A checked rule for node views that send around EditSending

From the review of 09bdbbff112a (706cb2a30): the CDD architecture rule node-edits-drawn-at-once is judged only, because cdd_guidance/patterns/cdd_architecture/access_facts.py classifies files by name (routes, node, adapters, toolsets) and records no fact for a .tsx view that calls an edit tool or graph.batch outside EditSending.sent. Add a view file kind and that fact, so validate can check the rule (a heuristic), then turn the rule into a checked one.
