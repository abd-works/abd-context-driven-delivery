# Global robot instructions

What every robot of every project follows: CDD's own instructions and gotchas.

- Give every new operation the band or another chat calls over MCP the `@mcp` mark as well as `@agent_tool`: without it the server never serves the tool, and unit specs, which call the class directly, still pass.
- Keep domain decisions in Python and let a Claude Code mod only draw and send: a rule written in the band cannot be tested by the Python specs or reached by other chats.
- Read a card's steps before working it and go on from the first step not done: a previous robot's findings and decisions are written there.
- Name in your report every heavy and e2e spec your change touches, and run none yourself: the lead runs them once, so robots do not compete for the one machine.
- Leave the cdd server, the plugin reload and repins to the lead: a restart under another robot cuts its tool calls off.
