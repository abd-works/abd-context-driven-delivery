---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

# Sub-epic: Publish And Release A Canvas Version <!-- id:ep-q9xvi3 -->

### Domain terms

- ++canvas version++ — one `version-N` folder of a design canvas, published as its own canvas.
- ++release++ — a canvas version kept under the release's name; numbering starts again after it.

## Examples

### design canvas versions

| version | state |
| --- | --- |
| ++version-1++ | published |
| ++version-2++ | published |
| ++version-3++ | published, kept as the release integrated-harness-flow |

## Story: Remove Older Versions When Keeping A Release <!-- id:st-hxoq29 -->

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Build Design Canvas Screens | `CanvasVersions.release(N, name)` renames the folder and removes the older versions (`versions.py`) |

#### Scenario: Keeping a release removes the versions before it <!-- id:sc-79iq9u -->

*Given* the design canvas has ++version-1++, ++version-2++ and ++version-3++ <!-- id:st-7adzts -->  
*When* the Agent keeps ++version-3++ as the release integrated-harness-flow <!-- id:st-p7b4q0 -->  
*Then* ++version-3++'s folder is renamed integrated-harness-flow <!-- id:st-w2psko -->  
  *And* ++version-1++ and ++version-2++ are removed <!-- id:st-8d50o1 -->

#### Scenario: The next version starts again from the release <!-- id:sc-vxvw0a -->

*Given* ++version-3++ was kept as the release integrated-harness-flow <!-- id:st-cqcp4i -->  
*When* the Agent starts the next canvas version <!-- id:st-pty3v0 -->  
*Then* version-1 starts as a copy of the release integrated-harness-flow <!-- id:st-qkkibt -->
