---
name: validate
description: >-
  Check artifacts against rules.
---

Check artifacts against rules.
rule: the name of one rule to check, such as verb-noun-format. A name none of the listed guidance checks is refused. Omit it to walk each guidance's rules.
graph: true for the session's graph (graph.json in the session's own folder, created for the session and loaded
when it is missing), or path(s) to graph_return_nodes JSON
or a saved graph.json. When set, append a graph-rule report for each guidance's practice and still run AI validation.
paths: the files or folders being edited, named from the project's root or absolute (e.g. src/my-paradise/order.ts).
For graph-backed guidance, the session's graph is refreshed with exactly these files as they are now and its rules
run on them; the saved graph is not read or rebuilt. A path that is not there, or not under the session's root, is refused.
With no paths and no graph file, the folders holding the fidelity's written output are checked, narrowed to what the
session's areas hold once it has areas; when they hold none of them, the call is refused. A graph rule of scope
all runs over the whole working copy whatever paths are given, and what it finds outside them is reported, marked.
judge_all: true to run the judged pass, which lists for the judge the candidates of the judged rules of scope all,
over the whole working copy. Without it those rules list their candidates inside paths only; checked rules run on
every validate.
edited_only: true to check paths alone, as the check after each edit does: the session's graph refreshes just
them as it stands, without reading the whole working copy first, so a rule of scope all compares them only with
what the graph already holds. judge_all still reads the whole.
whole: true to check everything the fidelity has written in the repository, though the session has areas. Set it
only when the person asks for the whole repository, since another part of it is another session's work.

guidance: the slugs you type, such as stories, clean-engineering-model, or bdd-behavior. A list runs this action once per slug. A module:Class ref is that slug after lookup. Any other string is text this action runs once.

If you are using an active agent queuing system or agent workflow, queue these instructions using that tool (for example /queue "these instructions").

Use MCP tool: `validate.validate(guidance: 'GuidanceArg', rule: 'str | None' = None, graph: 'bool | str | list[str] | None' = None, paths: 'list[str] | None' = None, judge_all: 'bool' = False, edited_only: 'bool' = False, whole: 'bool' = False)`

<!-- Written by the CDD installer: the next install or /clean replaces or removes this file. -->
