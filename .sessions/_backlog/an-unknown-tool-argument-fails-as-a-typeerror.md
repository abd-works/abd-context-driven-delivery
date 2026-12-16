# An unknown tool argument fails as a TypeError

Seen in ~/.cdd/server.log on 2026-12-16: "MCP tool graph.return_nodes failed: TypeError: GraphExplorer.return_nodes() got an unexpected keyword argument 'practice'" (a chat passed practice outside filter). The MCP layer should refuse an argument a tool does not take, naming it and the arguments the tool does take, for every tool, instead of letting the call fail inside the domain with a TypeError.
