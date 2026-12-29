#!/bin/bash
# clockgate_drc.sh: foundry design rules (the deck of the Tiny Tapeout precheck) on the clock-gate cell between filler cells, on a control cell, and on a copy with a
# planted error. Needs KLayout with Ruby (apt install klayout). 0.28 does not know "absolute" in the angle rules: replaced in a copy of the deck.
T=${TOOLS:-/home/claude}; W=$(mktemp -d); cp -r $T/pdkroot/ihp-sg13cmos5l $T/pdkroot/ihp-sg13g2 $W; cd $W; export QT_QPA_PLATFORM=offscreen
find . -name "*.drc" -type f -exec sed -i -E 's/\.without_angle\(0, absolute\)/.without_angle(0)/g; s/\.without_angle\(([0-9]+), absolute\)/.without_angle(\1).without_angle(-\1)/g; s/\.with_angle\(45, absolute\)/.with_angle(45)/g' {} +
cat > mk.py <<'P'
import pya
for c in ("lgcp_1", "dfrbpq_1", "bad"):
    ly = pya.Layout(); ly.read("ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/gds/sg13cmos5l_stdcell.gds"); top = ly.create_cell("T"); x = 0
    for n in ("fill_8", "fill_8", "lgcp_1" if c == "bad" else c, "fill_8", "fill_8"):
        k = ly.cell("sg13cmos5l_" + n); b = k.bbox(ly.layer(189, 4)); b = k.bbox() if b.empty() else b; top.insert(pya.CellInstArray(k.cell_index(), pya.Trans(x - b.left, 0))); x += b.width()
    if c == "bad": top.shapes(ly.layer(8, 0)).insert(pya.Box(-2000, 0, -1950, 50))
    for t in list(ly.top_cells()):
        if t.name != "T": t.prune_cell()
    ly.write(c + ".gds")
P
klayout -b -r mk.py
for c in lgcp_1 dfrbpq_1 bad; do klayout -b -r ihp-sg13cmos5l/libs.tech/klayout/tech/drc/ihp-sg13cmos5l.drc -rd input=$W/$c.gds -rd topcell=T -rd report=$W/$c.lyrdb -rd log=$W/$c.log -rd run_mode=deep -rd threads=1 > $c.out 2>&1; echo "$c: exit $?, $(grep -c '<item>' $c.lyrdb) violations"; done
