#!/bin/bash
# Verilate the engine into sim/build/libengine.so
cd "$(dirname "$0")"; rm -rf build                     # EXTRA="-DPTV_ICG -DSIM" builds the clock-gated version
verilator --cc --build -j 2 -O3 --x-assign fast --x-initial fast --noassert -Wno-fatal -Wno-lint --public-flat-rw $EXTRA --top-module engine_tb -CFLAGS "-fPIC -O2" -LDFLAGS "-shared" \
  -I../rtl engine_tb.v ../rtl/ptv_*.v cosim.cpp --exe -o libengine.so --Mdir build > build.log 2>&1 || { grep -E 'rror' build.log | head; exit 1; }
