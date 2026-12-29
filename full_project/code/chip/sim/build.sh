#!/bin/bash
# build.sh : Verilate the real top level with fast memories into sim/build/liblock.so.   EXTRA="-DPTV_ICG -DSIM": clock-gated version; OUT, SRC: other places
P=$(dirname "$(readlink -f "$0")"); O=${OUT:-$P/build}; R=$P/../..; rm -rf "$O"
verilator --cc --build -j 2 -O3 --x-assign fast --x-initial fast --noassert --public-flat-rw -Wno-fatal -Wno-lint $EXTRA --prefix Vtop --top-module tt_um_kevalmandalia007_ptv32 -CFLAGS "-fPIC ${COPT:--O2}" -LDFLAGS -shared \
    ${SRC:-$R/chip/rtl/project.v $R/host/rtl/*.v $R/rtl/ptv_*.v} $P/sram_fast.v $P/lock.cpp --exe -o liblock.so --Mdir "$O" > "$O.log" 2>&1 || { grep -E "rror" "$O.log" | head -20; exit 1; }
