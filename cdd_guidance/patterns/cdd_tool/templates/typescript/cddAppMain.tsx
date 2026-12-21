import { createRoot } from 'react-dom/client'

import { PageApi } from '@cdd/cdd-page-api'
import { {{root}} } from './{{rootFile}}'
import { {{page}} } from './{{pageFile}}'

// The entry of the {{title}} app (CDD tool pattern): it makes the page's one way to the app's server, makes the root on it
// with the identity of each domain object the page's address names (?session=...), and draws the page once.
const api = new PageApi({ app: '{{title}}' })
const address = new URLSearchParams(window.location.search)
const app = new {{root}}({{arguments}})

createRoot(document.getElementById('root')!).render(<{{page}} app={app} />)
