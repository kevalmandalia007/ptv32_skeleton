#!/usr/bin/env python3
"""lab_variant.py KEY=JSON ... : change src/config.json for one trial run. PP=1: repair slow edges once more after the timing repair."""
import json, sys
c = json.load(open("src/config.json")); s = list(c["meta"]["substituting_steps"].items())
for a in sys.argv[1:]:
    k, v = a.split("=", 1)
    if k == "PP": s.append(("+OpenROAD.ResizerTimingPostCTS", "OpenROAD.RepairDesignPostGPL"))
    else: c[k] = json.loads(v)
s.append(("-OpenROAD.DetailedRouting", "Project.LabCheck")); c["meta"]["substituting_steps"] = s
json.dump(c, open("src/config.json", "w"), indent=1); print(sys.argv[1:], s)
