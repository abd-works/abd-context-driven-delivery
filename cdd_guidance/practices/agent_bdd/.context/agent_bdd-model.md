# cdd_guidance/practices/agent_bdd

*AgentBdd* is the practice for specs that drive a real agent and judge what it did. It is a BDD practice: its class subclasses *Bdd*, so it works at BDD's fidelities, reads them from BDD's document where its own has no Fidelities section, and in a knowledge graph that holds BDD shares BDD's reading and formats. Its generate output gives BDD's Overview and Guidance.

- **Purpose:** Test agent behaviour end to end against a real agent, so a spec fails when the agent would actually do the wrong thing.
- **Seam (terms):** AgentBdd
- **Dependencies (one-way):** harness/agent_tools, harness/guidance, harness/installation, cdd_guidance/practices/bdd

## AgentBdd : Bdd <!-- id:cl-92rfl1 -->

The agent BDD practice: mamba specs that drive a real agent, at BDD's fidelities.

+ AgentBdd(format: str = 'python', fidelity: str | None = '')
------
+ catalog_card: dict
	// its own name and slug on the catalog, Agent BDD and agent-bdd, never BDD's
----
+ generate_output(): str
+ bdd_guidance: str
	// BDD's Overview and Guidance, read from the document of the practice it builds on
---<<builds on>>--> Bdd
