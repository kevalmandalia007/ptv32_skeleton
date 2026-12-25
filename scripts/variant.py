#!/usr/bin/env python3
"""Routing experiment: set design size and config overrides.  usage: variant.py FILL KEY=JSON ...   (NOBLOCK=1 drops the Metal4 block, SEAL=234 or 34 seals the SRAM bands)"""
import json, re, sys
p = "src/project.v"; t = open(p).read(); t, n = re.subn(r"(parameter FILL = )\d+", r"\g<1>" + sys.argv[1], t); assert n == 1; open(p, "w").write(t)
c = json.load(open("src/config.json"))
for a in sys.argv[2:]:
    k, v = a.split("=", 1)
    if k == "NOBLOCK": c.pop("ROUTING_OBSTRUCTIONS")
    elif k == "SEAL":   # no signal wires over the SRAMs NOR in the dead-end strips between them and the chip edge
        X = [273.12, 677.76, 1082.40, 1352.16]          # SEAL=234: Metal2+3+4, SEAL=34: Metal3+4. 1.2 um stays open at the pin edge
        c["ROUTING_OBSTRUCTIONS"] = [["Metal" + l, x, y0, round(x + 236.8, 2), y1] for l in v for x in X for y0, y1 in ((0, 66.94), (640.02, 710.64))]
    elif k == "MIDSTA": c["meta"]["substituting_steps"].pop("OpenROAD.STAMidPNR*", None)
    elif k == "NOMIDSTA": c["meta"]["substituting_steps"]["OpenROAD.STAMidPNR"] = None   # this report step cannot handle several corners
    else: c[k] = json.loads(v)
json.dump(c, open("src/config.json", "w"), indent=1); print("FILL", sys.argv[1], sys.argv[2:])
