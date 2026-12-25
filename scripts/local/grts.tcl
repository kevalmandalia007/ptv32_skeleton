set P /home/claude/ext/pdkl; set O /home/claude/sweep/$::env(N)
read_db $O/$::env(TAG).odb
set_routing_layers -signal Metal2-Metal4 -clock Metal2-Metal4
set_global_routing_layer_adjustment Metal2-Metal4 $::env(ADJ)
proc ob {l a b c d} { odb::dbObstruction_create [ord::get_db_block] [[ord::get_db_tech] findLayer $l] [expr int($a*1000)] [expr int($b*1000)] [expr int($c*1000)] [expr int($d*1000)] }
foreach x {273.12 677.76 1082.40 1352.16} { set r [expr $x+236.8]
  if {$::env(MODE) eq "m4"} { ob Metal4 $x 3.78 $r 68.14; ob Metal4 $x 638.82 $r 703.18 }
  if {$::env(MODE) eq "strip"} { foreach l {Metal2 Metal3 Metal4} { ob $l $x 0 $r 66.94; ob $l $x 640.02 $r 710.64 } } }
global_route -guide_file $O/$::env(MODE).guide -congestion_iterations 50 -verbose -allow_congestion
write_db $O/$::env(MODE)_grt.odb
exit
