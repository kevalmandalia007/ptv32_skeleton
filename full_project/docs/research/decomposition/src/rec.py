RECS = []
def P(id, roles, tr, sc, em, ip, bt, st, ops, br, dl, md, frame, integ, hier, micro, prims, split, notes):
    """One protocol decomposition.
    bt   = ticks per bit/symbol (or per smallest repeating unit) at the rate we intend to run (60 MHz ticks)
    st   = pin-time events per bit/unit (drive, clock edge, sample, wait points that need their own moment)
    ops  = data-path operations per bit/unit if done in software (shift, CRC, stuff, parity, NRZI, compare...)
    br   = data-dependent decisions per bit/unit in the inner loop
    dl   = tightest response deadline in ticks that the engine (not the host) must meet, else None
    md   = longest single interval in ticks the engine itself must time
    """
    RECS.append(dict(id=id, roles=roles, tr=tr.split(), sc=sc.split(), em=em.split(), ip=ip.split(),
                     bt=bt, st=st, ops=ops, br=br, dl=dl, md=md, frame=frame, integ=integ, hier=hier,
                     micro=micro, prims=prims.split(), split=split, notes=notes))
