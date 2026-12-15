---
fidelity: [specification]
artifact: [story-scenarios]
format: md
section: body
---

## Story: Update CDD

### Domain terms

- ++version badge++ — the version of CDD the chat runs, such as v0.1, coloured by how it stands against the latest release, with a summary on hover (`harness/chat-ui/pane/hooks/health/cdd-version-view.tsx`, `cdd-version-client.ts`).
- ++CDD version++ — the version the cdd server runs, read from its checkout's `pyproject.toml`, against the latest release tag on origin, and how the two stand: current, behind patch, behind minor, behind major or unknown (`harness/release/cdd_version.py` *CddVersion*, `cdd-version.check`, `cdd-version.read`).
- ++update++ — pull the latest release and install CDD again, which the chat runs as `/harness:installation:install-latest` (`Installer.install_latest`), listing its steps and ticking each off as `scripts/install.py` reports it.

### Evidence

| Source | Note |
|--------|------|
| `.context/story-map.md`, Update CDD | Requested 2026-12-07, the chat bar's Update; replaces Update CDD From Chat Bar and Display CDD Version Badge, whose scenarios move here |
| Display CDD Version Badge (map at 78c00ad13) | Observed: green when current, yellow behind, red a major version behind, grey when never fetched, summary on hover |
| Update CDD From Chat Bar (map at 5a3313a68^) | Observed: pressing the badge asks to update and reinstall; the chat lists the steps and ticks each off; the badge reads the version again once the turn ends |
| `harness/chat-ui/pane/hooks/health/cdd-version-client.ts` | Observed: `STANDING_COLOURS`; `updateToLatest` puts `/harness:installation:install-latest` in the prompt box for the Person to send; `readVersionAfterTurn`; a version not read leaves the badge grey with the reason on hover |
| `harness/release/cdd_version.py` `summary` | the words on hover |
| `harness/chat-ui/pane/hooks/error-display/failure-client.ts` `promptCommand` | Observed: a command that cannot go in the prompt box is shown as a failure |

#### Scenario: Update to the latest release and reinstall

*Given* the chat's ++CDD version++ is 0.1 and the latest release on origin is v0.2  
  *And* the ++version badge++ shows v0.1 in yellow  
*When* the Person asks to ++update++ CDD and confirms Update and reinstall  
*Then* the prompt box holds `/harness:installation:install-latest` for the Person to send  
*When* the Person sends it  
*Then* the chat lists the update's steps and ticks each off as it finishes  
  *And* once the chat's turn ends the version badge shows v0.2 in green, saying CDD v0.2 is the latest release.

#### Scenario: Cancel the update

*Given* the ++version badge++ shows v0.1 in yellow, behind the v0.2 release  
*When* the Person asks to ++update++ CDD and cancels  
*Then* the prompt box holds nothing new  
  *And* the version badge still shows v0.1 in yellow

#### Scenario Outline: The version badge shows how the chat's version stands against the latest release

*Given* the chat's ++CDD version++ is {running} and the latest release on origin is {latest}  
*When* the Person opens a chat on the repository  
*Then* the ++version badge++ shows v{running} in {colour}  
  *And* hovering it says {summary}

##### Examples

| running | latest | colour | summary |
| --- | --- | --- | --- |
| 0.2 | v0.2 | green | CDD v0.2 is the latest release. |
| 0.2.0 | v0.2.1 | yellow | CDD v0.2.0 is behind the v0.2.1 release, a patch update. Press to update and reinstall. |
| 0.1 | v0.2 | yellow | CDD v0.1 is behind the v0.2 release, a minor update. Press to update and reinstall. |
| 0.2 | v1.0 | red | CDD v0.2 is behind the v1.0 release, a major update. Press to update and reinstall. |

#### Scenario: Show the version grey when no release was ever fetched

*Given* the chat's ++CDD version++ is 0.2  
  *But* no release tag was ever fetched from origin, which cannot be reached  
*When* the Person opens a chat on the repository  
*Then* the ++version badge++ shows v0.2 in grey  
  *And* hovering it says the latest release on origin is unknown, with the reason the fetch gave

#### Scenario: Show the version as not read while cdd does not answer

*Given* the ++cdd server++ does not answer  
*When* the Person opens a chat on the repository  
*Then* the ++version badge++ shows v– in grey  
  *And* hovering it says The CDD version is not read yet, with the reason the call gave

#### Scenario: Say why the update did not go in the prompt box

*Given* the ++version badge++ shows v0.1 in yellow, behind the v0.2 release  
*When* the Person asks to ++update++ CDD, confirms Update and reinstall, and the prompt box refuses the command  
*Then* the failure icon shows the failure "/harness:installation:install-latest could not go in the prompt box", with the reason it gave and the context "Pressing the button that puts /harness:installation:install-latest in the prompt box"
