source $::env(SCRIPTS_DIR)/openroad/common/io.tcl
source $::env(SCRIPTS_DIR)/openroad/common/resizer.tcl
read_current_odb
set_propagated_clock [all_clocks]
source $::env(SCRIPTS_DIR)/openroad/common/set_rc.tcl
source $::env(SCRIPTS_DIR)/openroad/common/grt.tcl
# the real wire values, measured in the SPEF of version 1 (the technology LEF has half the capacitance)
foreach l {Metal2 Metal3 Metal4} { set_layer_rc -layer $l -resistance 0.00103 -capacitance 0.000194 }
estimate_parasitics -global_routing
puts "LAB-BEGIN"
puts "LAB setup"; report_worst_slack -max; report_tns -max
puts "LAB hold"; report_worst_slack -min; report_tns -min
puts "LAB slew"; report_check_types -max_slew -violators
puts "LAB cap"; report_check_types -max_capacitance -violators
puts "LAB-END"
write_views
