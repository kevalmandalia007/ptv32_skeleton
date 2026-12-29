"""Table of all 134 catalogue protocols: test, engines, memory words, pads, highest rate. Runs every test once in the plain simulator to collect what it uses.   coverage.py > table.md"""
import catalogue as K, board, cosim, csv, io, lockhost, os, sys
import regress, risk, families
board.Board.step, board.Board.run = K._step, K._run; cosim.Host = board.Host = lockhost.Iss_host; board.Board.cosim = False
ALL = {**regress.T, **risk.T, **families.T}; use = []; _eng = board.Board.eng; NAME = {tuple(v[:0]): k for k, v in ()}
def eng(b, k, words, owns=(), q=(), **cfg): use.append((id(b), k, len(words), len(set(owns)), cfg.get("in_base", None), bool(cfg.get("paired")))); return _eng(b, k, words, owns, q, **cfg)
board.Board.eng = eng; _load = board.load
def look(fn):
    use.clear(); keep.clear(); K.SCALE.clear(); fn(); sc[fn] = max(K.SCALE, default=1); d = {}
    for b, k, n, o, i, p in use: d.setdefault((b, k), []).append((n, p))
    e = max(len(v) + sum(n > 64 or p for n, p in v) for v in d.values()); w = max(n for v in d.values() for n, p in v); return e, w
keep = []; sc = {}; _init = board.Board.__init__
def init(s): _init(s); keep.append(s)               # boards stay alive, so their ids stay different
board.Board.__init__ = init
P = os.environ.get("CAT", "/mnt/project/research_protocol-catalogue-full.csv"); rows = [r for r in csv.reader(open(P))][1:]; F = {r[0]: r for r in csv.reader(open(os.environ.get("FAM", "/mnt/project/research_decomposition_decomposition-matrix.csv")))}; memo = {}
print("| ID | Protocol | Family | Test | Engine slots | Longest program, words | Conditions of the test |\n|---|---|---|---|---|---|---|"); fam = {}
for r in rows:
    i = int(r[0]); own = i in K.C; nm = K.C[i].__name__ if own else K.DONE[i]; f = [K.C[i]] if own else [ALL[x] for x in nm.split() if x in ALL]
    u = [memo.setdefault(g, look(g) if g not in memo else memo[g]) for g in f]; fm = F[r[0]][2] if r[0] in F else "?"; fam.setdefault(fm, []).append(i)
    print(f"| {i} | {r[1]} | {fm} | {'cat ' + str(i) if own else nm} | {max(x[0] for x in u)} | {max(x[1] for x in u)} | {'; '.join(x for x in (K.NOTE.get(i, ''), f'slowest part {max(sc[g] for g in f)} times faster than real time' if max(sc[g] for g in f) > 1 else '') if x)} |", flush=True)
print(f"\n{len(rows)} protocols, {len(fam)} families: " + ", ".join(f"{k} ({len(v)})" for k, v in sorted(fam.items(), key=lambda x: int(x[0][1:]) if x[0][1:].isdigit() else 0)))
