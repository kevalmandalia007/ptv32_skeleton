#!/bin/bash
# try.sh NAME : synthesise the current RTL, place and time it; build the simulation and fuzz it meanwhile
cd "$(dirname "$(readlink -f "$0")")"; . ${TOOLS:-/home/claude}/ve/bin/activate; O=${TOOLS:-/home/claude}/pnr/$1; mkdir -p $O
[ -z "$NOFUZZ" ] && (cd ../sim; ./build.sh && timeout 90 pypy3 fuzz.py ${SEED:-$RANDOM} ${FZ:-40} 2>&1 | cut -c1-600) &
[ -n "$NOFUZZ" ] || true; OUT=$O ./area.sh engine_macro engine_macro.v ../rtl/*.v && timeout 500 ./pnr.sh $O
python3 - $O <<'P'
import sys,re
t=open(sys.argv[1]+'/paths.txt').read().split('Startpoint')[1:]; seen=set()
for p in t:
    if 'recovery' in p: continue
    c=re.findall(r'\((sg13cmos5l_\w+|RM\w+)\)',p); s=re.search(r'([-\d.]+)\s+slack',p).group(1); a=re.search(r'([\d.]+)\s+data arrival',p).group(1); e=re.search(r'Endpoint: (\S+)',p).group(1)
    k=e if '[' not in e else e.split('[')[0]
    g=' '.join(c[:12])
    if g in seen or len(seen)>3: continue
    seen.add(g); print(' ',s,'arrival',a,len(c)//2 if 0 else len(c),'cells ->',e,' '.join(x.replace('sg13cmos5l_','') for x in c)[:260])
P
wait
