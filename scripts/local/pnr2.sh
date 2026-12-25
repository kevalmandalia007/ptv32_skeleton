#!/bin/bash
export N=$1 DENS=${DENS:-0.6} ADJ=${ADJ:-0.3} MACROS=${MACROS:-/home/claude/sweep/macros_base.tcl} CTS=${CTS:-0} ITERS=${ITERS:-50} GPLARGS="${GPLARGS--routability_driven}"
export TAG=${TAG:-pnr} NOGRT=${NOGRT:-0}
timeout ${TMO:-1500} /home/claude/orenv/or -exit -no_init -threads ${THR:-1} /home/claude/sweep/pnr2.tcl > /home/claude/sweep/$N/$TAG.log 2>&1; echo "rc $?"
