# Make the story explorer's Test button work

Requested 2026-12-02 (the person): the story explorer's per-row "no result" mark and Test button "don't work; I'd rather disable / hide for now and fix that later". They are hidden behind `testsShown` in cdd_guidance/practices/ux/model/claude_design/explorer.dc.html (`testControls`), commit 8fd67f6b4.

Fix: make Test run a scenario's Thens on a published canvas (Claude Design's runtime, not only Node), loading fixtures/canvas-tests.js; show pass / fail per scenario and story and each failing Then; then show the controls again. Known risks from Dash's card 856e47a68208: the relative script URL and the empty sc-for checks list are unproven inside Claude Design; outline Thens with placeholders gather under the last step group.

The "open ⧉" control was removed in the same commit at the person's request (not to come back).
