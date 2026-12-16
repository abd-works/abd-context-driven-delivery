# moves_under_spec example just over 100 ms

harness/graph/moves_under_spec.py 'a persistent node moved under another parent / that holds no node yet / it should write its lines under the parent's heading, every other line as it was' takes 107 to 117 ms against the 100 ms unit limit, with or without commit d8dd19a00, measured while browser tests ran (Speed robot, card 80a52d31028f). Near miss.
