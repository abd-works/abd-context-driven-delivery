# A duplicated browser tab shares its window id

Level 5, from the review of card ad6c6621f2ec (dac560f2a). WindowSync keeps each window's id in sessionStorage (space/guidance_panel/app/shared/sync/window-sync.ts:58, :200), and a browser copies sessionStorage into a tab duplicated from it, so the two tabs join the hub under one id and each takes the other's messages as its own. Only a duplicated tab meets it; a tab opened fresh makes its own id. Wanted: a tab that finds its id already joined by another tab asks the hub for a new one.
