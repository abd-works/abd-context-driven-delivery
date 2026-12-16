import path from 'node:path';
import { fileURLToPath } from 'node:url';

// The build of the Graph app's server: the name of the folder it runs from, four folders above this one, such as a dev
// lane's runtime-6e4857dd1c6a, which each pin of a lane makes anew. vite writes it into the page it serves
// (__CDD_PAGE_BUILD__) and the web server names it on each answer (BUILD_HEADER), so a page left open across a restart
// into a newer build learns that it runs older code. Encoded, so a folder name outside ASCII still makes a valid header.
const here = path.dirname(fileURLToPath(import.meta.url));

export const SERVER_BUILD = encodeURIComponent(path.basename(path.resolve(here, '..', '..', '..', '..')));
