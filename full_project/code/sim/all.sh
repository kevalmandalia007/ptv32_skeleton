#!/bin/bash
# all.sh [FUZZ-SECONDS]: every check that needs no PDK. Any FAIL line or a non-zero count of failures is a problem.
cd "$(dirname "$0")"; S=${1:-120}; rm -rf build4; ./build.sh || exit 1
for t in regress risk families extremes; do echo "== $t"; pypy3 $t.py | grep -E "FAIL|not exercised" ; done
echo "== decoder"; python3 decode_check.py | tail -2
echo "== four engines + link"; pypy3 quad.py $RANDOM $S
echo "== random programs"; ./par.sh $S $RANDOM 600
