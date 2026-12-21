## Overview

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

## Guidance

Build a piece of guidance through the overlay node tools, in the order below, and read it with the overlay on before you report it. A guidance written by hand misses the formats and checks the tools keep, and nothing tells you so.

### Building a piece of guidance

1. **The class.** Write the guidance class in its folder, a sub-class of its kind (`PracticeGuidance`, `PracticeSupplement` or `Pattern`), annotated `@agent_toolset`. A pattern is made by `cdd-overlay.new_cdd_overlay_pattern_class`, and names the patterns it builds on in `builds_on`, as this pattern names `cdd_tool`.
2. **The document.** Make it with `cdd-overlay.new_cdd_overlay_document`, then add each section with `cdd-overlay-document.new_cdd_overlay_section` and each subsection with `cdd-overlay-section.new_cdd_overlay_section`, in the order an agent reads them. Change a section with `cdd-overlay-section.edit_text`, never by rewriting the file, because the instructions and the rules are read from it by heading.
3. **The rules.** Make each graph rule with `cdd-practice-overlay.new_cdd_overlay_rule`, list it on the node types it checks with `cdd-overlay-node-type.add_to_rules`, and give it a failing and a repaired example in the spec beside it. Name it once, as a bullet under `## Shared rules`.
4. **Register and install.** Register the class from its package's `__init__.py` in its kind's catalogue, then install, which publishes the instructions, the skill and the rules file.
5. **Read it with the overlay on.** A graph with `cdd_guidance_pattern` among its overlays types the guidance class, its document, its sections, its named rules, its templates and its worked examples; validate then reports each rule's findings.

### Rules proposed, not built yet

These were drafted for this pattern and are not built: no graph rule checks them and no bullet names them as rules yet. Each says what it would ask for, so the person can choose which to build next.

- Prose lives in the document: every word of the guidance is in its document, and the class keeps only what the code decides.
- Values are typed once: a value the code holds is named in the document by a marker (`{{name}}`) the class answers from `markdown_values`.
- A rule says whether it is checked or judged, from its graph rule's own `requires_judge`, never typed by hand.
- Every graph rule has a failing example it finds and a repaired example it passes, beside the rule.
- The `## Shared rules` section starts with the header that says which files the rules apply to (`alwaysApply`, `globs`).
- Each guidance class is registered in its kind's catalogue from its package's `__init__.py`.
- A skill, an instructions tool or a rules file is changed by changing the document or the class and installing again, never by editing what was installed.

## Shared rules

```yaml
alwaysApply: false
globs: "cdd_guidance/**/*.py,cdd_guidance/**/*.md,harness/guidance/**/*.py"
```

Whenever you create, alter or delete a practice, a supplement or a pattern, its document or its rules. Follow these rules, and the rules of the CDD tool pattern ([cdd_tool.md](../cdd_tool/cdd_tool.md)), which hold for every guidance class as a domain class. The graph checks each of them when `cdd_guidance_pattern` is among the overlays.

### The class and its document

- **`guidance-has-document`** — Keep every guidance class beside its `{slug}.md`, in the same folder. The instructions an agent is handed and the rules file the installer writes are both read from that document, so guidance without one hands over nothing.
- **`document-has-overview-and-shared-rules`** — Give every guidance document an `## Overview` and a `## Shared rules` section. The instructions are joined from the Overview and the rules from Shared rules, so a document missing either hands over less than it says.

### Rules

- **`rule-named-once`** — Name each rule once in its document, as one bullet `` **`slug`** — what to do. Why. ``. A rule named twice has two texts, and an agent follows whichever it reads first.
