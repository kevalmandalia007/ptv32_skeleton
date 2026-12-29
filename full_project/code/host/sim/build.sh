#!/bin/bash
# build.sh host|chip : Verilate a test bench into sim/build_X/libX.so.  EXTRA="-DPTV_ICG -DSIM": clock-gated version; RTL=dir: other sources of the host block
P=$(dirname "$(readlink -f "$0")"); cd $P; t=$1; O=${OUT:-build_$t}; R=${RTL:-$P/../rtl}; E=$P/../../rtl; rm -rf $O
[ $t = host ] && S="$R/ptv_h*.v $R/ptv_bus.v $E/ptv_reg.v $E/ptv_link.v $E/ptv_txq.v $E/ptv_rxq.v" || S="$R/*.v $E/ptv_*.v"
verilator --cc --build -j 2 -O3 --x-assign fast --x-initial fast --noassert --public-flat-rw -Wno-fatal -Wno-lint $VOPT $EXTRA --top-module ${t}_tb -CFLAGS "-fPIC -O2" -LDFLAGS "-shared" $P/${t}_tb.v $S $P/${t}_tb.cpp --exe -o lib$t.so --Mdir $O > $O.log 2>&1 || { grep -E 'rror' $O.log | head; exit 1; }
