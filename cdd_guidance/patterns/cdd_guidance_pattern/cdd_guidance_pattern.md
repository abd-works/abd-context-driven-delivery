## Overview

A draft for the person to correct (card 0a1680370efc). Nothing reads this folder yet: it holds no `cdd_guidance_pattern.py`, so no pattern is registered and no rules file is installed from it.

**The CDD guidance pattern** is the guidance for building guidance: a CDD tool whose domain object is a piece of guidance, a practice, a supplement or a pattern. An action is not guidance: it is run on a practice's fidelity, and its class is a `GuidanceAction` of its own, so it is left out of this pattern. The pattern builds on the CDD tool pattern ([cdd_tool.md](../cdd_tool/cdd_tool.md)), so every rule of that pattern holds for it through the base and is not written again here. What it adds is the part every piece of guidance has and a plain domain class does not: a document beside the class that holds the guidance's prose, the instructions an agent is handed, which are read from that document, and the rules, which are read from it too and are installed as a rules file, checked by the graph or judged.

The CDD patterns build on each other in this order, and each one's document says which it builds on:

| Pattern | Builds on | What it is the guidance for | Example |
|---|---|---|---|
| **CDD tool pattern** ([cdd_tool.md](../cdd_tool/cdd_tool.md)) | nothing: it comes first | Building a CDD tool: a Python domain class whose agentic operations the installer publishes as MCP tools, skills, commands, rules files and hooks, and generates TypeScript from | `Session`, `space/session` |
| **CDD guidance pattern** (this document) | the CDD tool pattern | A CDD tool whose class is a piece of guidance: its document, its instructions, its rules and their examples, its templates, and the catalogue it is registered in | the `cdd_tool` pattern itself, `CddTool` |
| **CDD practice guidance pattern** (card c7542a53935f) | the CDD guidance pattern | Guidance that is a practice: its fidelities, its formats, its schema, its node classes and node tools, and its reading of the knowledge graph | to agree on that card |
| **CDD overlay pattern** ([cdd_overlay.md](../cdd_overlay/cdd_overlay.md)) | sits beside all three | Making a CDD overlay; it says how any of the three is made | the `cdd_tool` overlay |

### Participants

The participants are in the order an agent reaches them, from the skill or MCP tool it calls down to the Python that answers. Each one that is also a participant of the CDD tool pattern says which, so that pattern's rules on it hold for it.

```
skill or MCP tool `<toolset>_instructions`  →  instructions operation  →  guidance class  →  guidance document `{slug}.md`  →  its sections and rules
```

| Participant | Example for the `cdd_tool` pattern | Built on (CDD tool pattern) | How it is made | What it is and holds |
|---|---|---|---|---|
| **Guidance class** | `class CddTool(Pattern)` in `cdd_guidance/patterns/cdd_tool/cdd_tool.py`, annotated `@agent_toolset` | Domain class | Written by hand | A sub-class of `Guidance` (through `PracticeGuidance`, `PracticeSupplement` or `Pattern`) that holds only what the code decides: its format, its folder, the values its document names, and for a pattern its graph overlay. No prose. |
| **Guidance kind** | Pattern, by `Pattern` | Shared base | Written by hand, in `harness/guidance` and `cdd_guidance/patterns/pattern.py` | The base class that says which kind of guidance it is and what every guidance of that kind shares, such as a pattern's name read from its folder. |
| **Guidance document** | `cdd_tool.md` beside the class | (new) | Written by hand | Every word of the guidance, under its headings: `## Overview`, `## Guidance`, `## Shared rules`. `Guidance.section_text` reads each section by its heading. |
| **Instructions operation** | `Guidance.instructions`, annotated `@skill @mcp @agent_instructions` | Agentic instructions | Written once, on `Guidance` | Joins the schema's guide, the Overview, the Guidance, the shared rules and the templates into the text an agent is handed. |
| **Published instructions** | MCP tool `cdd-tool_instructions`; the skill `.claude/skills/patterns-cdd-tool/`, as `patterns-cdd-architecture` is installed today | MCP tool, skill | Published by the installer | The instructions as an agent calls them. |
| **Shared rules** | `Guidance.rules`, annotated `@markdown_collection("shared rules") @rules @agent_tool` | Agentic operation | Written once, on `Guidance`; the rules themselves in the document | The rules of the `## Shared rules` section, with the header that says which files they apply to (`alwaysApply`, `globs`). |
| **Rules file** | `.claude/rules/patterns/cdd-tool.md`, as `cdd-architecture.md` is installed today | Rules file | Installed by the installer | The shared rules as the IDE loads them, by the files they apply to. |
| **Rule** | `tool-stays-thin` | (new) | Written by hand, one bullet in the document | One named bullet: what to do, then why. Either **checked**, when a graph rule decides it, or **judged**, when a judge or a person reads the places the graph lists. |
| **Graph rule** | `ToolStaysThin` in `practices/clean_engineering/rules/tool_rules.py` | Domain class | Written by hand | The code that checks a rule on the nodes its schema lists it under. Its own `requires_judge` says whether it is checked or judged. |
| **Rule example** | the failing and the repaired example of `tool-stays-thin` in `tool_rules_spec.py` | (new) | Written by hand | A failing example the rule finds and a repaired one it passes, so the rule is shown to work both ways. |
| **Markdown value** | `{{decided.tool_stays_thin}}`, filled from `CddTool.markdown_values` | Data field | Named in the document, answered by the class | A value the code holds that the document names by a marker, so it is typed in one place. |
| **Template** | none for `cdd_tool`; `templates/*-sketch.*` and the artifact templates of a practice | (new) | Written by hand | What an action fills to write an artifact of this guidance, read by `Guidance.templates` and `sketch_template`. |
| **Worked example** | `_examples/session.yaml`, `_examples/tool-areas-validated.md` | (new) | Written by hand | The guidance applied to real code, which a person reads to see what the guidance means. |
| **Catalogue** | `REGISTERED_PATTERNS`, registered from `cdd_guidance/patterns/__init__.py` | Fixed piece | Written once in `harness` | Where a kind of guidance is registered so the framework offers it without naming it: `PRACTICE_CATALOGUE` for practices and supplements, `REGISTERED_PATTERNS` for patterns. |

---

## Shared rules

```yaml
alwaysApply: false
globs: "cdd_guidance/**/*.py,cdd_guidance/**/*.md,harness/guidance/**/*.py"
```

Whenever you create, alter or delete a practice, a supplement or a pattern, its document, its rules or its rule examples. Follow these rules, and the rules of the CDD tool pattern, which hold for every guidance class as a domain class.

A draft: each rule says whether it is meant to be checked by the graph or judged, so the person can say which are worth building first.

### The class and its document

- **`guidance-has-its-document`** — Keep every guidance class beside its `{slug}.md`, with `## Overview`, `## Guidance` and `## Shared rules`. The class reads each section by its heading, so a missing document or section leaves the agent's instructions and the rules with nothing in them. Checked.
- **`prose-lives-in-the-document`** — Write every word of the guidance in its document, and keep the class to what the code decides: no instructions written as members or long docstrings, no prose copied from another guidance's document. Prose kept in two places is changed in one and goes stale in the other. Judged, with the graph listing each guidance class whose own members return text.
- **`values-typed-once`** — Name a value the code holds, such as a limit a check reads or whether a rule is checked, by a marker in the document (`{{name}}`) that the class answers from `markdown_values`. A number typed in the document as well as the code drifts the first time one of them changes. Judged.

### Rules

- **`rules-are-named-bullets`** — Write each rule as one named bullet, `` **`slug`** — what to do. Why. ``, under a heading of the `## Shared rules` section. The rules file, the validate action and the graph find a rule by its slug, so a rule written as plain prose is never checked or reported. Checked.
- **`rule-says-checked-or-judged`** — End each rule that has a graph rule with its marker, `{{decided.<rule>}}`, filled from the graph rule's own `requires_judge`, and never type "Checked" or "Judged" by hand. A rule whose words say checked while a judge decides it tells the person a fault is caught that nothing catches. Checked.
- **`checked-rule-has-both-examples`** — Give every graph rule a failing example it finds and a repaired example it passes, beside the rule. A rule tested only on code that breaks it may report every node, and one tested only on clean code may report none. Checked.
- **`rules-apply-by-path`** — Start the `## Shared rules` section with the header that says which files the rules apply to (`alwaysApply`, `globs`). Without it the installed rules file is loaded for every file, or for none. Checked.

### Registered, installed, never edited

- **`registered-in-its-catalogue`** — Register each guidance class in its kind's catalogue from its package's `__init__.py`, and name a pattern by its folder. A guidance that is not registered is never offered, and one found by a loader of its own is a second way in that goes wrong without notice. Checked.
- **`installed-files-come-from-the-document`** — Change a skill, an instructions tool or a rules file by changing the guidance's document or class and installing again, never by editing what was installed. The next install writes over a hand edit. Judged: this is the CDD tool pattern's rule on generated files, said once more for the files guidance installs.
