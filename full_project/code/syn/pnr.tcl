# One engine and its SRAM pair in a column of the proven floorplan: place, clock tree, repair, slow-corner slack.
set T [expr {[info exists ::env(TOOLS)] ? $::env(TOOLS) : "/home/claude"}]; set P $T/pdk; set O $::env(D)
read_liberty $P/sg13cmos5l_stdcell_slow_1p08V_125C.lib; read_liberty $P/sram_slow.lib
read_lef $P/sg13cmos5l_tech.lef; read_lef $P/sg13cmos5l_stdcell.lef; read_lef $T/repo/src/lef/RM_IHPSG13_1P_64x16_c2.lef
read_verilog $O/net.v; link_design engine_macro
initialize_floorplan -die_area "0 0 $::env(W) 710.64" -core_area "2.88 3.78 [expr $::env(W)-2.88] 706.86" -site CoreSite
foreach l {Metal1 Metal2 Metal3 Metal4} { make_tracks $l -x_offset 0.48 -x_pitch 0.48 -y_offset 0.42 -y_pitch 0.42 }
set b [ord::get_db_block]
foreach {n o y} {sram_lo MX 68.14 sram_hi R0 638.82} { place_cell -cell RM_IHPSG13_1P_64x16_c2 -inst_name $n -orient $o -origin "[expr 45.12] $y" -status FIRM }
cut_rows -halo_width_x 10 -halo_width_y 10
place_pins -hor_layers Metal3 -ver_layers Metal4 -random
create_clock -name clk -period 16.667 [get_ports clk]; set_clock_uncertainty 0.25 clk
set_input_delay 1.5 -clock clk [all_inputs]; set_output_delay 2.5 -clock clk [all_outputs]; set_load 0.02 [all_outputs]; set_max_fanout 10 [current_design]
set_wire_rc -signal -layer Metal3; set_wire_rc -clock -layer Metal4
foreach c {sg13cmos5l_lgcp_1 sg13cmos5l_dfrbp_2 sg13cmos5l_sighold sg13cmos5l_dlygate4sd1_1 sg13cmos5l_dlygate4sd2_1 sg13cmos5l_dlygate4sd3_1} { catch {set_dont_use $c} }
set_routing_layers -signal Metal2-Metal4 -clock Metal2-Metal4; set_macro_extension 0
global_placement -density $::env(DENS) -timing_driven -pad_right 0 -pad_left 0 -init_wirelength_coef 0.25
estimate_parasitics -placement; repair_design -slew_margin 20 -cap_margin 20
detailed_placement
repair_clock_inverters
clock_tree_synthesis -buf_list {sg13cmos5l_buf_8 sg13cmos5l_buf_4 sg13cmos5l_buf_2} -root_buf sg13cmos5l_buf_16 -sink_clustering_enable
set_propagated_clock [all_clocks]; detailed_placement; estimate_parasitics -placement
puts "RESULT before repair [sta::worst_slack_corner [sta::cmd_corner] max]"
repair_timing -setup -setup_margin 5 -max_buffer_percent 40
detailed_placement; estimate_parasitics -placement
puts "RESULT after repair [sta::worst_slack_corner [sta::cmd_corner] max] hold [sta::worst_slack_corner [sta::cmd_corner] min]"
set a 0; set n 0; foreach i [$b getInsts] { set m [$i getMaster]; if {![$m isBlock]} { incr n; set a [expr $a+[$m getWidth]*1.0*[$m getHeight]/1e6] } }
puts "RESULT placed area $a cells $n"
set hp 0; set hx 0; foreach t [$b getNets] { if {[$t getSigType] in {POWER GROUND}} continue; set r [$t getTermBBox]; set hx [expr $hx+[$r dx]/1000.0]; set hp [expr $hp+[$r dy]/1000.0] }
puts "RESULT wire x [expr int($hx)] um y [expr int($hp)] um"
report_checks -path_delay max -unique_paths_to_endpoint -group_count 60 -format end > $O/ends.txt
report_checks -path_delay max -unique_paths_to_endpoint -group_count 200 -fields {fanout} -format full > $O/paths.txt
if {![info exists ::stop_before_exit]} { exit }
