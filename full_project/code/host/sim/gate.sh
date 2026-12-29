#!/bin/bash
# gate.sh [CLOCKS]: host block + bus + FIFOs, pads and memory ports as IHP netlists against the RTL
H=$(dirname "$(readlink -f "$0")"); T=${TOOLS:-/home/claude}; . $T/ve/bin/activate; N=${1:-60000}; O=$(mktemp -d); E=$H/../../rtl; A=$H/../../syn/area.sh; export DEF="-DPTV_ICG"
OUT=$O/h $A host_tb $H/host_tb.v $H/../rtl/ptv_h*.v $H/../rtl/ptv_bus.v $E/ptv_reg.v $E/ptv_link.v $E/ptv_txq.v $E/ptv_rxq.v
OUT=$O/p $A ptv_pads $H/../rtl/ptv_pads.v; OUT=$O/m $A ptv_mempair $H/../rtl/ptv_mempair.v
for x in h:host_tb p:ptv_pads m:ptv_mempair; do sed "s/module ${x#*:}\b/module ${x#*:}_net/" $O/${x%:*}/net.v > $O/${x%:*}.v; done
pypy3 - $H $N > $O/stim.hex <<'P'
import sys; sys.path.insert(0, sys.argv[1]); import lockstep as L
N = int(sys.argv[2]); left = [N]; c0 = L.Tb.clock
def clock(s, i):
    q = c0(s, i)
    if left[0]: left[0] -= 1; print(*("%x" % x for x in s.i))
    return q
L.Tb.clock = clock; L.run(11, N)
P
cd $O; iverilog -g2012 -o g.vvp -P gate_tb.N=$N $H/gate_tb.v h.v p.v m.v $H/host_tb.v $H/../rtl/ptv_[hbmp]*.v $E/ptv_reg.v $E/ptv_link.v $E/ptv_txq.v $E/ptv_rxq.v $T/pdk/cells.v $T/pdk/cells_udp.v 2>&1 | grep -v "Timing checks" | head; vvp g.vvp | tail -4
