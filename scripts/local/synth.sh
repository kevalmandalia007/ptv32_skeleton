#!/bin/bash
# synth.sh NAME RTLDIR STRATEGY : run LibreLane 3.1.0rc1's own synthesis step (same config as the laptop run)
set -e; N=$1; R=$2; S=$3; O=/home/claude/sweep/$N; mkdir -p $O/syn; . /home/claude/ttvenv/bin/activate
python3 - "$O" "$R" "$S" <<'P'
import json,sys,re,os
O,R,S=sys.argv[1:4]; D='/home/claude/diag1/runs/wokwi/06-yosys-synthesis/'
P='/home/claude/ext/pdkl/'
c=json.load(open(D+'config.json')); c['SYNTH_STRATEGY']=S
c['VERILOG_FILES']=[R+'/'+f for f in('project.v','ptv_engine_skel.v','ptv_dp.v','ptv_comb.v','ptv_filler.v','sram_bb.v')]+([R+'/ptv_router.v'] if os.path.exists(R+'/ptv_router.v') else [])+([R+'/ptv_link.v'] if os.path.exists(R+'/ptv_link.v') else [])
for k in list(c):
    if k.endswith('_MAP') and isinstance(c[k],str): c[k]=P+os.path.basename(c[k])
json.dump(c,open(O+'/syn/config.json','w'))
e=json.load(open(D+'extra.json'))
fix=lambda l:[P+os.path.basename(x) for x in l if '_io_' not in x]
for k in('blackbox_models','libs_synth','all_libs'): e[k]=fix(e[k])
json.dump(e,open(O+'/syn/extra.json','w'))
P
L=$(python -c "import librelane,os;print(os.path.dirname(librelane.__file__))")
cd $O/syn && python $L/scripts/pyosys/synthesize.py --config-in config.json --extra-in extra.json --output nl.v > synth.log 2>&1 || { tail -20 synth.log; exit 1; }
grep -E "cells$|Chip area" reports/stat.rpt | tail -2; grep -cE "conflicting" synth.log || true
