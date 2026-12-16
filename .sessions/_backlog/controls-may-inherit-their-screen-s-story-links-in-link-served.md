# Controls may inherit their screen's story links in link_served

Seen by Easel on card 4a59321f0013 (679a52c2a fixed the same in UxReading's screen look-up): in cdd_guidance/practices/ux/model/graph_reading.py _ServedStoryLinks.link_served, controls that write no links of their own may still be related to their screen's stories through Node.get_fact, which climbs to the nearest ancestor. Write a failing example first; not reproduced yet.
