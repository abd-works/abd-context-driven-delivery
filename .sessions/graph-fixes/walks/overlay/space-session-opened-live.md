# clean_engineering > space > session on the live app, cdd_tool overlay on

Live app http://127.0.0.1:6173 (dev lane, port 47801, restarted 23:28:08 on 2026-12-18 at 9bf6c3029, holding 61befa973).
Panel as the person left it: Implementation only, Stories, UX and CE on, All files, Cdd tool on. Read in the robot's own tab, 23:31.
Screenshot: space-session-opened-live.jpg.

## What the pane draws (labels in order, entries of no interest left out)

```
clean_engineering
  CDD annotations                (closed; 11 annotations: @data_field @idempotent @mcp @agent_tool @noSessionLog @long_call @skill @agent_instructions @waits_for_news @command @subAgent)
  harness
  scripts
  space
    ...
    session
      app, comments, files, practices, spec_support, validation   (packages and modules)
      AreaFiles ... CallSessions                                   (the package's classes, as before)
      space.session                       CddDomainModule
        refines
        FixSending                        CddDomainClass
        Session                           CddDomainClass
          close, choose_workpath, show    CddAgenticOperation
            show > annotations, refines, session.show (CddMcpTool), returns
          refines                         (the Python class Session)
          Session                         CddGeneratedModel
            generatedFrom, fields, SessionAdapter (CddGeneratedAdapter), SessionClientGenerated (CddGeneratedClient), mirrors
          SessionFileTools, SessionGuidanceTools, SessionTestTierTools, SessionFilterTools, SessionLogTools, SessionDecisionTools, SessionExplorer   CddSharedBase
          baseClass
          name, session_file_from_project, title, repo_name, branch, is_repository, root, scope, parent, workpath_from_checkout, own_practices, latest_handoff   CddDataField
        Sessions                          CddDomainClass
      invokes, dependsOn, metrics
```

## Times (graph-branch calls, read in the page)

- Opening space.session: 1.07 s. Opening Session under it: 0.44 s. Opening show: 0.41 s. Opening the generated model Session: 0.35 s.
- Before the fix (23:20, same tab): the server's graph_trees answer already held space.session (entry 147 of 163 under session), and the page drew nothing of it: the base ExplorerTrees.keptTo kept entries to the types the selection shows, by name, and no Cdd type was among them.
