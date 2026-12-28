#!/bin/bash
# make_repo.sh DEST [BASE]: the Tiny Tapeout repository of the real chip. BASE: clone of the skeleton repository at 0690178 (floorplan, SRAM plug-in, scripts)
set -e; H=$(dirname "$(readlink -f "$0")"); R=$H/..; D=$1; B=${2:-${TOOLS:-/home/claude}/repo}; P=${TOOLS:-/home/claude}/pdk; mkdir -p $D
git -C $B archive 0690178 | tar x -C $D; cd $D
rm -f src/project.v src/ptv_*.v .github/workflows/sweep.yaml RUNBOOK.md scripts/harden.sh; rm -rf scripts/local
cp $H/rtl/project.v $R/host/rtl/*.v $R/rtl/ptv_*.v src/
cp -r $H/repo/. .
mkdir -p test/sram_model; cp $P/sram.v test/sram_model/RM_IHPSG13_1P_64x16_c2.v; cp $P/sram_core.v test/sram_model/RM_IHPSG13_1P_core_behavioral.v
v() { mkdir -p verif/$1; cp $R/$1/$2 verif/$1/; }
v isa ptv.py; for f in cosim board regress risk families fuzz; do v sim $f.py; done; for f in rp2350 features first protocols; do v host/sim $f.py; done; for f in chipsim lock lockhost multi; do v chip/sim $f.py; done
mkdir -p verif/programs; cp $R/programs/*.txt verif/programs/
python3 $H/config_edit.py src/config.json
echo "$(ls src | wc -l) source files, $(find . -type f | grep -vc '/.git/') files in $D"
