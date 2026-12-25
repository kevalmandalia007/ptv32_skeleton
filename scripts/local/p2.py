from pyosys import libyosys as y
d=y.Design(); S="/home/claude/lab/src/"
y.run_pass("read_verilog -sv "+" ".join([S+f for f in("ptv_engine_skel.v","ptv_dp.v","ptv_comb.v","ptv_link.v")]+["/tmp/pf/chk.v"]),d)
y.run_pass("hierarchy -top chk; proc; flatten; memory; opt -full; clean",d)
print("##### INDUCTION"); y.run_pass("sat -tempinduct-inductonly -prove bad 0 -maxsteps 3 chk",d)
print("##### AFTER RESET"); y.run_pass("sat -seq 2 -set-at 1 rst_n 0 -prove bad 0 -show u.tz,rst_n chk",d)
