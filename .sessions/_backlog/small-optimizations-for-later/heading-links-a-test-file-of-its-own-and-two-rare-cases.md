# Heading links: a test file of its own and two rare cases

From the review of card a8a4d9d9dfb9 (bc390202c). harness/graph/heading_links.py has no heading_links_spec; write one with four cases, each failing without the fix: a heading reworded, a heading moved only, a rename where two headings share words (same-file rule can leave a link on the wrong one), and a rename plus an added or removed heading in one edit (leads no links now). Searching every markdown file per reword, 0.09-0.16 s, is acceptable.
