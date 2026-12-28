#!/bin/bash
# setup.sh: what build 3 needs on top of `setup_tools.sh all`: fast corner, cocotb, the official Icarus 13 with the unmodified IHP cell models, Tiny Tapeout's
# project checker, LibreLane's synthesis script. About 2 minutes.
set -e; T=${TOOLS:-/home/claude}; H=$(dirname "$(readlink -f "$0")"); cd $T; C=e73adb4045731ddec21634146d536380057f6a26; chmod +x $H/*.sh $H/*/*.sh
ve/bin/pip -q install cocotb==2.1.0 pytest==8.4.2 pyosys==0.72 click pyyaml
if [ ! -s pdk/sram_fast.lib ]; then
    S=$(mktemp -d); git clone -q --filter=blob:none --no-checkout https://github.com/IHP-GmbH/IHP-Open-PDK.git $S/p; g() { git -C $S/p "$@"; }
    g show $C:ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/lib/sg13cmos5l_stdcell_fast_1p32V_m40C.lib > pdk/sg13cmos5l_stdcell_fast_1p32V_m40C.lib
    mkdir -p pdkroot; g archive $C ihp-sg13cmos5l/libs.ref/sg13cmos5l_stdcell/{verilog,gds} ihp-sg13cmos5l/libs.ref/sg13cmos5l_io/verilog ihp-sg13cmos5l/libs.tech/librelane ihp-sg13{cmos5l,g2}/libs.tech/klayout/tech/drc ihp-sg13cmos5l/libs.tech/klayout/python/sg13cmos5l_pycell_lib/sg13cmos5l_tech_mod.json | tar x -C pdkroot
    g show $C:ihp-sg13g2/libs.ref/sg13g2_sram/lib/RM_IHPSG13_1P_64x16_c2_fast_1p32V_m55C.lib > pdk/sram_fast.lib
fi
[ -d iv13 ] || { mkdir iv13; curl -fsSL -o iv13/iv.deb https://github.com/TinyTapeout/iverilog/releases/download/v13.0/iverilog_13.0-1_amd64.deb; dpkg-deb -x iv13/iv.deb iv13/x; }
[ -d tt-support-tools ] || git clone -q --depth 1 https://github.com/TinyTapeout/tt-support-tools.git
[ -x ttve/bin/python ] || { python3 -m venv ttve; ttve/bin/pip -q install --only-binary :all: gitpython pyyaml chevron configupdater klayout gdstk cairosvg mistune python-frontmatter requests numpy matplotlib; }
[ -d ll ] || { ve/bin/pip download -q --no-deps -d /tmp librelane==3.1.0rc1; python3 -m zipfile -e /tmp/librelane-3.1.0rc1-*.whl ll; }
echo "build 3 tools ready"
