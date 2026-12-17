---
description: "Every code and test change follows the CDD architecture: the domain in Python, one way to load, save and render, generated clients and views, shared view behaviour on the base node, tests through the same seams."
alwaysApply: true
---

# CDD Architecture Is Followed For All Code And Tests

Follow the **CDD architecture** for every piece of code and every test you write or change, in any language: `cdd_guidance/patterns/cdd_architecture/cdd_architecture.md`, whose shared rules are installed beside this file as the CDD architecture pattern rules. It is not one pattern among several to pick from; it is how every part of this solution is built, so a change that ignores it builds a second way of doing something the solution already does in one place, and the two drift apart.

Before you write code or a test, name the components of the architecture the change touches and work through them:

- **The domain decides, in Python.** Every rule, state and decision lives on the practice's domain class, and the change starts there. A rule kept in a view, a page or a script is lost to the agent's tools and to every other door.
- **One way to load, save and render.** A model comes from the practice's reading of the knowledge graph and changes only through node edits and the practice's formats. A second parse or a hand write of a model file goes stale or is undone by the next render.
- **Clients and views come from the domain.** The installer generates each object's client and views from the annotated Python; an application adds only what that one application needs on top. Never write a client by hand or call a tool by name around the generated client.
- **Behaviour every view shares lives on the base.** What every node view does alike, such as drawing an edit the moment it is sent and saying Saving, Saved or why not, belongs on the base node view and client where the base node lives (`harness/graph`), so a new view gets it with no code of its own. Writing it again in one app makes that app say something different from every other.
- **Tests go through the same seams.** A domain class keeps its own Mamba spec, a story test drives the domain through its tools, and a view test drives the view through its generated client. A test that reaches past the seam it tests passes after the seam breaks.

**When the architecture does not cover the case, change the architecture first.** Write the missing part into the pattern's document and its drawing, agree it, then write the code. Code that works around the architecture leaves the next change with two ways to choose between and no rule saying which is right.
