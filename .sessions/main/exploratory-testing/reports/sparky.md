# Sparky - theme 1: a project that keeps its own patterns

Build under test: `nostalgic-mclaren-b1ae7c` (main at 0e0f0e9e4, later commits only touch session files). Sandbox `C:\dev\_et\after-1-2-1\sparky` (notes in `notes.md` there). Projects: `work/alpha` (list `stories, ddd, alpha_domain_driven`), `work/beta` (no list, its own `lern_domain_driven`), `work/broken` (own pattern with a syntax error), plus `work/legacy` (old-style object) and `work/malformed` (config that does not parse). One real cdd server on 8911 served all of them over MCP HTTP with the `X-CDD-Project` header.

## What holds

- One project's pattern never reached another: alpha cannot call `lern-domain-driven.*`, beta's `lern_domain_driven` is its own copy, and the shipped one is never served beside it. The graph does not apply another project's pattern rules either.
- A pattern module that fails to import does not take the server down. The tool list skips the folder and serves the shipped patterns.
- Concurrent first calls from three projects on a fresh server each get their own correct tool list.
- An install publishes only the patterns the project's list names, a project's own pattern under `patterns/`, and nothing from the other project.

## Defects (worst first)

1. **sparky-06** - A hook on a project's own pattern is installed into `hook-handlers.json` under its digest package name, and the hook process can never import it. The hook never runs, and the only trace is a skipped handler.
2. **sparky-01** - A broken pattern module makes every graph call of its project (`graph.practice_names`, `graph.inventory`, `graph.set_overlays`) answer a bare `SyntaxError`. The installer stops the same way, without naming the pattern. Only the server's tool list skips the folder as promised.
3. **sparky-05** - A `config.json` that does not parse makes the project's whole `tools/list` fail, built-in ping and restart included.
4. **sparky-04** - An old-style `guidelines` object that only marks patterns `disabled` is read as an empty list, so the project loses every pattern. A JSON `true` is not read as enabled.
5. **sparky-02** - A guidelines list edited while the server runs is ignored by that project's tool list, which is kept for the life of the process, but the graph uses the new list. The project works under two lists at once.
6. **sparky-07** - The hook server ignores the fallback to CDD's list. In a project with no list, every pattern hook stays off, even for patterns that project installs and serves.
7. **sparky-08** - `cdd.restart` says it runs the code as it is now. It re-reads a project pattern's markdown but keeps the module it imported first.
8. **sparky-03** - `graph.set_overlays` answers "Applied pattern overlays: X" for a pattern the project does not list, a name that is no pattern (resolved under the server's checkout), and another project's pattern folder, although none of their rules is applied.

## Confusing places

- **A project with no list:** it gets CDD's own list, so every such project is served, installed and offered `cdd_claude_mod` and `cdd_web_domain_access`, the patterns for building CDD itself. This is as CDR 0005 designs it, but it is probably not what an outside project wants. Question for the person.
- **Wrong-shaped config values:** `guidelines: "lern_domain_driven"` (a string) and a `guidelines_folder` that is missing or is a file are all ignored without a word.
- **Repeated pattern text:** the `*.instructions` text of every pattern, shipped ones included, repeats its Overview and Shared rules twice. This is outside this charter and not reported. Worth a look.
- **Installer and the default port:** with `CDD_HOME` set but no `CDD_SERVER_PORT`, an install reported the person's real dev-lane server on 47801 as "running" and left it alone. No real files changed: `~/.claude.json` holds no sandbox path. With `CDD_SERVER_PORT=8912` the install started a sandbox dev-lane server on 8913. Testers who run the installer need both variables.

## Not reached

- A real worker-process graph build (`graph_worker` with `patterns_project`) that applies a project pattern's own graph rules.
- generate and validate leaving out a practice's rule that a project pattern replaces (`SessionBrief.replaced_rules`).
- A `guidelines_folder` renamed or moved while the server runs. The folder is imported once per path, so the old classes probably stay.
- The Claude path for hooks through the cdd plugin. The install recorded `hook 0 -> 0` for the project's pattern hook.

## Where the risk still is

Everything that turns a project's own pattern into something running in another process: the hook process, the graph worker, and a restarted server. Each needs the project's package made importable, and only the graph worker does that today. The second risk is anything that holds a per-project answer for the life of the process (`McpHost._servers`, `GuidelinesFolder._classes`, imported modules) while the config and the pattern files keep changing under it.
