import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import '@src/kanban/board/board.css'
import { HeldCallsChannel } from '@cdd/cdd-browser-api'
import { chatOfPage } from '@cdd/cdd-shared'

import { sendWithFetch } from '@src/kanban/board/board-api'
import { BoardPage } from '@src/kanban/board/board-page'
import { BoardPageView } from '@src/kanban/board/board-page-view'

// The board's page. Files open in the guidance page's File Explorer and Content Viewer, never here. Its waits go on one
// socket to its server.
const held = new HeldCallsChannel()
const page = new BoardPage(sendWithFetch, chatOfPage(), (path, init = {}) => held.send(path, init))

// A failure nothing on the page caught still reaches the page and the chat that opened it.
const UNCAUGHT = 'An uncaught failure in the Kanban board page'
window.addEventListener('error', event => page.failures.failWith(event.error ?? event.message, UNCAUGHT))
window.addEventListener('unhandledrejection', event => page.failures.failWith(event.reason, UNCAUGHT))

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BoardPageView page={page} />
  </StrictMode>,
)
