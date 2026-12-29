#!/bin/bash
# chip.sh DIR : synthesis + layout study of the real chip (about 15 min)
H=$(dirname "$(readlink -f "$0")"); O=$1; T=${TOOLS:-/home/claude}; mkdir -p $O; . $T/ve/bin/activate
[ -s $O/net.v ] || DEF="-DPTV_ICG -DPTV_CELLS" OUT=$O $H/../../syn/area.sh tt_um_ptv32 $H/chip_top.v $H/../rtl/*.v $H/../../rtl/ptv_*.v
D=$O H=$H $T/or/or.sh $H/chip_pnr.tcl > $O/pnr.log 2>&1; grep -E "RESULT|ERROR" $O/pnr.log; grep -A12 "Final congestion" $O/pnr.log | tail -9
