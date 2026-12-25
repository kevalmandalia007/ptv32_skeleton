read_db $::env(DB)
set n 0; array set c {}; set ex {}
foreach i [[ord::get_db_block] getInsts] {
  set b [$i getBBox]; set x0 [expr [$b xMin]/1000.0]; set x1 [expr [$b xMax]/1000.0]; set y0 [expr [$b yMin]/1000.0]; set y1 [expr [$b yMax]/1000.0]; set m [[$i getMaster] getName]
  if {[string match RM_* $m]} { puts "MACRO [$i getName] $x0 $y0 $x1 $y1 [$i getOrient]"; continue }
  foreach a {273.12 677.76 1082.40 1352.16} { if {$x1>$a && $x0<$a+236.8 && ($y0<68.14 || $y1>638.82)} { incr n; set k "[string range $m 0 26] y=$y0"; if {![info exists c($k)]} {set c($k) 0}; incr c($k); if {[llength $ex]<6} {lappend ex "[$i getName] $m $x0 $y0"} } } }
puts "cells inside macro bands: $n"; foreach k [lsort [array names c]] { puts "$c($k) $k" }; puts $ex
puts "rows: [llength [[ord::get_db_block] getRows]]"
foreach r [[ord::get_db_block] getRows] { set b [$r getBBox]; if {[$b xMin]<400000 && [$b xMax]>300000 && ([$b yMin]<72000 || [$b yMax]>636000)} { puts "row [$b xMin] [$b xMax] [$b yMin] [$b yMax]" } }
exit
