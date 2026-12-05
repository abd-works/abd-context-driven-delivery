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
