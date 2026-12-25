from pyosys import libyosys as y
d=y.Design(); y.run_pass("read_verilog -sv /home/claude/sweep/rtl/t2/add32.v /tmp/pf/a.v; hierarchy -top cmp; proc; flatten; opt -full; sat -prove bad 0 -verify cmp",d); print("PROVEN")
