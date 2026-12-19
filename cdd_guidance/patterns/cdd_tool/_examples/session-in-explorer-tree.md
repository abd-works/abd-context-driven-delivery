# Session in the Knowledge Graph's tree, with the cdd_tool overlay

What the Clean Engineering tree answers (`graph.explorer_trees`, then `graph.explorer_branch` as each entry is opened) for this repository's `space/session`, `harness/installation`, `harness/mcp`, `harness/annotations`, `harness/agent_tools` and `panel/apps/guidance_panel`, read with the overlay chosen, on card c966afbaeaa2 (commits 60ce08a43, 193a11440). Read it beside [session-tree.md](session-tree.md). Each line is an entry, its label and its node type; an entry that ends in `[kind]` is a link to a node drawn elsewhere. The links every node carries back to the Clean Engineering node it refines, its annotations and its parameters, and the way back of each owned node, are left out here; the tree shows them. A long list of links ends in "… and N more".

How the hierarchy is reached:

- The domain module stands under the package or module it refines (`refinedBy`, the way back of `refines`): opening `space/session` shows its classes and packages as without the overlay, and `space.session` after them.
- The app stands under its folder's package the same way, and each installer under the class it refines (`Installer` under `Installer`, `McpInstallation` under `McpInstallation`, and the 10 others).
- The CDD annotations are an area of their own at the top of the tree.
- Everything below a root is placed by the `owns:` ends the overlay's schema names.

Time, on the same read (6 folders, about 330 files): the trees, overlay off 140 ms, on 207 ms the first time and 30 ms after; opening `space/session` 16 ms off, 18 ms on. Choosing the overlay on that graph (`graph.set_overlays`) took 16 s, once.

```
space  (Package)
  session  (Module)
    … its classes and packages, as without the overlay
    space.session  (CddDomainModule)
      FixSending  (CddDomainClass)  … as Session below
      Session  (CddDomainClass)
        name, session_file_from_project, title, repo_name, branch, is_repository, root, scope, parent, workpath_from_checkout, own_practices, latest_handoff  (CddDataField, 12 of them)
        close  (CddAgenticOperation)
          session.close  (CddMcpTool)
          /close-session  (CddCommand)
        choose_workpath  (CddAgenticOperation)
          session.choose_workpath  (CddMcpTool)
          Session  (CddDomainClass)  [returns]
        show  (CddAgenticOperation)
          session.show  (CddMcpTool)
          Session  (CddDomainClass)  [returns]
        Session  (CddGeneratedModel)
          SessionAdapter  (CddGeneratedAdapter)
            sessionRoutes  (CddGeneratedRoutes)
              SessionAdapter  (CddGeneratedAdapter)  [runs]
              answer  (CddAppServer)  [servedBy]
            Session  (CddGeneratedModel)  [baseClass]
            session.all_files  (CddMcpTool)  [calls]
            session.read_file  (CddMcpTool)  [calls]
            session.write_file  (CddMcpTool)  [calls]
            … and 51 more
          SessionClientGenerated  (CddGeneratedClient)
            useSession  (CddGeneratedViewState)
              SessionClientGenerated  (CddGeneratedClient)  [reads]
            SessionViewGenerated  (CddGeneratedView)
              SessionClientGenerated  (CddGeneratedClient)  [shows]
              useSession  (CddGeneratedViewState)  [uses]
            Session  (CddGeneratedModel)  [baseClass]
            sessionRoutes  (CddGeneratedRoutes)  [postsTo]
            SessionEdits  (CddGeneratedEdits)
              session.all_files  (CddMcpTool)  [names]
              session.read_file  (CddMcpTool)  [names]
              session.write_file  (CddMcpTool)  [names]
              … and 47 more
          Session  (CddDomainClass)  [mirrors]
          name  (CddDataField)  [fields]
          session_file_from_project  (CddDataField)  [fields]
          title  (CddDataField)  [fields]
          repo_name  (CddDataField)  [fields]
          branch  (CddDataField)  [fields]
          is_repository  (CddDataField)  [fields]
          root  (CddDataField)  [fields]
          scope  (CddDataField)  [fields]
          parent  (CddDataField)  [fields]
          workpath_from_checkout  (CddDataField)  [fields]
          own_practices  (CddDataField)  [fields]
          latest_handoff  (CddDataField)  [fields]
        SessionFileTools  (CddSharedBase)
          all_files  (CddAgenticOperation)
            session.all_files  (CddMcpTool)
            FileEntry  (OoadClass)  [returns]
          read_file  (CddAgenticOperation)
            session.read_file  (CddMcpTool)
            FileText  (OoadClass)  [returns]
          write_file  (CddAgenticOperation)
            session.write_file  (CddMcpTool)
            FileText  (OoadClass)  [returns]
          delete_file  (CddAgenticOperation)
            session.delete_file  (CddMcpTool)
          check_changed_artifact  (CddAgenticOperation)
            session.check_changed_artifact  (CddMcpTool)
            ChangedArtifact  (OoadClass)  [returns]
          hand_edit_refusal  (CddAgenticOperation)
            session.hand_edit_refusal  (CddMcpTool)
          file  (CddAgenticOperation)
            session.file  (CddMcpTool)
            SessionFile  (OoadClass)  [returns]
          add_to_chat_context  (CddAgenticOperation)
            session.add_to_chat_context  (CddMcpTool)
          reveal_file  (CddAgenticOperation)
            session.reveal_file  (CddMcpTool)
            FolderEntry  (OoadClass)  [returns]
          diagram_link  (CddAgenticOperation)
            session.diagram_link  (CddMcpTool)
            LinkedFile  (OoadClass)  [returns]
          page_files_folder  (CddAgenticOperation)
            session.page_files_folder  (CddMcpTool)
          choose_folder  (CddAgenticOperation)
            session.choose_folder  (CddMcpTool)
          listed_files  (CddAgenticOperation)
            session.listed_files  (CddMcpTool)
            ListedFiles  (OoadClass)  [returns]
        SessionExplorer  (CddSharedBase)  … 10 agentic operations, each with what it publishes
        SessionGuidanceTools  (CddSharedBase)  … 7 agentic operations, each with what it publishes
        SessionTestTierTools  (CddSharedBase)  … 1 agentic operations, each with what it publishes
        SessionFilterTools  (CddSharedBase)  … 9 agentic operations, each with what it publishes
        SessionLogTools  (CddSharedBase)  … 7 agentic operations, each with what it publishes
        SessionDecisionTools  (CddSharedBase)  … 4 agentic operations, each with what it publishes
      Sessions  (CddDomainClass)  … as Session above

CDD annotations  (Area, at the top of the tree)
  @skill  (CddAnnotation)
  @command  (CddAnnotation)
  @mcp  (CddAnnotation)
  @agent_tool  (CddAnnotation)
  @data_field  (CddAnnotation)
  @idempotent  (CddAnnotation)
  @noSessionLog  (CddAnnotation)
  @waits_for_news  (CddAnnotation)
  @long_call  (CddAnnotation)
  @agent_instructions  (CddAnnotation)
  @subAgent  (CddAnnotation)

panel/apps/guidance_panel  (Package)
  … its classes and packages, as without the overlay
  panel.apps.guidance_panel  (CddApp)
    GuidancePanel  (CddAppRoot)
      SessionClientGenerated  (CddGeneratedClient)  [instantiates]
    SessionPatterns  (CddAppRoot)
      SessionClientGenerated  (CddGeneratedClient)  [instantiates]
    FilesPage  (CddAppRoot)
      SessionClientGenerated  (CddGeneratedClient)  [instantiates]
    SessionComments  (CddAppRoot)
      FileCommentsClientGenerated  (CddGeneratedClient)  [instantiates]
    answer  (CddAppServer)
      fileManagerRoutes  (CddGeneratedRoutes)  [serves]
      sessionsRoutes  (CddGeneratedRoutes)  [serves]
      fileCommentsRoutes  (CddGeneratedRoutes)  [serves]
      fixSendingRoutes  (CddGeneratedRoutes)  [serves]
      practiceSessionOutputRoutes  (CddGeneratedRoutes)  [serves]
      sessionRoutes  (CddGeneratedRoutes)  [serves]
```

## Where it differs from session-tree.md

- **Order under the domain class.** Data fields, then the class's own operations, then the generated model, then the shared bases; session-tree.md draws shared bases, data fields, operations, then what is generated.
- **The domain module holds three domain classes,** `FixSending`, `Session` and `Sessions`, since all three are annotated `@agent_toolset` in `space/session`.
- **No page under the app.** `GuidancePage` is not typed as the app's page in this read, so `SessionViewGenerated` shows no `drawnBy`; and the app has four roots (`GuidancePanel`, `SessionPatterns`, `FilesPage`, `SessionComments`) where the schema says one.
- **No `testedBy`.** The story link is on the Stories side and is not drawn in the Clean Engineering tree.
- **No base components.** `CddConnection`, `ReadOnlyField` and `OperationForm` are not typed, so `through` and `composes` show nothing (an open point).
