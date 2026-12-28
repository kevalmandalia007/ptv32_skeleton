#!/bin/bash
# pnr.sh DIR : runs pnr.tcl on DIR/net.v and prints the summary
export D=$1 W=${W:-404.64} DENS=${DENS:-0.6}; ${TOOLS:-/home/claude}/or/or.sh $(dirname "$(readlink -f "$0")")/pnr.tcl > $D/pnr.log 2>&1; grep -E 'RESULT|ERROR' $D/pnr.log | sed "s|^|$(basename $D): |"
