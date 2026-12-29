#!/bin/bash
# gate.sh [EPISODES]: synthesises the engine for the IHP cells and runs the netlist against the RTL, unknown values included (needs setup_tools.sh all)
cd "$(dirname "$(readlink -f "$0")")"; T=${TOOLS:-/home/claude}; . $T/ve/bin/activate; N=${1:-100}; O=$(mktemp -d); H=$PWD
DEF="-DPTV_ICG -DPTV_CELLS" OUT=$O ../syn/area.sh ptv_engine $H/../rtl/*.v
sed -i 's/module ptv_engine\b/module ptv_engine_net/' $O/net.v; python3 gate_gen.py $O/img.hex 77 $N; cd $O
iverilog -g2012 -o g.vvp -P gate_tb.EP=$N $H/gate_tb.v net.v $H/../rtl/*.v $T/pdk/cells.v $T/pdk/cells_udp.v 2>&1 | grep -v "Timing checks"; vvp g.vvp | tail -2 | head -1
