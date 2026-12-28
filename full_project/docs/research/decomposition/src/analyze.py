import csv, importlib, json, math, sys, itertools
from collections import Counter, defaultdict
sys.path.insert(0, '.')
import rec
for m in ('data1', 'data2', 'data3', 'data4'): importlib.import_module(m)
from vocab import PRIMS, AXES, BRICKS, GROUP_ORDER
import fixes
R = fixes.apply(rec.RECS)
R.sort(key=lambda r: r['id'])
NAMES = {int(r['ID']): r for r in csv.DictReader(open('/home/claude/catalogue/protocol_catalogue_implementable.csv'))}
N = len(R)
for r in R:
    c = NAMES[r['id']]
    r['name'] = c['Protocol']; r['category'] = c['Category']; r['fit'] = c['Fit']; r['ps'] = c['Problem statement']; r['hft'] = int(c['HFT relevance (1–3)']); r['pins'] = c['Pins']
    s = set(r['prims'])
    r['bricks'] = [b[0] for b in BRICKS if b[3](s, r)]
    r['pin_budget'] = r['bt'] / r['st'] if r['st'] else None
    r['sw_budget'] = r['bt'] / (r['st'] + r['ops'])
    r['md_bits'] = max(1, math.ceil(math.log2(r['md'] + 1)))
BYID = {r['id']: r for r in R}
out = {}

# A. primitive frequencies
freq = Counter(p for r in R for p in r['prims'])
members = defaultdict(list)
for r in R:
    for p in r['prims']: members[p].append(r['id'])
out['freq'] = {p: freq[p] for p in PRIMS}

# B. axes
axis_counts = {ax: Counter(v for r in R for v in r[ax]) for ax in AXES}
trsc = Counter((t, s) for r in R for t in r['tr'] for s in r['sc'])

# C. bricks
bfreq = Counter(b for r in R for b in r['bricks'])
bmembers = defaultdict(list)
for r in R:
    for b in r['bricks']: bmembers[b].append(r['id'])

# D. association rules
rules = []
for a in PRIMS:
    for b in PRIMS:
        if a == b: continue
        sa = set(members[a]); sb = set(members[b])
        sup = len(sa & sb)
        if sup < 8 or len(sb) > 0.9 * N: continue
        conf = sup / len(sa); lift = conf / (len(sb) / N)
        if conf >= 0.9 and lift >= 1.15:
            rules.append((a, b, sup, conf, lift))
rules.sort(key=lambda x: (-x[3], -x[2]))

# E. clustering (Jaccard, average linkage)
from scipy.cluster.hierarchy import linkage, fcluster
from scipy.spatial.distance import squareform
import numpy as np
P_LIST = list(PRIMS)
X = np.array([[1 if p in set(r['prims']) else 0 for p in P_LIST] for r in R], dtype=bool)
D = np.zeros((N, N))
for i in range(N):
    for j in range(i + 1, N):
        inter = np.sum(X[i] & X[j]); uni = np.sum(X[i] | X[j])
        D[i, j] = D[j, i] = 1 - inter / uni
Z = linkage(squareform(D), method='average')
labels = fcluster(Z, t=0.52, criterion='distance')
clusters = defaultdict(list)
for r, l in zip(R, labels): clusters[l].append(r['id'])
fam = []
for l, ids in clusters.items():
    cnt = Counter(p for i in ids for p in BYID[i]['prims'])
    core = [p for p, c in cnt.items() if c >= 0.75 * len(ids)]
    distinct = [p for p in core if freq[p] < 0.4 * N]
    # mean intra-cluster Jaccard similarity
    idx = [i - 1 if False else [rr['id'] for rr in R].index(i) for i in ids]
    sims = [1 - D[a, b] for a, b in itertools.combinations(idx, 2)]
    fam.append(dict(label=int(l), ids=sorted(ids), core=sorted(core, key=lambda p: (GROUP_ORDER.index(PRIMS[p][0]), p)),
                    distinct=sorted(distinct, key=lambda p: freq[p]), cohesion=(sum(sims) / len(sims)) if sims else 1.0))
fam.sort(key=lambda f: -len(f['ids']))

# F. coverage curve (greedy: maximise protocols fully covered; tie-break by weighted usefulness)
need = {r['id']: set(r['prims']) for r in R}
chosen = []; covered_hist = []
remaining = set(PRIMS)
while remaining:
    best = None; bestkey = None
    have = set(chosen)
    for p in remaining:
        newcov = sum(1 for i, s in need.items() if p in s and s <= have | {p} and not s <= have)
        weight = sum(1 / len(s - have) for i, s in need.items() if p in s and not s <= have)
        key = (newcov, weight)
        if bestkey is None or key > bestkey: best, bestkey = p, key
    chosen.append(best); remaining.discard(best)
    covered_hist.append(sum(1 for s in need.values() if s <= set(chosen)))

# G. timing budgets
budget_rows = sorted(R, key=lambda r: r['sw_budget'])
def bclass(b):
    if b < 1: return "A: below 1 tick per operation - hardware datapath required"
    if b < 3: return "B: 1-3 ticks per operation - fused single-tick instructions + hardware helpers"
    if b < 10: return "C: 3-10 ticks - tight, every instruction must do pin + data work"
    return "D: >= 10 ticks - comfortable"
for r in R: r['budget_class'] = bclass(r['sw_budget'])
HELPER_PRIMS = ["I.CRC", "B.STF", "B.NRZI", "B.MAN", "B.BMC", "B.BLK", "T.DPLL", "B.RB", "T.TS", "T.MEAS", "T.CLS", "P.PAR", "I.PAR", "D.LUT"]
helper_need = {h: [r['id'] for r in R if h in r['prims'] and r['sw_budget'] < 10] for h in HELPER_PRIMS}

# H. deadlines
dl_rows = sorted([r for r in R if r['dl'] is not None], key=lambda r: r['dl'])

# I. timer widths
width_cov = {w: sum(1 for r in R if r['md_bits'] <= w) for w in (8, 10, 12, 14, 16, 20, 24, 27, 28, 32)}

# M. TX/RX duality
DUAL = [("P.DRV", "P.SMP"), ("B.SHO", "B.SHI"), ("T.DVAR", "T.CLS"), ("P.CLKO", "T.FOLW"), ("T.SCHED", "T.TS"), ("F.BRK", "T.MEAS"), ("B.CAR", None)]

# N. domain conversions
def conv(r):
    s = set(r['prims']); sc = set(r['sc']); out = []
    if sc & {"NRZ"}: out.append("value->level")
    if sc & {"NRZI", "MAN", "BMC"}: out.append("value->transition")
    if "T.DVAR" in s or "T.CLS" in s or sc & {"PW", "PD"}: out.append("value->duration")
    if "B.PSEL" in s or "P.PAR" in s: out.append("value->pin/lane")
    if "B.CAR" in s: out.append("value->carrier on/off")
    if sc & {"EVENT"}: out.append("event->time")
    if sc & {"RZ"}: out.append("value->pulse presence")
    return out
for r in R: r['conversions'] = conv(r)
conv_freq = Counter(c for r in R for c in r['conversions'])

json.dump(dict(records=R, freq=out['freq'], bricks=bfreq, families=fam, coverage=list(zip(chosen, covered_hist)),
               width_cov=width_cov, rules=rules, conv_freq=conv_freq, axis_counts={k: dict(v) for k, v in axis_counts.items()}),
          open('decomposition.json', 'w'), indent=1, default=str)

# ---------------- markdown generation ----------------
def plist(ids): return ", ".join(str(i) for i in ids)
L = []
L.append("# Protocol decomposition: computed tables (generated by analyze.py, 11 Dec 2026)\n")
L.append(f"Records: {N} protocols (catalogue IDs 1-134). Primitives defined: {len(PRIMS)}. Bricks: {len(BRICKS)}. Corrections applied from audit: {len(fixes.FIXES)}.\n")
L.append("## 1. Primitive frequency (how many of the 134 protocols use each primitive)\n")
for g in GROUP_ORDER:
    L.append(f"\n### {g}\n\n| Code | Name | Protocols | % | Protocol IDs |\n|---|---|---|---|---|")
    for p, (grp, nm, _) in PRIMS.items():
        if grp != g: continue
        L.append(f"| `{p}` | {nm} | {freq[p]} | {100*freq[p]/N:.0f}% | {plist(members[p])} |")
L.append("\n## 2. Classification axes\n")
for ax, (title, vals) in AXES.items():
    L.append(f"\n### {title}\n\n| Value | Meaning | Protocols |\n|---|---|---|")
    for v, d in vals.items():
        L.append(f"| {v} | {d} | {axis_counts[ax][v]} |")
L.append("\n### Timing reference x symbol code (protocol counts; a protocol can appear in several cells)\n")
scs = list(AXES['sc'][1]); trs = list(AXES['tr'][1])
L.append("| TR \\ SC | " + " | ".join(scs) + " |\n|---|" + "---|" * len(scs))
for t in trs:
    L.append(f"| {t} | " + " | ".join(str(trsc[(t, s)] or "") for s in scs) + " |")
L.append("\n## 3. Domain conversions (what physical quantity carries the value)\n\n| Conversion | Protocols |\n|---|---|")
for c, n in conv_freq.most_common(): L.append(f"| {c} | {n} |")
L.append("\n## 4. Lego bricks\n\n| Brick | Name | Definition | Protocols | % | IDs |\n|---|---|---|---|---|---|")
for b in BRICKS:
    L.append(f"| {b[0]} | {b[1]} | {b[2]} | {bfreq[b[0]]} | {100*bfreq[b[0]]/N:.0f}% | {plist(bmembers[b[0]])} |")
L.append("\n## 5. Association rules (if a protocol uses A it almost always also uses B)\n\nSupport >= 8 protocols, confidence >= 90%, lift >= 1.15, B used by <= 90% of all protocols.\n\n| A | => B | Both | P(B given A) | Lift |\n|---|---|---|---|---|")
for a, b, sup, conf, lift in rules: L.append(f"| `{a}` | `{b}` | {sup} | {100*conf:.0f}% | {lift:.2f} |")
L.append("\n## 6. Protocol families (Jaccard clustering of primitive sets, average linkage, cut at distance 0.52)\n")
for k, f in enumerate(fam, 1):
    names = "; ".join(f"{i} {BYID[i]['name']}" for i in f['ids'])
    L.append(f"\n### Family {k}: {len(f['ids'])} protocols, cohesion {f['cohesion']:.2f}\n\n- Members: {names}\n- Core primitives (in >= 75% of members): {' '.join('`'+p+'`' for p in f['core'])}\n- Distinguishing core primitives (used by < 40% of all protocols): {' '.join('`'+p+'`' for p in f['distinct']) or 'none'}")
L.append("\n## 7. Coverage curve: primitives supported (greedy order) vs protocols fully expressible\n\n| Step | Primitive added | Protocols fully covered |\n|---|---|---|")
for k, (p, c) in enumerate(zip(chosen, covered_hist), 1): L.append(f"| {k} | `{p}` | {c} |")
L.append("\n## 8. Timing budget per protocol\n\nsw_budget = ticks per bit / (pin events + data operations per bit). pin_budget = ticks per bit / pin events.\n\n| ID | Protocol | Ticks/bit | Pin events | Data ops | Branches | pin_budget | sw_budget | Class |\n|---|---|---|---|---|---|---|---|---|")
for r in budget_rows:
    L.append(f"| {r['id']} | {r['name']} | {r['bt']} | {r['st']} | {r['ops']} | {r['br']} | {r['pin_budget']:.1f} | {r['sw_budget']:.2f} | {r['budget_class'][0]} |")
cls = Counter(r['budget_class'] for r in R)
L.append("\n| Class | Protocols |\n|---|---|")
for c in sorted(cls): L.append(f"| {c} | {cls[c]} |")
L.append("\n### Helper candidates: primitives that occur in protocols whose sw_budget < 10 ticks\n\n| Primitive | Protocols with tight budget using it |\n|---|---|")
for h, ids in helper_need.items(): L.append(f"| `{h}` {PRIMS[h][1]} | {len(ids)}: {plist(ids)} |")
L.append("\n## 9. Response deadlines the engine itself must meet\n\n| ID | Protocol | Deadline (ticks) | Deadline (us) | Mechanism |\n|---|---|---|---|---|")
for r in dl_rows:
    mech = "in-bit" if "C.INBIT" in r['prims'] else ("response" if "C.RESP" in r['prims'] else ("follow-clock edge" if "T.FOLW" in r['prims'] else "own-clock sample/turnaround"))
    L.append(f"| {r['id']} | {r['name']} | {r['dl']} | {r['dl']/60:.2f} | {mech} |")
L.append("\n## 10. Longest single interval the engine must time (md) -> counter width\n\n| Width (bits) | Protocols whose longest interval fits | % |\n|---|---|---|")
for w, c in width_cov.items(): L.append(f"| {w} | {c} | {100*c/N:.0f}% |")
L.append("\n| ID | Protocol | Longest interval (ticks) | Bits |\n|---|---|---|---|")
for r in sorted(R, key=lambda r: -r['md']): L.append(f"| {r['id']} | {r['name']} | {r['md']} | {r['md_bits']} |")
L.append("\n## 11. Multiple timelines (C.MENG)\n\n" + "; ".join(f"{r['id']} {r['name']}" for r in R if "C.MENG" in r['prims']))
L.append("\n## 12. Primitives per protocol\n")
sizes = Counter(len(r['prims']) for r in R)
L.append(f"Min {min(sizes)}, max {max(sizes)}, mean {sum(len(r['prims']) for r in R)/N:.1f}.\n\n| Primitives | Protocols |\n|---|---|")
for k in sorted(sizes): L.append(f"| {k} | {sizes[k]} |")
open('03-analysis-tables.md', 'w').write("\n".join(L) + "\n")

# vocabulary doc
V = ["# Protocol decomposition: vocabulary (primitives, axes, bricks)\n",
     "Every protocol record uses only these codes, so all cross-protocol statistics are exact counts. Generated from vocab.py.\n"]
for g in GROUP_ORDER:
    V.append(f"\n## {g} primitives\n\n| Code | Name | Definition | Used by |\n|---|---|---|---|")
    for p, (grp, nm, d) in PRIMS.items():
        if grp == g: V.append(f"| `{p}` | {nm} | {d} | {freq[p]} |")
for ax, (title, vals) in AXES.items():
    V.append(f"\n## Axis `{ax}`: {title}\n\n| Value | Meaning |\n|---|---|")
    for v, d in vals.items(): V.append(f"| {v} | {d} |")
V.append("\n## Lego bricks (recurring compositions, assigned by rule)\n\n| Brick | Name | Definition |\n|---|---|---|")
for b in BRICKS: V.append(f"| {b[0]} | {b[1]} | {b[2]} |")
V.append("\n## Record fields\n\n| Field | Meaning |\n|---|---|\n| bt | ticks per bit/symbol/unit at the rate we intend to run |\n| st | pin-time events per unit (each needs its own moment) |\n| ops | data operations per unit if done by program (shift, CRC, stuff, parity, NRZI, compare) |\n| br | data-dependent decisions per unit |\n| dl | tightest deadline in ticks the engine must meet (None = host-paced) |\n| md | longest single interval in ticks the engine must time |\n| micro | per-unit micro-sequence in primitive notation |\n| split | what the engine must own vs what the host can own |")
V.append("\n## Audit corrections applied\n\n| ID | Field | Action | Value | Reason |\n|---|---|---|---|---|")
for f in fixes.FIXES: V.append(f"| {f[0]} | {f[1]} | {f[2]} | {f[3]} | {f[4]} |")
V.append("\n## Accepted exceptions\n")
for e in fixes.EXCEPTIONS: V.append(f"- {e[0]}: {e[1]}")
open('01-vocabulary.md', 'w').write("\n".join(V) + "\n")

def esc(x): return str(x).replace('|', '\\|')
# per-protocol sheets in 4 parts
parts = [(1, 34), (35, 68), (69, 102), (103, 134)]
for k, (a, b) in enumerate(parts, 1):
    S = [f"# Protocol decomposition sheets, IDs {a}-{b}\n", "Codes are defined in 01-vocabulary.md. Ticks are 60 MHz ticks (16.67 ns).\n"]
    for r in R:
        if not a <= r['id'] <= b: continue
        bn = ", ".join(f"{x} {next(bb[1] for bb in BRICKS if bb[0]==x)}" for x in r['bricks'])
        S.append(f"\n## {r['id']}. {r['name']}\n")
        S.append(f"| Field | Value |\n|---|---|")
        S.append(f"| Catalogue | {r['category']}; fit {r['fit']}; problem statement {r['ps']}; HFT relevance {r['hft']}; pins {r['pins']} |")
        S.append(f"| Role(s) analysed | {esc(r['roles'])} |")
        S.append(f"| Timing reference | {' '.join(r['tr'])} |")
        S.append(f"| Symbol code | {' '.join(r['sc'])} |")
        S.append(f"| Electrical mode | {' '.join(r['em'])} |")
        S.append(f"| Interaction | {' '.join(r['ip'])} |")
        S.append(f"| Value carried by | {', '.join(r['conversions'])} |")
        S.append(f"| Budget | {r['bt']} ticks/unit; {r['st']} pin events; {r['ops']} data ops; {r['br']} branches -> pin {r['pin_budget']:.1f}, software {r['sw_budget']:.2f} ticks/op ({r['budget_class']}) |")
        S.append(f"| Deadline | {('%d ticks (%.2f us)' % (r['dl'], r['dl']/60)) if r['dl'] is not None else 'none for the engine'} |")
        S.append(f"| Longest interval | {r['md']} ticks ({r['md_bits']} bits) |")
        S.append(f"| Framing | {esc(r['frame'])} |")
        S.append(f"| Integrity | {esc(r['integ'])} |")
        S.append(f"| Hierarchy | {esc(r['hier'])} |")
        S.append(f"| Micro-sequence | {esc(r['micro'])} |")
        S.append(f"| Primitives ({len(r['prims'])}) | {' '.join('`'+p+'`' for p in sorted(r['prims'], key=lambda p: (GROUP_ORDER.index(PRIMS[p][0]), p)))} |")
        S.append(f"| Bricks | {bn} |")
        S.append(f"| Engine vs host | {esc(r['split'])} |")
        S.append(f"| Notes | {esc(r['notes'] or '-')} |")
    open(f'02-protocol-sheets-{k}.md', 'w').write("\n".join(S) + "\n")

# console summary
print("budget classes", dict(cls))
print("bricks", bfreq.most_common())
print("top prims", freq.most_common(25))
print("rare prims", sorted(freq.items(), key=lambda x: x[1])[:20])
print("families", [(len(f['ids']), round(f['cohesion'],2), f['ids'][:8], f['distinct'][:6]) for f in fam])
print("coverage", list(zip(chosen, covered_hist))[:45])
print("width_cov", width_cov)
print("conv", conv_freq)
print("rules", len(rules)); [print(x) for x in rules[:40]]
print("deadlines", [(r['id'], r['dl']) for r in dl_rows])
print("helper_need", {h: len(v) for h, v in helper_need.items()})
print("sizes", sorted(sizes.items()))
# ---- extra cuts appended ----
X2 = []
bt_bits = {r['id']: max(1, math.ceil(math.log2(r['bt'] + 1))) for r in R}
X2.append("\n## 13. Bit-time width: ticks per bit/unit -> bits needed for a per-bit delay/divider field\n\n| Width (bits) | Protocols whose bit time fits | % |\n|---|---|---|")
for w in (2, 3, 4, 5, 6, 8, 10, 12, 16, 20, 24, 26):
    c = sum(1 for v in bt_bits.values() if v <= w); X2.append(f"| {w} | {c} | {100*c/N:.0f}% |")
X2.append("\n## 14. Same-tick fusion: protocols with <= 4 ticks per pin event (each instruction must also move pins)\n\n| ID | Protocol | Ticks/bit | Pin events/bit | Ticks per pin event |\n|---|---|---|---|---|")
fus = sorted([r for r in R if r['pin_budget'] <= 4], key=lambda r: r['pin_budget'])
for r in fus: X2.append(f"| {r['id']} | {r['name']} | {r['bt']} | {r['st']} | {r['pin_budget']:.1f} |")
X2.append(f"\n{len(fus)} protocols need fusion at their target rate. With <= 8 ticks per pin event: {sum(1 for r in R if r['pin_budget'] <= 8)}.")
X2.append("\n## 15. Rare primitives (used by <= 3 protocols) - candidates for generic mechanisms rather than dedicated hardware\n\n| Primitive | Protocols |\n|---|---|")
for p in PRIMS:
    if freq[p] <= 3: X2.append(f"| `{p}` {PRIMS[p][1]} | {', '.join(str(i)+' '+BYID[i]['name'] for i in members[p])} |")
X2.append("\n## 16. Branches per unit and pin events per unit\n")
X2.append("| Branches per unit | Protocols |\n|---|---|")
for k, v in sorted(Counter(r['br'] for r in R).items()): X2.append(f"| {k} | {v} |")
X2.append("\n| Pin events per unit | Protocols |\n|---|---|")
for k, v in sorted(Counter(r['st'] for r in R).items()): X2.append(f"| {k} | {v} |")
X2.append("\n## 17. Group-level usage: protocols using at least one primitive of each group\n\n| Group | Protocols |\n|---|---|")
for g in GROUP_ORDER:
    X2.append(f"| {g} | {sum(1 for r in R if any(PRIMS[p][0]==g for p in r['prims']))} |")
open('03-analysis-tables.md', 'a').write("\n".join(X2) + "\n")
print("bt_bits cov", [(w, sum(1 for v in bt_bits.values() if v <= w)) for w in (2,3,4,5,6,8,10,12,16,20,24,26)])
print("fusion", [(r['id'], round(r['pin_budget'],1)) for r in fus])
print("coverage full", list(zip(chosen, covered_hist)))
