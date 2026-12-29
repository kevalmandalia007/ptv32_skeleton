#!/bin/bash
# setup_tools.sh [sim|all]: everything the scripts of this folder need, on a fresh Ubuntu 24.04 machine with access to GitHub, PyPI and conda.
#   sim (default): Verilator, Icarus, PyPy, Yosys and z3: simulation, proofs, FPGA mapping
#   all:           also the IHP cell library, the skeleton repository and OpenROAD: area, timing, gate-level simulation
# Goes to $TOOLS (default /home/claude); steps that are already done are skipped.
set -e
chmod +x "$(dirname "$0")"/sim/*.sh "$(dirname "$0")"/syn/*.sh                      # the flag is lost in the text bundle
T=${TOOLS:-/home/claude}; W=${1:-sim}; mkdir -p "$T"; cd "$T"
need() { for c in "$@"; do command -v "$c" > /dev/null || return 1; done; }
need verilator iverilog pypy3 zstd || { apt-get update -qq; apt-get install -y -qq iverilog verilator pypy3 libtcl8.6 zstd > /dev/null; }
[ -x ve/bin/yowasp-yosys ] || { python3 -m venv ve; ve/bin/pip -q install yowasp-yosys==0.72.0.0.post1310 z3-solver==5.5.0.0; }
echo "simulation tools ready"
[ "$W" = all ] || exit 0

if [ ! -f pdk/cells_udp.v ]; then                       # the PDK version of the Tiny Tapeout flow (ttihp27a)
    C=e73adb4045731ddec21634146d536380057f6a26; mkdir -p pdk; S=$(mktemp -d)
    git clone -q --filter=blob:none --no-checkout https://github.com/IHP-GmbH/IHP-Open-PDK.git "$S/p"
    L=ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell; G=ihp-sg13g2/libs.ref/sg13g2_sram
    get() { git -C "$S/p" show "$C:$1" > "pdk/$2"; }
    for c in slow_1p08V_125C typ_1p20V_25C; do get $L/lib/sg13cmos5l_stdcell_$c.lib sg13cmos5l_stdcell_$c.lib; done
    get $L/lef/sg13cmos5l_stdcell.lef sg13cmos5l_stdcell.lef; get $L/lef/sg13cmos5l_tech.lef sg13cmos5l_tech.lef
    get $G/lib/RM_IHPSG13_1P_64x16_c2_slow_1p08V_125C.lib sram_slow.lib
    get $G/verilog/RM_IHPSG13_1P_64x16_c2.v sram.v; get $G/verilog/RM_IHPSG13_1P_core_behavioral.v sram_core.v
    get $L/verilog/sg13cmos5l_stdcell.v cells.v; get $L/verilog/sg13cmos5l_udp.v cells_udp.v
    python3 - pdk/cells.v <<'P'
import re, sys                                          # Icarus runs no timing checks: drop them and the delayed copies of the pins they drive
f = sys.argv[1]; t = re.sub(r"specify.*?endspecify", "", open(f).read(), flags=re.S)
t = re.sub(r"wire delayed_[^;]*;", "", t).replace("reg notifier;", "reg notifier = 0;"); open(f, "w").write(re.sub(r"delayed_(\w+)", r"\1", t))
P
fi
[ -d repo ] || git clone -q https://github.com/kevalmandalia007/ptv32_skeleton repo        # known-good layout baseline: 0690178
if [ ! -f or/or.sh ]; then                              # OpenROAD as a plain unpacked conda package with the libraries it was built for
    F=https://conda.anaconda.org/conda-forge/linux-64; mkdir -p or orlib; S=$(mktemp -d)
    unpack() { curl -fsSL --retry 5 --retry-all-errors "$1" -o "$S/a"; tar xjf "$S/a" -C "$2"; }
    unpack https://conda.anaconda.org/litex-hub/linux-64/openroad-2.0_12381_g01bba3695-20240223_100318_py310.tar.bz2 or
    for p in fmt-8.1.1-h4bd325d_0 spdlog-1.9.2-h4bd325d_1 boost-cpp-1.73.0-h9359b55_3 icu-64.2-he1b5a44_1 qt-5.9.7-h0c104cb_3; do unpack $F/$p.tar.bz2 orlib; done
    for p in python-3.10.22-h267e890_0_cpython jpeg-9e-h0b41bf4_3; do
        curl -fsSL --retry 5 --retry-all-errors $F/$p.conda -o "$S/$p.zip"; python3 -m zipfile -e "$S/$p.zip" "$S/$p"; zstd -dc "$S/$p"/pkg-*.tar.zst | tar x -C orlib; done
    printf '#!/bin/bash\nexport LD_LIBRARY_PATH=%s/orlib/lib PYTHONHOME=%s/orlib QT_QPA_PLATFORM=offscreen\nexec %s/or/bin/openroad -exit -no_init -threads 2 "$@"\n' "$T" "$T" "$T" > or/or.sh
    chmod +x or/or.sh
fi
mkdir -p pnr; echo "layout tools ready"
