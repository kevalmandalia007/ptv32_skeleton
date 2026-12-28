"""Writes engine_v13_bundle.txt: every source file of the engine in one text (unpack with isa_final/unpack.py)."""
import glob, re, sys
fs = ['setup_tools.sh', 'isa/ptv.py'] + sorted(glob.glob('rtl/*.v')) + sorted(glob.glob('programs/*.txt')) + sorted(f for f in glob.glob('sim/*') if f.endswith(('.py', '.sh', '.v', '.cpp'))) + sorted(glob.glob('formal/*')) + sorted(glob.glob('syn/*')) + ['bundle.py']
o = "PTV-32 engine v1.3, 26 Dec 2026. Unpack: python3 isa_final/unpack.py OUTDIR engine_v13_bundle.txt  (then see engine/README.md, Run it)\n"
for f in fs:
    b = open(f).read(); assert not re.search(r'(?m)^={3,5} ?FILE:? \S+ ?={3,5}$', b), f
    o += f"=== FILE: {f} ===\n" + b + ('' if b.endswith('\n') else '\n')
open('engine_v13_bundle.txt', 'w').write(o); print(len(fs), 'files', len(o))
