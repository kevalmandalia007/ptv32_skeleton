import json, subprocess, sys, os
R = "/home/claude/r3/src"; L = "/home/claude/ref/ll/librelane"; P = "/home/claude/pdk"; K = "/home/claude/pdkroot/ihp-sg13cmos5l/libs.tech/librelane/sg13cmos5l_stdcell/"
uc = json.load(open(R + "/user_config.json"))
c = dict(DESIGN_NAME=uc["DESIGN_NAME"], VERILOG_FILES=[f.replace("dir::", R + "/") for f in uc["VERILOG_FILES"]], VERILOG_DEFINES=["PTV_ICG", "PTV_CELLS"], PDK="ihp-sg13cmos5l", STD_CELL_LIBRARY="sg13cmos5l_stdcell", PAD_CELL_LIBRARY="sg13cmos5l_io", CLOCK_PERIOD=16.667,
  SYNTH_DRIVING_CELL="sg13cmos5l_buf_4/X", OUTPUT_CAP_LOAD=6.0, SYNTH_BUFFER_CELL="sg13cmos5l_buf_1/A/X", SYNTH_TIEHI_CELL="sg13cmos5l_tiehi/L_HI", SYNTH_TIELO_CELL="sg13cmos5l_tielo/L_LO", SYNTH_STRATEGY="AREA 0", SYNTH_LATCH_MAP=K + "latch_map.v", SYNTH_TRISTATE_MAP=K + "tribuff_map.v",
  SYNTH_PARAMETERS=[], SYNTH_SHOW=False, SYNTH_STAT_STDCELLS_ONLY=True, SYNTH_AUTONAME=False, SYNTH_ABC_NEW=False, SYNTH_ABC_DFF=False, SYNTH_ABC_STRATEGY_SCRIPT=None, SYNTH_DIRECT_WIRE_BUFFERING=True, SYNTH_SPLITNETS=True, SYNTH_HIERARCHY_MODE="flatten", SYNTH_SHARE_RESOURCES=True, SYNTH_ADDER_TYPE="YOSYS",
  SYNTH_ELABORATE_ONLY=False, SYNTH_MUL_BOOTH=True, SYNTH_TIE_UNDEFINED="low", SYNTH_WRITE_NOATTR=True, SYNTH_NORMALIZE_SINGLE_BIT_VECTORS=True, SYNTH_ARITH_TREE=True, SYNTH_ABC_BUFFERING=False, SYNTH_ABC_LEGACY_REFACTOR=False, SYNTH_ABC_LEGACY_REWRITE=False, SYNTH_ABC_USE_MFS3=False, SYNTH_ABC_AREA_USE_NF=False, SYNTH_SIZING=False, MAX_FANOUT_CONSTRAINT=10, MAX_TRANSITION_CONSTRAINT=None)
class D(dict):
    pass
for k in "SYNTH_KEEP_HIERARCHY_INSTANCES SYNTH_KEEP_HIERARCHY_MODULES SYNTH_KEEP_HIERARCHY_MIN_COST SYNTH_CLOCKGATE_MIN_WIDTH SYNTH_CLOCKGATE_POSEDGE_ICG SYNTH_CLOCKGATE_NEGEDGE_ICG SYNTH_CLOCKGATE_TIE_LO SYNTH_EXTRA_MAPPING_FILE SYNTH_FA_MAP SYNTH_CSA_MAP SYNTH_RCA_MAP USE_SLANG SLANG_ARGUMENTS GHDL_ARGUMENTS VHDL_FILES".split(): c[k] = None
ex = [l.strip() for l in open(K + "pnr_exclude.cells") if l.strip() and l[0] != "#"]; lib = P + "/sg13cmos5l_stdcell_typ_1p20V_25C.lib"
json.dump(c, open("config.json", "w")); json.dump(dict(blackbox_models=[lib, P + "/sram_slow.lib"], libs_synth=[lib], all_libs=[lib, P + "/sram_slow.lib"], excluded_cell_patterns=ex), open("extra.json", "w"))
os.environ["PYTHONPATH"] = L + "/scripts/pyosys"; os.makedirs("out", exist_ok=True)
r = subprocess.run([sys.executable, L + "/scripts/pyosys/synthesize.py", "--config-in", "config.json", "--extra-in", "extra.json", "--output", "out/nl.v"], capture_output=True, text=True); open("log", "w").write(r.stdout + r.stderr); print(r.returncode, r.stderr[-600:])
