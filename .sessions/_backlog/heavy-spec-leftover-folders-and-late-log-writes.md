# Heavy spec leftover folders and late log writes

Level 5, found by Lock on 2026-12-19 (card f894abe55676).
- mcp_server_host_heavy_spec's run folder sometimes can't be removed. Its cdd home's server.log and server-faults.log are left marked for deletion, held by a process a non-elevated scan can't open (Defender, osqueryd or the search indexer). Folders: cdd-run-88f4, ea8c, 7101. When this happens test.ps1 exits 1 even though every example passed. Seven older cdd-run-* folders are still in %TEMP%: 05cf, 81b8, 87ab, 952a, b9a0, c12f, e669.
- mcp_host_heavy_spec prints a FileNotFoundError under "session log lines could not be written": something writes to a session log after the spec has removed its project (cdd-s-mcp-host-first-*). The example still passes.
- mcp_server_host_heavy_spec leaves 28 folders (cdd-import-check and the cdd-s-chat-* folders that ChatProbe.run makes and never removes). test.ps1 removes them.
