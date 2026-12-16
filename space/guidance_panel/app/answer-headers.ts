// What the Graph app's web server says of each answer beyond its body, in headers the page reads (page-api.ts).
//
// BUILD_HEADER names the build of the server: the folder it runs from, such as a lane's runtime-6e4857dd1c6a, which
// app.open moves to when it starts the server again from newer code (server/server-build.ts). vite writes the build the
// page was served from into the page (__CDD_PAGE_BUILD__), so a page left open across that restart learns it runs older code.
export const BUILD_HEADER = 'X-CDD-Build';

// CUT_OFF_HEADER marks an answer to a call the cdd server cut off before it finished, as when it restarts for a repin or
// an install (ToolCallStopped), or that it stopped answering: the web server answers it as such (HTTP 503) rather than
// leaving the page with no answer, and the page sends a read again once the server is back.
export const CUT_OFF_HEADER = 'X-CDD-Cut-Off';

declare const __CDD_PAGE_BUILD__: string | undefined;

export const PAGE_BUILD: string = typeof __CDD_PAGE_BUILD__ === 'string' ? __CDD_PAGE_BUILD__ : '';
