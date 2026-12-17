# Chat bar keeps showing a failure already reported fixed

Seen 2026-12-16, session graph-fixes: the failure "base_class_model.py was changed by hand ... change 1680" was reported fixed with failure-fix.report (failure-fix.of answers state fixed), and graph.synch answers nothing waiting, yet the chat bar above the prompt still showed it with its Fix button. The person pressed Fix three times, each starting a debug session for nothing. A failure whose fix is reported fixed should leave the bar (or show as fixed, without Fix). Belongs with the chat bar work under Board's card 997752a83274.
