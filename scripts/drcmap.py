#!/usr/bin/env python3
"""Where are the detailed-routing violations?  usage: drcmap.py FILE.drc ..."""
import re, sys, collections
X = [273.12, 677.76, 1082.40, 1352.16]; W, H = 236.8, 64.36
def region(x, y):
    e = next((i for i, a in enumerate(X) if a <= x <= a + W), None)
    if y > 706.86: return "top edge (I/O pins)"
    if e is not None:
        for nm, y0 in (("lo", 3.78), ("hi", 638.82)):
            if y0 <= y <= y0 + H: return f"over SRAM {nm}"
        if y > 703.18: return "strip above SRAM hi"
        if y < 3.78: return "strip below SRAM lo"
        if y < 98.14: return "within 30 um of SRAM lo pins"
        if y > 608.82: return "within 30 um of SRAM hi pins"
    elif y < 68.14 or y > 638.82: return "gaps beside SRAMs"
    return "open core"
def kind(s):
    s = s.replace("\\", "")
    if re.match(r"net:(VPWR|VGND)", s): return "power"
    if s.startswith("net:"): return "clock" if "clk" in s else "signal"
    if s.startswith("inst:sram"): return "sram"
    if "obs" in s.lower(): return "obstruction"
    return s.split(":")[0]
for f in sys.argv[1:]:
    t = open(f, errors="ignore").read(); rec = re.split(r"(?m)^\s*violation type: ", t)[1:]
    r, k, l, g = (collections.Counter() for _ in range(4)); nets = collections.Counter()
    for q in rec:
        b = re.search(r"\(\s*([\d.]+),\s*([\d.]+)\s*\)\s*-\s*\(\s*([\d.]+),\s*([\d.]+)\s*\) on Layer (\w+)", q); s = re.search(r"srcs: (.*)", q)
        if not b: continue
        x, y = (float(b[1]) + float(b[3])) / 2, (float(b[2]) + float(b[4])) / 2; src = s[1].split() if s else []
        r[region(x, y), b[5]] += 1; k["+".join(sorted({kind(z) for z in src})), b[5]] += 1; g[int(x // 100) * 100, int(y // 100) * 100] += 1
        nets.update(z for z in src if z.startswith("net:"))
    print(f"\n== {f}: {len(rec)} violations")
    for nm, c in (("region", r), ("what clashes", k)):
        print(" by", nm); [print(f"   {n:6}  {a[0]:32} {a[1]}") for a, n in c.most_common(12)]
    print(" map (100 um squares, rows from the top):")
    for y in range(700, -1, -100): print("  %4d " % y + "".join("%5d" % g[x, y] for x in range(0, 1800, 100)))
    print(" busiest nets:", nets.most_common(12)); print(" first records:"); print("   " + "\n   ".join(rec[0].strip().splitlines()[:4]) if rec else "")
