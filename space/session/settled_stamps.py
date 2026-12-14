"""How long after a change a file system's stamp of it can be trusted to move with the next change."""

# How recently a file or folder may have changed for what was read of it under its stamp to be kept. A file system
# stamps a change with a clock that moves in ticks (some 16 ms on Windows), so a change made in the same tick as the one
# before leaves the stamp as it was; what was read of a file or folder changed this recently is read again on the next
# ask, as git reads again an index entry stamped in the second it was written. Two seconds covers the coarsest clock,
# FAT's.
RACY_NANOSECONDS = 2_000_000_000
