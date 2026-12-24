#!/usr/bin/env python3
"""How many nets does the global router send over the SRAMs / into the edge strips?  usage: guidestat.py FILE.guide ..."""
import sys, collections
X = [273.12, 677.76, 1082.40, 1352.16]
for f in sys.argv[1:]:
    n = collections.Counter(); nets = set(); cur = None
    for ln in open(f):
        p = ln.split()
        if len(p) == 1 and p[0] not in "()": cur = p[0]
        if len(p) >= 5 and p[4].startswith("Metal"):
            a, b, c, d = (int(v) / 1000 for v in p[:4])
            if any(a < x + 229 and c > x + 8 for x in X):
                if b > 690 or d < 20: n["strip", p[4]] += 1; nets.add(cur)
                elif b < 40 or d > 670: n["over SRAM", p[4]] += 1; nets.add(cur)
    print(f"guides {f}: {len(nets)} nets", dict(n))
