#!/usr/bin/env python3
"""Summarise one LibreLane run of the PTV-32 skeleton and grade it.

usage: python3 scripts/report.py [RUN_DIR]     (default: runs/wokwi)
Prints a table and PASS/CHECK/FAIL per gate. Exit code 1 if any gate FAILs.
"""
import glob, json, os, re, sys

run = sys.argv[1] if len(sys.argv) > 1 else "runs/wokwi"
MACRO_AREA = 8 * 236.8 * 64.36          # 8 x RM_IHPSG13_1P_64x16_c2, um^2
CLOCK_NS = 16.667                        # 60 MHz

mfile = os.path.join(run, "final", "metrics.json")
if not os.path.exists(mfile):
    sys.exit(f"no {mfile}: the run did not finish; look at the last step dir in {run}/")
m = json.load(open(mfile))


def pick(prefix, agg=min):
    """All metrics starting with prefix (over corners); agg over them."""
    vals = [v for k, v in m.items() if (k == prefix or k.startswith(prefix + "__"))
            and isinstance(v, (int, float))]
    return agg(vals) if vals else None


def fmt(v, nd=3):
    return "n/a" if v is None else (f"{v:,.{nd}f}" if isinstance(v, float) else f"{v:,}")


core = m.get("design__core__area")
std = m.get("design__instance__area__stdcell") or m.get("design__instance__area")
logic_pct = None
if core and std:
    std_only = std if "design__instance__area__stdcell" in m else std - MACRO_AREA
    logic_pct = 100.0 * std_only / (core - MACRO_AREA)

rows, worst = [], 0   # 0 PASS, 1 CHECK, 2 FAIL


def gate(name, val, ok, check=None, unit=""):
    global worst
    if val is None:
        st = "CHECK (missing)"; worst = max(worst, 1)
    elif ok(val):
        st = "PASS"
    elif check and check(val):
        st = "CHECK"; worst = max(worst, 1)
    else:
        st = "FAIL"; worst = 2
    rows.append((name, fmt(val) + unit, st))


gate("logic utilisation (excl. macros)", logic_pct, lambda v: v < 75, lambda v: v < 80, " %")
typ_ok = all(v >= 0 for k, v in m.items()
             if k.startswith("timing__setup__ws__corner") and "typ" in k) or None
gate("setup WNS, worst corner", pick("timing__setup__ws"), lambda v: v >= 0,
     lambda v: bool(typ_ok), unit=" ns")   # CHECK = only the slow corner fails
gate("hold WNS, worst corner", pick("timing__hold__ws"), lambda v: v >= 0, unit=" ns")
gate("routing DRC errors", m.get("route__drc_errors"), lambda v: v == 0)   # exact key: the __iter keys are the earlier passes
gate("LVS errors", pick("design__lvs_error__count", max), lambda v: v == 0)
gate("KLayout DRC errors", pick("klayout__drc_error__count", max), lambda v: v == 0)
gate("power-grid violations", pick("design__power_grid_violation__count", max),
     lambda v: v == 0, lambda v: True)   # SRAM plugin leaves these as warnings; see irdrop
gate("max slew violations", pick("design__max_slew_violation__count", max), lambda v: v == 0, lambda v: v < 50)
gate("max cap violations", pick("design__max_cap_violation__count", max), lambda v: v == 0, lambda v: v < 50)
gate("antenna violating nets", pick("antenna__violating__nets", max), lambda v: v == 0, lambda v: v < 10)

print(f"\nPTV-32 skeleton run: {run}")
print(f"  instances {fmt(m.get('design__instance__count'))}, core area {fmt(core, 0)} um^2, "
      f"std-cell area {fmt(std, 0)} um^2, macros {MACRO_AREA:,.0f} um^2")
s = pick("timing__setup__ws")
if s is not None:
    print(f"  setup slack {s:.3f} ns at {CLOCK_NS} ns -> fmax ~ {1000/(CLOCK_NS - s):.1f} MHz (worst corner)")
print()
w = max(len(r[0]) for r in rows)
for n, v, st in rows:
    print(f"  {n:<{w}}  {v:>14}  {st}")

# SRAM power hookup (TT SRAM example checklist)
print("\nSRAM power hookup:")
ext = sorted(glob.glob(os.path.join(run, "*-project-extendpowerstripes", "*.log")))
if ext:
    txt = open(ext[-1], errors="ignore").read()
    bad = re.findall(r"(?im)^.*(error|warning|not found|failed).*$", txt)
    print(f"  ExtendPowerStripes log: {ext[-1]}  ({len(bad)} warning/error lines)")
    for line in bad[:8]:
        print("    " + line.strip()[:120])
else:
    print("  ExtendPowerStripes log NOT FOUND: the plugin did not run (check librelane_plugin_sram_pdn.py is at repo root)")
    worst = max(worst, 1)
ir = sorted(glob.glob(os.path.join(run, "*-openroad-irdropreport", "irdrop.rpt")))
if ir:
    txt = open(ir[-1], errors="ignore").read()
    unconnected = re.findall(r"(?i)(unconnected|disconnected|floating)[^\n]*", txt)
    print(f"  irdrop.rpt: {ir[-1]}")
    print("  " + ("no unconnected VPWR/VGND shapes reported" if not unconnected
                  else f"{len(unconnected)} unconnected-shape lines -> SRAM not powered, FAIL"))
    if unconnected:
        worst = 2
    for line in txt.splitlines():
        if re.search(r"(?i)worst|average", line):
            print("    " + line.strip())
else:
    print("  irdrop.rpt not found"); worst = max(worst, 1)

# Worst setup path of the worst corner (post-route STA), for reading in the CI log
rpts = glob.glob(os.path.join(run, "*-openroad-stapostpnr", "*", "max.rpt"))
slow = [r for r in rpts if "slow" in r] or rpts
if slow:
    lines = open(sorted(slow)[0], errors="ignore").read().splitlines()
    i = next((k for k, l in enumerate(lines) if l.startswith("Startpoint")), None)
    if i is not None:
        print(f"\nWorst setup path: {sorted(slow)[0]}")
        for l in lines[i:i + 140]:
            print("  " + l[:130])
            if "slack" in l:
                break

print("\nOVERALL:", ["PASS", "CHECK (read the lines marked CHECK)", "FAIL"][worst])
sys.exit(1 if worst == 2 else 0)
