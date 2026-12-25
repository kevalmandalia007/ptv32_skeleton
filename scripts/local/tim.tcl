# env: N(name dir) DENS ADJ MACROS(tcl file) OBS HOLD
set P /home/claude/ext/pdkl; set O /home/claude/sweep/$::env(N)
proc tick {m} { puts "== [clock format [clock seconds] -format %H:%M:%S] $m" }
define_corners typ slow
foreach {c s} {typ typ_1p20V_25C slow slow_1p08V_125C} {
  read_liberty -corner $c $P/sg13cmos5l_stdcell_$s.lib
  read_liberty -corner $c $P/RM_IHPSG13_1P_64x16_c2_$s.lib }
read_lef $P/sg13cmos5l_tech.lef; read_lef $P/sg13cmos5l_stdcell.lef; read_lef $P/RM_IHPSG13_1P_64x16_c2.lef
read_verilog $O/syn/nl.v; link_design tt_um_ptv32_skeleton
initialize_floorplan -die_area {0 0 1724.16 710.64} -core_area {2.88 3.78 1721.28 706.86} -site CoreSite
foreach l {Metal1 Metal2 Metal3 Metal4} { make_tracks $l -x_offset 0.48 -x_pitch 0.48 -y_offset 0.42 -y_pitch 0.42 }
make_tracks TopMetal1 -x_offset 1.64 -x_pitch 2.28 -y_offset 1.64 -y_pitch 2.28
source $::env(MACROS)
source /home/claude/sweep/pins.tcl
cut_rows -halo_width_x 10 -halo_width_y 10
add_global_connection -net VPWR -pin_pattern {^VDD.*} -power
add_global_connection -net VGND -pin_pattern {^VSS.*} -ground
global_connect; set_voltage_domain -name CORE -power VPWR -ground VGND
define_pdn_grid -name g -starts_with POWER -voltage_domain CORE
add_pdn_stripe -grid g -layer Metal4 -width 2.1 -pitch 44.96 -offset 6.15 -spacing 3.52 -starts_with POWER
add_pdn_stripe -grid g -layer Metal1 -width 0.44 -followpins
add_pdn_connect -grid g -layers {Metal1 Metal4}
if {[catch pdngen e]} { puts "PDN: $e" }
create_clock -name clk -period 16.667 [get_ports clk]
set_clock_uncertainty 0.25 clk; set_input_delay 3.333 -clock clk [all_inputs]; set_output_delay 3.333 -clock clk [all_outputs]
set_load 0.006 [all_outputs]; set_max_fanout 10 [current_design]
foreach l {Metal1 Metal2 Metal3 Metal4} {}
set_wire_rc -signal -layer Metal3; set_wire_rc -clock -layer Metal4
foreach c {sg13cmos5l_lgcp_1 sg13cmos5l_dfrbp_2 sg13cmos5l_sighold sg13cmos5l_dlygate4sd1_1} { catch {set_dont_use $c} }
set_routing_layers -signal Metal2-Metal4 -clock Metal2-Metal4
set_global_routing_layer_adjustment Metal2-Metal4 $::env(ADJ)
set_macro_extension 0
tick gpl
global_placement -density $::env(DENS) {*}$::env(GPLARGS) -pad_right 0 -pad_left 0 -init_wirelength_coef 0.25
estimate_parasitics -placement
tick repair
repair_design -max_wire_length 0 -slew_margin 20 -cap_margin 20
tick dpl
set_placement_padding -global -right 0 -left 0
detailed_placement; catch {optimize_mirroring}
if {$::env(CTS)} { tick cts
  set_wire_rc -clock -layer Metal4
  repair_clock_inverters
  clock_tree_synthesis -buf_list {sg13cmos5l_buf_8 sg13cmos5l_buf_4 sg13cmos5l_buf_2} -root_buf sg13cmos5l_buf_16 -sink_clustering_enable
  set_propagated_clock [all_clocks]; detailed_placement; estimate_parasitics -placement
  tick hold
  repair_timing -hold -slack_margin 0.15 -max_buffer_percent 50
  detailed_placement }
tick setup
estimate_parasitics -placement
puts "BEFORE [sta::worst_slack_corner [sta::find_corner slow] max]"
write_db $O/$::env(TAG)_pre.odb
repair_timing -setup -setup_margin $::env(MARG) -max_buffer_percent 50
detailed_placement; estimate_parasitics -placement
puts "AFTER [sta::worst_slack_corner [sta::find_corner slow] max]"
write_db $O/$::env(TAG)_t.odb
report_checks -path_delay max -corner slow -unique_paths_to_endpoint -group_count 400 -format end > $O/$::env(TAG).ends
report_checks -path_delay max -corner slow -group_count 3 -fields {slew cap fanout net} -format full > $O/$::env(TAG).paths
tick done
exit
