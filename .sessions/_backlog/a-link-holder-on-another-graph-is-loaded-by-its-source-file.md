# A link holder on another graph is loaded by its source file

ReachingLink.holder_named_by_tools (card 0552133a9486, acb28c630) loads a renamed or moved story's link holder by the file its tools name it by only when the holder is on the session's graph; on another graph it still loads by the source file, which raised StoryNodeNotFound for a thin-slice increment before the fix. Never seen failing there.
