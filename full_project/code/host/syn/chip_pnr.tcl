# The whole chip in the proven floorplan (repo commit 0690178): place, clock tree, repair, slow-corner slack, planned routing overflow.
set T [expr {[info exists ::env(TOOLS)] ? $::env(TOOLS) : "/home/claude"}]; set P $T/pdk; set O $::env(D); set H $::env(H)
proc say {m} { puts "RESULT [clock format [clock seconds] -format %H:%M:%S] $m" }
read_liberty $P/sg13cmos5l_stdcell_slow_1p08V_125C.lib; read_liberty $P/sram_slow.lib
read_lef $P/sg13cmos5l_tech.lef; read_lef $P/sg13cmos5l_stdcell.lef; read_lef $T/repo/src/lef/RM_IHPSG13_1P_64x16_c2.lef
read_verilog $O/net.v; link_design tt_um_ptv32
initialize_floorplan -die_area "0 0 1724.16 710.64" -core_area "2.88 3.78 1721.28 706.86" -site CoreSite
foreach l {Metal1 Metal2 Metal3 Metal4} { make_tracks $l -x_offset 0.48 -x_pitch 0.48 -y_offset 0.42 -y_pitch 0.42 }
source $H/macros_v5.tcl; source $H/pins.tcl
cut_rows -halo_width_x 10 -halo_width_y 10
add_global_connection -net VPWR -pin_pattern {^VDD.*} -power; add_global_connection -net VGND -pin_pattern {^VSS.*} -ground; global_connect
set_voltage_domain -name CORE -power VPWR -ground VGND; define_pdn_grid -name g -starts_with POWER -voltage_domain CORE
add_pdn_stripe -grid g -layer Metal4 -width 2.1 -pitch 44.96 -offset 6.15 -spacing 3.52 -starts_with POWER; add_pdn_stripe -grid g -layer Metal1 -width 0.44 -followpins; add_pdn_connect -grid g -layers {Metal1 Metal4}
catch pdngen
create_clock -name clk -period 16.667 [get_ports clk]; set_clock_uncertainty 0.25 clk
set_input_delay 3.333 -clock clk [all_inputs]; set_output_delay 3.333 -clock clk [all_outputs]; set_load 0.02 [all_outputs]; set_max_fanout 10 [current_design]
set_wire_rc -signal -layer Metal3; set_wire_rc -clock -layer Metal4
foreach c {sg13cmos5l_lgcp_1 sg13cmos5l_dfrbp_2 sg13cmos5l_sighold sg13cmos5l_dlygate4sd1_1 sg13cmos5l_dlygate4sd2_1 sg13cmos5l_dlygate4sd3_1} { catch {set_dont_use $c} }
set_routing_layers -signal Metal2-Metal4 -clock Metal2-Metal4; set_macro_extension 0
global_placement -density 0.6 -timing_driven -pad_right 0 -pad_left 0 -init_wirelength_coef 0.25; say placed
estimate_parasitics -placement; repair_design -slew_margin 20 -cap_margin 20; detailed_placement; repair_clock_inverters
clock_tree_synthesis -buf_list {sg13cmos5l_buf_8 sg13cmos5l_buf_4 sg13cmos5l_buf_2} -root_buf sg13cmos5l_buf_16 -sink_clustering_enable
set_propagated_clock [all_clocks]; detailed_placement; estimate_parasitics -placement
say "before repair [sta::worst_slack_corner [sta::cmd_corner] max]"
repair_timing -setup -setup_margin 5 -max_buffer_percent 40; detailed_placement; estimate_parasitics -placement
say "after repair, placed: setup [sta::worst_slack_corner [sta::cmd_corner] max] hold [sta::worst_slack_corner [sta::cmd_corner] min]"
set a 0; set n 0; foreach i [[ord::get_db_block] getInsts] { set m [$i getMaster]; if {![$m isBlock]} { incr n; set a [expr $a+[$m getWidth]*1.0*[$m getHeight]/1e6] } }; say "placed area $a cells $n"
report_checks -path_delay max -unique_paths_to_endpoint -group_count 300 -format end > $O/ends.txt
report_checks -path_delay max -unique_paths_to_endpoint -group_count 40 -format full > $O/paths.txt
foreach p {u_host u_bus} { catch { report_checks -path_delay max -through [get_pins *$p*] -format end > $O/$p.txt } }
write_db $O/chip.odb
foreach x {273.12 677.76 1082.40 1352.16} { set r [expr $x+236.8]; foreach {y0 y1} {3.78 68.14 638.82 703.18} { odb::dbObstruction_create [ord::get_db_block] [[ord::get_db_tech] findLayer Metal4] [expr int($x*1000)] [expr int($y0*1000)] [expr int($r*1000)] [expr int($y1*1000)] } }
set_global_routing_layer_adjustment Metal2-Metal4 0.05
global_route -congestion_iterations 50 -allow_congestion -verbose; estimate_parasitics -global_routing
say "with global routes: setup [sta::worst_slack_corner [sta::cmd_corner] max] hold [sta::worst_slack_corner [sta::cmd_corner] min]"
report_checks -path_delay max -unique_paths_to_endpoint -group_count 40 -format full > $O/paths_gr.txt
exit
