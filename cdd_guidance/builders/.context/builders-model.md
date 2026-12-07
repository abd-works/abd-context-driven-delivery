# cdd_guidance/builders

A *Builder* is guidance for building a new part of CDD; *CreateAgentToolset* is its one builder; a new practice is built with the CDD architecture pattern.

- **Purpose:** Start every new toolset from the same templates, so it installs and runs with the existing actions on its first try.
- **Seam (terms):** Builder, CreateAgentToolset
- **Dependencies (one-way):** harness/agent_tools, harness/guidance

## Builder : PracticeGuidance <!-- id:cl-z1dlc5 -->

Guidance for building a new part of CDD, such as a toolset or a practice; it works from the repository's root rather than a practice folder.

------
+ default_workspace_folder: str
----

## CreateAgentToolset : Builder <!-- id:cl-33poqf -->

Scaffold a new agent toolset: an @agent_toolset class with @agent_tool and @agent_instructions operations.

------
----

