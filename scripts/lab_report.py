#!/usr/bin/env python3
"""lab_report.py ID : one line with the result of a trial run."""
import glob, json, re, sys
f = sorted(glob.glob("runs/wokwi/*-project-labcheck/*.log")); t = open(f[-1]).read() if f else ""
b = t.split("LAB-BEGIN")[-1].split("LAB-END")[0] if "LAB-END" in t else ""
part = lambda a, z: b.split("LAB " + a)[-1].split("LAB " + z)[0]
num = lambda s: re.findall(r"worst slack\s+(?:max|min)?\s*(-?[\d.]+)", s)
slew = [l.split() for l in part("slew", "cap").splitlines() if "VIOL" in l]; cap = b.split("LAB cap")[-1].count("VIOL") if b else -1
m = {}
for s in sorted(glob.glob("runs/wokwi/*/state_out.json")): m.update({k: v for k, v in json.load(open(s))["metrics"].items() if v is not None})
ov = ""
for g in sorted(glob.glob("runs/wokwi/*/*.log")):
    r = re.findall(r"^(Metal3|Total) .*$", open(g, errors="ignore").read(), re.M)
    for l in re.findall(r"^(?:Metal3|Total) .*%.*$", open(g, errors="ignore").read(), re.M): ov += " | " + " ".join(l.split()) if "labcheck" in g else ""
print("LABRESULT", sys.argv[1], "cells", m.get("design__instance__count__stdcell"), "setup", num(part("setup", "hold")), "hold", num(part("hold", "slew")), "slew", len(slew), "sram", sum("sram" in x[0] for x in slew), "cap", cap, "hold_buf", m.get("design__instance__count__hold_buffer"), "setup_buf", m.get("design__instance__count__setup_buffer"), "wl", m.get("route__wirelength__estimated"), ov)
print("\n".join(" ".join(x) for x in slew[:12]))
for g in glob.glob("runs/wokwi/*dumprcvalues/*after.rpt"): print(g.split("/")[-1]); print(open(g).read()[:1800])
for g in sorted(glob.glob("runs/wokwi/*resizertimingpostcts/*.log")):
    q = [l for l in open(g, errors="ignore") if re.match(r"^ +(0|final)\*? \|", l) or "RSZ-009" in l or "RSZ-004" in l or "RSZ-006" in l]; print("".join(q)[:2500])
