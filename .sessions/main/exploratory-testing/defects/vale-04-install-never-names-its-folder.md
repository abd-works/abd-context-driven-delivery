# vale-04: an install never says which IDE folder it wrote into

- **Charter:** 5, install and release. **Tester:** Vale.
- **Build:** clone of `16e09201d`.
- **Story:** register-and-install-toolsets / Choose Where To Install; no scenario covers what the install prints. The `/install` command's step 1 asks the agent to report "the line `mcp: …, cdd plugin: …, board: …`".
- **Module and class:** `scripts/install.py` `_install_toolsets` / `_install_in_full`; `harness/installation/installer.py` `Installer.install`.
- **Severity:** misleading message.

## Steps

Sandbox env as in vale-01.

1. `python scripts/install.py --from-chat <other-project> --ide Claude` from the clone.
2. `python scripts/install.py` from the clone, and again from `other-project` as its `/install` command says.
3. Read each run's output.

## Expected

The backlog item `install-leaves-a-stale-copy-of-the-release-command.md` asks that a plain install "say plainly which folder it is writing to", so that an install going to the wrong project is seen at once.

## Actual

Every run, whatever folder it wrote into, prints the same three lines and nothing naming the folder:

```
mcp: running (pid 59332, pinned C:\dev\_et\release-2\vale\cdd_home\runtime), cdd plugin: watched, cdd-board: watched, prompt-queue: watched
runtime language adapters: copied to C:\dev\_et\release-2\vale\cdd_home\runtime\.claude\language-adapters
packages: every package CDD needs is in ...\python.exe
```

So vale-01 (the checkout installed instead of the chat's project) and vale-02 (a new `.cursor` tree instead of `.claude`) both pass with exit 0 and output that looks like success. The only way to find the folder is to open `harness/installation/.install-state.json`.

## Tier that should catch it

Unit (`scripts/install_spec.py`): the install's printed lines should hold the IDE and the folder written.
