#!/bin/sh
# A board served from the dev lane runtime, on port 8780, talking to the dev lane cdd server (47801).
export CDD_HOME="C:/Users/jeffa/.cdd/dev" BOARD_PORT=8780 BOARD_PROJECT="C:/dev/abd-context-driven-delivery"
cd "C:/Users/jeffa/.cdd/dev/runtime/space/kanban/app" && exec node --import tsx packages/session-board/serve.ts
