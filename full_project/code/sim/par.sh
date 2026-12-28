#!/bin/bash
# par.sh SECONDS SEED0 [CLOCKS]: two fuzz jobs side by side
for k in 0 1; do timeout $(( $1 + 60 )) pypy3 fuzz.py $(( $2 + k )) $1 $3 2>&1 | cut -c1-900 & done; wait
