#!/usr/bin/env python3
"""Routing experiment: set design size and config overrides.  usage: variant.py FILL KEY=JSON ...   (key NOBLOCK=1 drops the Metal4 block)"""
import json, re, sys
p = "src/project.v"; t = open(p).read(); t, n = re.subn(r"(parameter FILL = )\d+", r"\g<1>" + sys.argv[1], t); assert n == 1; open(p, "w").write(t)
c = json.load(open("src/config.json"))
for a in sys.argv[2:]:
    k, v = a.split("=", 1)
    if k == "NOBLOCK": c.pop("ROUTING_OBSTRUCTIONS")
    else: c[k] = json.loads(v)
json.dump(c, open("src/config.json", "w"), indent=1); print("FILL", sys.argv[1], sys.argv[2:])
