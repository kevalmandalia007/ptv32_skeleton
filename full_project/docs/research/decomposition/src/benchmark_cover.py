import json, csv
from collections import Counter
d=json.load(open('decomposition.json')); R=d['records']
from vocab import PRIMS, BRICKS
need=set(PRIMS)
S={r['id']:set(r['prims']) for r in R}; name={r['id']:r['name'] for r in R}
# family index per protocol
fam={}
for k,f in enumerate(d['families'],1):
    for i in f['ids']: fam[i]=k
# greedy set cover of primitives; tie-break: prefer protocols from families not yet represented, then lower id
chosen=[]; covered=set()
while covered!=need:
    best=max(S, key=lambda i:(len(S[i]-covered), fam[i] not in {fam[c] for c in chosen}, -i))
    chosen.append(best); covered|=S[best]
print("min cover (greedy):",len(chosen))
for i in chosen: print(i,name[i],"family F%d"%fam[i])
# also ensure every family with >=2 members is represented
missing=[k for k,f in enumerate(d['families'],1) if len(f['ids'])>=2 and k not in {fam[c] for c in chosen}]
print("families not represented:",missing)
# add one representative per missing family: member with most primitives
extra=[]
for k in missing:
    f=d['families'][k-1]; rep=max(f['ids'], key=lambda i:len(S[i])); extra.append(rep)
print("extra reps:",[(i,name[i]) for i in extra])
json.dump(dict(cover=chosen, extra=extra), open('benchmark_cover.json','w'))
# CSV export: one row per protocol, bricks as columns
with open('decomposition-matrix.csv','w',newline='') as fh:
    w=csv.writer(fh)
    bids=[b[0] for b in BRICKS]
    w.writerow(["ID","Protocol","Family","Timing reference","Symbol code","Electrical mode","Interaction","Ticks/unit","Pin events/unit","Data ops/unit","Branches/unit","sw budget (ticks/op)","Budget class","Deadline (ticks)","Longest interval (ticks)","Primitives (count)","Primitives"]+[f"{b[0]} {b[1]}" for b in BRICKS])
    for r in R:
        w.writerow([r['id'],r['name'],f"F{fam[r['id']]}"," ".join(r['tr'])," ".join(r['sc'])," ".join(r['em'])," ".join(r['ip']),r['bt'],r['st'],r['ops'],r['br'],round(r['sw_budget'],2),r['budget_class'][0],r['dl'] if r['dl'] is not None else "",r['md'],len(r['prims'])," ".join(sorted(r['prims']))]+[1 if b in r['bricks'] else 0 for b in bids])
print("csv rows",len(R))
