# Browser helpers press a file scope that is already chosen

From Pane on card 93077b9de307: all_files and all_session_files in story_tests/files_app_browser.py press their button unconditionally, so a page opened with that choice already chosen goes back to Session files. Make them check aria-pressed first, like list_scope and _opened now do. Also: see-rules-under-node's Then still says the graph view "keeps" only the two stories, while the redesigned panel shows every story and marks the broken ones; reword the scenario when the story is next touched.
