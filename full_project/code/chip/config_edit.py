"""src/config.json of the skeleton -> real chip: only the build defines are new (clock gates and the hand-mapped carry tree, D62, D64)."""
import sys
f = sys.argv[1]; s = open(f).read(); a = '  "SYNTH_STRATEGY": "AREA 0",\n'; assert s.count(a) == 1
if "VERILOG_DEFINES" not in s:
    s = s.replace(a, a + '  "//": "Real RTL: clock-gate cells instead of hold multiplexers (-10 % area) and the hand-mapped prefix adder (D62, D64). The linter checks the plain version.",\n'
                  '  "VERILOG_DEFINES": ["PTV_ICG", "PTV_CELLS"],\n  "LINTER_DEFINES": ["PTV_LINT"],\n')
open(f, "w").write(s)
