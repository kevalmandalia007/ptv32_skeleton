#!/bin/bash
# loop.sh RTL STRATEGY MARG [OUT]: synth + place + CTS + repair + slow-corner slack (4 min)
cd /home/claude/sweep; O=${4:-$1}; bash synth.sh $O /home/claude/sweep/rtl/$1 "$2" | head -2
export N=$O DENS=0.6 ADJ=0.1 MACROS=/home/claude/sweep/macros_v5.tcl CTS=1 ITERS=50 GPLARGS="-timing_driven" TAG=t NOGRT=1 MARG=$3
timeout 500 /home/claude/orenv/or -exit -no_init -threads 1 tim.tcl > $O/t.log 2>&1; echo "$O: $(grep -E 'BEFORE|AFTER' $O/t.log | tr '\n' ' ')"
for k in 1; do awk '/Startpoint/{n++} n==1' $O/t.paths | grep -E "Startpoint|Endpoint|slack|/[XYQ] " | awk '{print $NF,$(NF-1),$5}' | tr '\n' ';' | cut -c1-1800; done; echo
