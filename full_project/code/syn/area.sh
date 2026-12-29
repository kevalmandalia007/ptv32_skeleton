#!/bin/bash
# area.sh TOP FILES... : cell area with the synthesis recipe of the Tiny Tapeout flow (LibreLane "AREA 0"), slow corner.
# STRAT=area0|delay0, DEF = extra defines, OUT = directory for netlist and reports
top=$1; shift; PDK=${TOOLS:-/home/claude}/pdk; LIB=sg13cmos5l_stdcell_slow_1p08V_125C.lib; D=16667
T=$(mktemp -d); cp "$@" $PDK/$LIB ${TOOLS:-/home/claude}/repo/src/sram_bb.v $T; cd $T
R2="balance; drw -l; drf -l; balance; drw -l; drw -l -z; balance; drf -l -z; drw -l -z; balance"
C2="fraig_store; balance; fraig_store; $R2; fraig_store; $R2; fraig_store; $R2; fraig_store; fraig_restore"
{ echo "fx; strash; drf -l; $R2"; if [ "${STRAT:-area0}" = area0 ]; then echo "retime -D $D -M 5; scleanup; $C2; amap -m -Q 0.1 -F 20 -A 20 -C 5000"; else echo "retime -D $D -M 6; scleanup; map -p -B 0.2 -A 0.9 -M 0"; fi
  echo "retime -D $D; &get -n; &st; &dch; &nf; &put; stime -p"; } | tr ';' '\n' | sed 's/^ *//' > s.abc
cat > s.ys <<E
read_liberty -lib $LIB
read_verilog -sv $DEF $(for f in "$@"; do basename $f; done | tr '\n' ' ') sram_bb.v
synth -flatten -top $top
opt -full
techmap
opt -fast
dfflibmap -liberty $LIB -dont_use sg13cmos5l_dfrbp_*
opt
abc -liberty $LIB -constr c.sdc -D $D -script s.abc -dont_use sg13cmos5l_lgcp_1
setundef -zero
splitnets
opt_clean -purge
hilomap -hicell sg13cmos5l_tiehi L_HI -locell sg13cmos5l_tielo L_LO
insbuf -buf sg13cmos5l_buf_2 A X
opt_clean -purge
tee -o st.txt stat -liberty $LIB
write_verilog -noattr -noexpr net.v
E
printf "set_driving_cell sg13cmos5l_buf_2\nset_load 6.0 [all_outputs]\n" > c.sdc
yowasp-yosys -l log.txt -s s.ys > /dev/null 2>&1; grep ERROR log.txt
[ -n "$OUT" ] && mkdir -p $OUT && cp net.v st.txt log.txt $OUT
awk -v t=$top '/Chip area for/{a=$NF} / cells$/{c=$1} /dfrb/{f+=$1} END{printf "%s: area %.0f um2, %d cells, %d flops\n",t,a,c,f}' st.txt; rm -rf $T
