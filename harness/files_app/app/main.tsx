import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

import { FilesApi } from './files/files-api'
import { FilesLink } from '../../../space/guidance_panel/app/shared/files/files-link'
import { FilesPage } from '../../../space/guidance_panel/app/shared/files/files-page'
import { FilesFailureView, FilesPageView } from './files/files-page-view'
import { PageLook } from '../../../space/guidance_panel/app/shared/page-look'
import './files.css'

// The page shows what its link names (files/files-link.ts), as the chat bar's files button and session name open it.
const page = new FilesPage(new FilesApi(), new FilesLink(window.location.search))
const look = new PageLook('files-theme', 'engineering', failure => page.notices.fail(failure, "The Files app's look"))
look.wearKept()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <FilesFailureView page={page}>
      <FilesPageView page={page} look={look} />
    </FilesFailureView>
  </StrictMode>,
)
