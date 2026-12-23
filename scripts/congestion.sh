#!/usr/bin/env bash
# Print the global-routing congestion table of the current run (step *-openroad-globalrouting).
# Rule of thumb for this design: Metal3 Usage <= ~90% -> let detailed routing run; above ~100% -> stop (Ctrl+C).
cd "$(dirname "$0")/.."
f=$(ls runs/wokwi/*-openroad-globalrouting/openroad-globalrouting.log 2>/dev/null | tail -1)
[ -n "$f" ] || { echo "global routing has not run yet; last step: $(ls runs/wokwi | grep -E '^[0-9]' | tail -1)"; exit 0; }
grep -A9 "Final congestion report" "$f" || echo "global routing still running..."
