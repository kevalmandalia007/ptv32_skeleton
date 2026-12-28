#!/bin/bash
# cocotb.sh [NETLIST|rtl] [TESTS]: the test/ folder of the repository, as the official jobs run it (Icarus 13, unmodified cell models). TESTS: comma list, default all
T=${TOOLS:-/home/claude}; H=$(dirname "$(readlink -f "$0")"); . $T/ve/bin/activate; export PATH=$T/iv13/x/usr/bin:$PATH; D=$(mktemp -d); N=${1:-rtl}; [ $N = rtl ] || N=$(readlink -f $N)
$H/../make_repo.sh $D/r > /dev/null; cd $D/r/test; [ $N = rtl ] || { cp $N gate_level_netlist.v; export GATES=yes PDK_ROOT=$T/pdkroot; }
export PTV_TESTS=$2
make > ${LOG:-$D/log} 2>&1; grep -E "\*\* test.*(PASS|FAIL)|TESTS=" ${LOG:-$D/log} | sed 's/^ *//'; grep -E "Error" ${LOG:-$D/log} | tail -5
