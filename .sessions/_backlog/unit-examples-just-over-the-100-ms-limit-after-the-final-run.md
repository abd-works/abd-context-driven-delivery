# Unit examples just over the 100 ms limit after the final run

Near misses left by card 7edb1b4d70f4: mcp_host_projects_spec 105 ms, ux_spec 110-125 ms, project_story_canvas_spec 115-140 ms, service_edits_spec 110 ms, session_spec three examples at 134-136 ms (not the Odd ones robot's; the file also holds another chat's uncommitted hunks). Each is one real session-graph open per example; the fix is to share one session across the read-only examples.
