Local timing loop used on 25 Dec 2026 (paths are those of Claude's workspace; adapt before use).
`loop.sh RTLDIR "AREA 0" 5` = synthesis, placement, clock tree, repair, slow-corner slack in ~4 minutes; agreed with the
GitHub flow within 0.05 ns before routing. Real routing then costs about 2.7-3.3 ns, so aim for +3.5 ns or more here.
chk.v / p2.py, a.v / a.py, m.v: equivalence proofs of the timer flag, the prefix adder and the bit mask (pyosys SAT).
