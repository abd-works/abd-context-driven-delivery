# A node edit made during another build is not read again

From the prompt queue (item 0bcc019a72b3), paused by the person on 2026-12-13 and moved to the Backlog.

From card 0ac705f75cda (5e8e980f2): once, the check after a story.rename still took 18.6 s. The rename landed while another build's worker ran with the reads let go, so ChangedMeanwhile put story-map.md and thin-slice.md into read_again_after_build and a worker read them again. Record such files as node edits against the answer the build took (EditedNodes, as 5e8e980f2 does for an ordinary refresh) instead of reading them again, when the worker's answer changed none of their nodes; read them again only when it did. Test first: a rename made while another build runs leaves story-map.md out of read_again_after_build.
