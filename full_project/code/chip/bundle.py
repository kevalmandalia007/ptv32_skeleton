"""Writes chip/chip_bundle.txt: every source file of build 3 (unpack after the engine and host bundles)."""
import os, re
os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/.."); fs = ["sim/cosim.py", "sim/families.py", "programs/generic.txt"]
for d, _, n in os.walk("chip"):
    if "/build" in d or "__pycache__" in d: continue
    fs += [os.path.join(d, f) for f in n if f != "chip_bundle.txt" and not f.endswith((".log", ".pyc", ".md")) or "/repo" in d and f.endswith(".md")]
o = "PTV-32 full chip, 28 Dec 2026. Unpack engine/engine_v13_bundle.txt, host/host_bundle.txt and then this file into the same directory (see chip/README.md).\n"
for f in sorted(fs):
    with open(f) as h: b = h.read()
    assert not re.search(r"(?m)^={3,5} ?FILE:? \S+ ?={3,5}$", b), f
    o += f"=== FILE: {f} ===\n" + b + ("" if b.endswith("\n") else "\n")
with open("chip/chip_bundle.txt", "w") as h: h.write(o)
print(len(fs), "files", len(o))
