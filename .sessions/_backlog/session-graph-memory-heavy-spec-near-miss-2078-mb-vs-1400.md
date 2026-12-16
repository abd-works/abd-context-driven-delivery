# Session graph memory heavy spec near miss: 2078 MB vs 1400

Near miss (48% over), measured 2026-12-16 on graph-fixes at 4c590a958 with 7.8 GB free on C:. space/session/session_graph_memory_heavy_spec.py: expect(self.run.with_one_mb).to(be_below(_SERVER_BUDGET_MB)) -> expected 2078.4375 to be below 1400. The other 5 examples pass. Profile memory (tracemalloc) of the server with one session before changing anything; budget not raised.
