# Crate-04: A CDD_HOME left serving a checkout that has since been deleted makes every install crash with "NotADirectoryError: [WinError 267]"

- **Title** - When the cdd home's `runtime.json` is in `checkout` mode (left by `--serve-from-checkout`) and that checkout's folder is gone, a plain install writes every file, then fails while starting the cdd server with a raw `NotADirectoryError: [WinError 267] The directory name is invalid` traceback that names neither the home nor the missing folder; nothing repairs it, and the diagnosis of the install is never recorded.
- **Charter** - 6, Install publishes what changed. Card d9b0de98af19.
- **Tester** - Crate
- **Story** - Register and install toolsets / Serve CDD code in lanes / Install into the lane of the checkout. No scenario covers a home whose served checkout no longer exists (the dev lane has `return_to_main_when_feature_gone`; the stable lane and checkout mode have nothing).
- **Module and class** - `harness/mcp/mcp_daemon.py` *ServedCheckout.keep_pinned_current* (leaves a `checkout`-mode home alone) and *ensure*; `harness/process/server_daemon.py` *ServerDaemon._started* / *spawn*, which runs the server with `cwd` the vanished `source`; `harness/mcp/cdd_home.py` *CddHome.source*.
- **Severity** - blocks work

## Steps

Sandbox `C:\dev\_hardening\every-view\install`, env from its `env.sh` (USERPROFILE, HOME, APPDATA, LOCALAPPDATA into the sandbox, PYTHONUTF8=1).

1. A home `cdd-home-stale` holding only this `runtime.json` (as `--serve-from-checkout` leaves it, for a worktree since removed):
   ```json
   {"source": "C:\\dev\\_hardening\\every-view\\install\\gone-checkout", "mode": "checkout",
    "python": "C:\\dev\\abd-context-driven-delivery\\.venv\\Scripts\\python.exe"}
   ```
2. `CDD_HOME=...\cdd-home-stale CDD_SERVER_PORT=9605 python scripts/install.py --ide Claude --path ...\stale-proj\.claude` from a checkout at 834b670f4.

## Expected

The install says the home serves `gone-checkout`, which no longer exists, and either serves this checkout instead (pins it, as an install into an empty home does) or stops before writing anything with a message saying to run `--pin-runtime` or `--serve-from-checkout` from a checkout that exists. Exit 2 or similar, no traceback.

## Actual

Exit 1. The skills, rules and commands are all written (79 skills), then:

```
  File "...\harness\mcp\mcp_server.py", line 310, in ensure_running
    lines.append(f"mcp: {self.served.ensure()}")
  File "...\harness\process\server_daemon.py", line 127, in _started
    started = self.spawn()
  File "...\harness\process\process.py", line 258, in _start_breaking_away
    return subprocess.Popen(
NotADirectoryError: [WinError 267] The directory name is invalid
```

No server starts, `diagnostics.json` gets no entry for the run, and running the install again fails the same way.

## Tier that should catch it

Heavy: an install with a CDD_HOME whose `runtime.json` names a checkout-mode source that does not exist. Unit: *ServedCheckout.keep_pinned_current* (or *ensure*) with a fake home whose source is missing. No spec gives the home a missing source.

## Triage (Wrench, card 040b4f812c35)

- **Status** - confirmed (by cause; the exact WinError 267 needs the stable lane, which a linked worktree does not install into). From a worktree the install goes to the dev lane, so I gave the dev lane's home a checkout-mode `runtime.json` naming a missing folder; at 834b670f4 nothing checks it before the install writes every file and starts the server from that `source`.
- **Severity** - blocks work, as reported.
- **Fix** (in my area, `scripts/install.py`): a full install first asks whether the home serves a checkout on disk that no longer exists (*_served_checkout_gone*), and if so stops before writing anything, exit 2 (the refused exit), with `not installed: the cdd home <home> serves the checkout <gone>, which no longer exists; serve a checkout that exists by running python scripts/install.py --pin-runtime or --serve-from-checkout from it, then install again`. `--pin-runtime` and `--serve-from-checkout` themselves are not stopped, so the repair the message names works.
- **Verified for real** - the dev-lane home pointing at `gone-checkout`: exit 2, that one line, the project folder left empty. Then `--serve-from-checkout` from the worktree: exit 0, the home serving the worktree, server running (stopped afterwards).
- **Not fixed here** - *ServedCheckout.ensure* / *ServerDaemon* (harness/mcp, harness/process, outside my area) still start a server with a missing `cwd` when reached another way, such as a chat's `cdd_restart`; a check there belongs to whoever owns harness/mcp.
- **Test** - `scripts/install_spec.py`, "an install whose cdd home serves a checkout that no longer exists".
