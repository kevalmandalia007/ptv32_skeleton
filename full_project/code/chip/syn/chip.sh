#!/bin/bash
# chip.sh DIR : synthesis + layout study of the real top level (about 10 min): area, slack, hold, planned routing overflow. DIR/net.v is the gate netlist.
H=$(dirname "$(readlink -f "$0")"); O=$1; T=${TOOLS:-/home/claude}; S=$H/../../host/syn; mkdir -p $O; . $T/ve/bin/activate; TOPM=tt_um_kevalmandalia007_ptv32
[ -s $O/net.v ] || DEF="-DPTV_ICG -DPTV_CELLS" OUT=$O $H/../../syn/area.sh $TOPM $H/../rtl/project.v $H/../../host/rtl/*.v $H/../../rtl/ptv_*.v
[ -n "$SYN" ] && exit 0
D=$O H=$S $T/or/or.sh $H/pnr.tcl > $O/pnr.log 2>&1; grep -E "RESULT|ERROR" $O/pnr.log; grep -A12 "Final congestion" $O/pnr.log | tail -9
