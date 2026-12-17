# The page's set of its own windows is never emptied

Level 5, from the review of card ad6c6621f2ec (dac560f2a). PAGE_WINDOWS (space/guidance_panel/app/shared/sync/window-sync.ts:314) gains each window id the page makes and never lets one go, so a pane closed and opened many times in one page keeps every old id, and a message from one of them is still taken as the page's own. It grows by one id per pane opened, which no session has made matter. Wanted: a WindowSync that leaves the hub takes its id out.
