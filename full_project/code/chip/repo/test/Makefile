# Tiny Tapeout test bench of PTV-32 (cocotb).   make            RTL
#                                                make GATES=yes  gate-level netlist (test/gate_level_netlist.v, copied in by the GDS action)
SIM ?= icarus
FST ?= -fst
TOPLEVEL_LANG ?= verilog
SRC_DIR = $(PWD)/../src
PROJECT_SOURCES = project.v ptv_core.v ptv_host.v ptv_hlink.v ptv_bus.v ptv_link.v ptv_mempair.v ptv_pads.v ptv_engine.v ptv_decode.v ptv_cond.v ptv_datapath.v ptv_add32.v ptv_tick.v ptv_txq.v ptv_rxq.v ptv_crc.v ptv_pins.v ptv_reg.v sram_bb.v

# IHP's own model of the SRAM macro, for RTL and netlist. SIM also skips its black box in src/sram_bb.v.
VERILOG_SOURCES += $(PWD)/sram_model/RM_IHPSG13_1P_64x16_c2.v $(PWD)/sram_model/RM_IHPSG13_1P_core_behavioral.v
COMPILE_ARGS += -DFUNCTIONAL -DSIM

ifneq ($(GATES),yes)
SIM_BUILD = sim_build/rtl
VERILOG_SOURCES += $(addprefix $(SRC_DIR)/,$(PROJECT_SOURCES))
else
SIM_BUILD = sim_build/gl
COMPILE_ARGS += -DGL_TEST
PDK ?= ihp-sg13cmos5l
PDK_CELL_PREFIX = $(patsubst ihp-%,%,$(PDK))
PDK_LIBS_REF = $(PDK_ROOT)/$(PDK)/libs.ref
VERILOG_SOURCES += $(PDK_LIBS_REF)/$(PDK_CELL_PREFIX)_io/verilog/$(PDK_CELL_PREFIX)_io.v
VERILOG_SOURCES += $(wildcard $(PDK_LIBS_REF)/$(PDK_CELL_PREFIX)_stdcell/verilog/$(PDK_CELL_PREFIX)_udp.v)
VERILOG_SOURCES += $(PDK_LIBS_REF)/$(PDK_CELL_PREFIX)_stdcell/verilog/$(PDK_CELL_PREFIX)_stdcell.v
VERILOG_SOURCES += $(PWD)/gate_level_netlist.v
endif

COMPILE_ARGS += -I$(SRC_DIR)
VERILOG_SOURCES += $(PWD)/tb.v
TOPLEVEL = tb
COCOTB_TEST_MODULES = test
include $(shell cocotb-config --makefiles)/Makefile.sim
