"""Boards for the program regression: chips joined by nets (0 wins, then 1, else pull-up), each chip with its host queues."""
import re, os
from cosim import Host, HERE
from ptv import Chip, assemble, rev32, NPINS
US = 60
SRC = {}
for f in sorted(os.listdir(os.path.join(HERE, "..", "programs"))):
    if f.endswith(".txt"):
        for name, body in re.findall(r"^=== (\S+)\n(.*?)(?=^=== |\Z)", open(os.path.join(HERE, "..", "programs", f)).read(), re.S | re.M): SRC[name] = body
USED = set()
def load(name, **params): USED.add(name); w, l, _ = assemble(SRC[name], params); return w, l
rev8 = lambda b: int(f"{b & 255:08b}"[::-1], 2)
rel = lambda a, edge, b=None, lvl=None: ("rel", a, edge, a if b is None else b, {"rise": 1, "fall": 0}[edge] if lvl is None else lvl)

class Board:
    cosim = True
    def __init__(s): s.chips = []; s.hosts = []; s.nets = {}; s.level = {}; s.models = []; s.clk = 0; s.snaps = []
    def chip(s):
        c = Chip(); s.chips.append(c); s.hosts.append(Host(c, s.cosim)); c.ext.append(_Side(s, len(s.chips) - 1)); return len(s.chips) - 1
    def eng(s, k, words, owns=(), q=(), **cfg):
        """add an engine to chip k; returns (engine, its rx list)"""
        c, h = s.chips[k], s.hosts[k]; e = c.add(words, cfg, owns)
        h.q.append(list(q)); h.rx.append([]); h.ready.append(True); return e, h.rx[-1]
    def net(s, name, *members, pull=1): s.nets[name] = (members, pull); s.level[name] = pull
    def model(s, fn): s.models.append(fn)          # fn(clk, level) -> {net: 0 / 1 / None}
    def resolve(s, name, skip=None):
        v = [o[0] for k, p in s.nets[name][0] if k != skip for o in [s.snaps[k][p]] if o and o[1]] + [x for x in s.drv.get(name, []) if x is not None]
        return 0 if 0 in v else 1 if 1 in v else None if skip is not None else s.nets[name][1]
    def step(s):
        s.clk += 1; s.snaps = [list(c.out_reg) for c in s.chips]; s.drv = {}
        for m in s.models:
            for n, v in (m(s.clk, s.level) or {}).items(): s.drv.setdefault(n, []).append(v)
        s.level = {n: s.resolve(n) for n in s.nets}
        for h in s.hosts: h.step()
    def run(s, n, until=None):
        for _ in range(int(n)):
            s.step()
            if until and until(): break
        for c in s.chips:
            for e in c.engines: assert not e.halted, e.status

class _Side:
    def __init__(s, b, k): s.b, s.k = b, k
    def drive(s, clk, pad):
        out = {}
        for n, (mem, pull) in s.b.nets.items():
            for k, p in mem:
                if k == s.k: v = s.b.resolve(n, skip=k); out[p] = v if v is not None or pull else 0
        return out
