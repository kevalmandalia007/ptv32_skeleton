"""Writes host/host_bundle.txt: every source file of the host block (unpack on top of the engine bundle with isa_final/unpack.py)."""
import glob, os, re
os.chdir(os.path.dirname(os.path.abspath(__file__)) + "/..")
fs = sorted(f for p in ("host/rtl/*.v", "host/sim/*", "host/formal/*", "host/syn/*", "host/*.py", "programs/zz_fixes.txt") for f in glob.glob(p) if f.endswith((".v", ".sv", ".py", ".sh", ".cpp", ".tcl", "zz_fixes.txt")))
o = "PTV-32 host block, 27 Dec 2026. Unpack engine/engine_v13_bundle.txt and then this file into the same directory (see host/README.md).\n"
for f in fs:
    b = open(f).read(); assert not re.search(r"(?m)^={3,5} ?FILE:? \S+ ?={3,5}$", b), f
    o += f"=== FILE: {f} ===\n" + b + ("" if b.endswith("\n") else "\n")
open("host/host_bundle.txt", "w").write(o); print(len(fs), "files", len(o))
