#!/usr/bin/env bash
# PTV-32 skeleton: local Tiny Tapeout hardening (IHP SG13CMOS5L, 8x4, 60 MHz).
#
#   ./scripts/harden.sh setup      one-time: venv, tt-support-tools, LibreLane, image pull
#   ./scripts/harden.sh run 0      harden with FILL=0 (skeleton only, ~368k um^2 logic)
#   ./scripts/harden.sh run 7      harden with FILL=7 (adds ~38k um^2 -> full v1.1 size)
#   ./scripts/harden.sh precheck 7 local TT precheck on results/fill7 (needs nix)
#   ./scripts/harden.sh all        setup + run 0 + run 7 + report both
#
# Results of each run are copied to results/fillN/ (runs/wokwi is overwritten by the next run).
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$PWD

# Pins: match TinyTapeout/tt-gds-action@ttihp27a for ihp-sg13cmos5l
export PDK=ihp-sg13cmos5l
export PDK_ROOT=${PDK_ROOT:-$HOME/ttsetup/pdk}
export LIBRELANE_TAG=${LIBRELANE_TAG:-3.1.0rc1}
VENV=${VENV:-$HOME/ttsetup/venv}
PRECHECK_PDK_VERSION=e73adb4045731ddec21634146d536380057f6a26   # precheck@ttihp27a

act() { source "$VENV/bin/activate"; }

setup() {
  command -v docker >/dev/null || { echo "Docker missing: see RUNBOOK.md step 1"; exit 1; }
  docker info >/dev/null 2>&1 || { echo "Docker not usable by $USER (group? daemon?): see RUNBOOK.md step 1"; exit 1; }
  py=$(command -v python3.13 || command -v python3.12 || command -v python3.11 || command -v python3)
  "$py" -c 'import sys; assert sys.version_info >= (3,11), sys.version' \
    || { echo "need Python >= 3.11"; exit 1; }
  mkdir -p "$PDK_ROOT" "$(dirname "$VENV")"
  [ -d "$VENV" ] || "$py" -m venv "$VENV"
  act
  pip install -q --upgrade pip
  [ -d tt ] || git clone -q https://github.com/TinyTapeout/tt-support-tools tt
  pip install -q -r tt/requirements.txt
  pip install -q "librelane==$LIBRELANE_TAG"
  docker pull "ghcr.io/librelane/librelane:$LIBRELANE_TAG"
  [ -d .git ] || { git init -q; git add -A; git -c user.name=ptv -c user.email=ptv@local commit -qm "skeleton"; }
  ./tt/tt_tool.py --pdk $PDK --check-docs
  echo "setup OK (PDK will be downloaded into $PDK_ROOT by the first run)"
}

run() {
  local n=${1:?FILL value, e.g. 0 or 7}
  act
  sed -i -E "s/(parameter FILL = )[0-9]+/\1$n/" src/project.v
  grep -q "parameter FILL = $n" src/project.v
  ./tt/tt_tool.py --pdk $PDK --create-user-config
  local t0=$(date +%s)
  ./tt/tt_tool.py --pdk $PDK --harden 2>&1 | tee "harden_fill$n.log"
  echo "harden time: $(( ($(date +%s)-t0)/60 )) min"
  ./tt/tt_tool.py --pdk $PDK --print-warnings  > "warnings_fill$n.txt" 2>&1 || true
  ./tt/tt_tool.py --pdk $PDK --print-stats     > "stats_fill$n.txt"    2>&1 || true
  ./tt/tt_tool.py --pdk $PDK --print-cell-category > "cells_fill$n.txt" 2>&1 || true
  ./tt/tt_tool.py --pdk $PDK --create-tt-submission || true
  ./tt/tt_tool.py --pdk $PDK --create-png || echo "(png needs librsvg2-bin + pngquant)"
  rm -rf "results/fill$n"; mkdir -p "results/fill$n"
  cp -r runs/wokwi "results/fill$n/run"
  [ -d tt_submission ] && cp -r tt_submission "results/fill$n/"
  mv "harden_fill$n.log" "warnings_fill$n.txt" "stats_fill$n.txt" "cells_fill$n.txt" "results/fill$n/"
  ls gds_render*.png >/dev/null 2>&1 && cp gds_render*.png "results/fill$n/" || true
  python3 scripts/report.py "results/fill$n/run" | tee "results/fill$n/summary.txt" || true
}

precheck() {
  local n=${1:?FILL value}
  act
  command -v nix-shell >/dev/null || { echo "nix missing: see RUNBOOK.md step 6 (or use the GitHub precheck)"; exit 1; }
  pip install -q -r tt/precheck/requirements.txt
  # precheck pins its own PDK commit; fetch it next to the run PDK
  local PR=$HOME/ttsetup/pdk-precheck
  mkdir -p "$PR"
  ciel enable --pdk-root "$PR" --pdk ihp-sg13cmos5l "$PRECHECK_PDK_VERSION"
  local gds; gds=$(ls "$ROOT/results/fill$n/tt_submission/"*.gds* | head -1)
  (cd tt/precheck && PDK_ROOT=$PR PDK=$PDK nix-shell --run "python precheck.py --gds $gds --tech $PDK") \
    2>&1 | tee "results/fill$n/precheck.log"
  cp -r tt/precheck/reports "results/fill$n/precheck_reports" || true
}

case "${1:-}" in
  setup) setup ;;
  run) run "${2:-}" ;;
  precheck) precheck "${2:-}" ;;
  all) setup; run 0; run 7; echo; cat results/fill0/summary.txt results/fill7/summary.txt ;;
  *) sed -n 2,11p "$0"; exit 1 ;;
esac
