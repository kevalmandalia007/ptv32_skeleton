# Run: D=RUNDIR SYN=$PWD W=404.64 DENS=0.6 or.sh groute.tcl
# After placement and repair (pnr.tcl): global routing, then timing with parasitics from the routes instead of straight-line guesses.
set ::stop_before_exit 1
source $::env(SYN)/pnr.tcl
set_global_routing_layer_adjustment Metal2-Metal4 0.05
global_route -allow_congestion -verbose
estimate_parasitics -global_routing
puts "RESULT routed estimate [sta::worst_slack_corner [sta::cmd_corner] max] hold [sta::worst_slack_corner [sta::cmd_corner] min]"
repair_timing -setup -setup_margin 5 -max_buffer_percent 40
puts "RESULT routed estimate, repaired [sta::worst_slack_corner [sta::cmd_corner] max]"
exit
