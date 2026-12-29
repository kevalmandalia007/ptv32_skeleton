#!/bin/bash
# sta.sh NETLIST MODULE : combinational delay, slow corner, no wires
cat > /tmp/sta_run.tcl <<E
read_liberty ${TOOLS:-/home/claude}/pdk/sg13cmos5l_stdcell_slow_1p08V_125C.lib
read_verilog $1
link_design $2
create_clock -name v -period 30
set_input_delay 0 -clock v [all_inputs]
set_output_delay 0 -clock v [all_outputs]
set_input_transition 0.2 [all_inputs]
set_load 0.02 [all_outputs]
report_checks -path_delay max -format end
exit
E
${TOOLS:-/home/claude}/or/bin/sta -no_splash -exit /tmp/sta_run.tcl | awk '$NF=="(MET)"||/output/{print "   delay",$(NF-2)==""?"":$0; exit}'
