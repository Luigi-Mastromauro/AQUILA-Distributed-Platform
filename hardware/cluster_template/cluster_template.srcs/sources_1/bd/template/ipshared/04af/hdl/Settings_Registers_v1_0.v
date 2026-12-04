
`timescale 1 ns / 1 ps

	module Settings_Registers_v1_0 #
	(
		// Users to add parameters here

		// User parameters ends
		// Do not modify the parameters beyond this line


		// Parameters of Axi Slave Bus Interface S00_AXI
		parameter integer C_S00_AXI_DATA_WIDTH	= 32,
		parameter integer C_S00_AXI_ADDR_WIDTH	= 6
	)
	(
		// Users to add ports here

		// User ports ends
		// Do not modify the ports beyond this line


		// Ports of Axi Slave Bus Interface S00_AXI
		input wire  s00_axi_aclk,
		input wire  s00_axi_aresetn,
		input wire [C_S00_AXI_ADDR_WIDTH-1 : 0] s00_axi_awaddr,
		input wire [2 : 0] s00_axi_awprot,
		input wire  s00_axi_awvalid,
		output wire  s00_axi_awready,
		input wire [C_S00_AXI_DATA_WIDTH-1 : 0] s00_axi_wdata,
		input wire [(C_S00_AXI_DATA_WIDTH/8)-1 : 0] s00_axi_wstrb,
		input wire  s00_axi_wvalid,
		output wire  s00_axi_wready,
		output wire [1 : 0] s00_axi_bresp,
		output wire  s00_axi_bvalid,
		input wire  s00_axi_bready,
		input wire [C_S00_AXI_ADDR_WIDTH-1 : 0] s00_axi_araddr,
		input wire [2 : 0] s00_axi_arprot,
		input wire  s00_axi_arvalid,
		output wire  s00_axi_arready,
		output wire [C_S00_AXI_DATA_WIDTH-1 : 0] s00_axi_rdata,
		output wire [1 : 0] s00_axi_rresp,
		output wire  s00_axi_rvalid,
		input wire  s00_axi_rready,

		// Add ouptuts for software writable registers
		output [C_S00_AXI_DATA_WIDTH-1:0] reg0_ps_wr,
		output [C_S00_AXI_DATA_WIDTH-1:0] reg1_ps_wr,
		output [C_S00_AXI_DATA_WIDTH-1:0] reg2_ps_wr,
		output [C_S00_AXI_DATA_WIDTH-1:0] reg3_ps_wr,
		output [C_S00_AXI_DATA_WIDTH-1:0] reg4_ps_wr,
		output [C_S00_AXI_DATA_WIDTH-1:0] reg5_ps_wr,
		output [C_S00_AXI_DATA_WIDTH-1:0] reg6_ps_wr,
		output [C_S00_AXI_DATA_WIDTH-1:0] reg7_ps_wr,

		// Add Inputs for software read only registers
		input [C_S00_AXI_DATA_WIDTH-1:0] reg8_pl_wr,
		input [C_S00_AXI_DATA_WIDTH-1:0] reg9_pl_wr,
		input [C_S00_AXI_DATA_WIDTH-1:0] reg10_pl_wr,
		input [C_S00_AXI_DATA_WIDTH-1:0] reg11_pl_wr,
		input [C_S00_AXI_DATA_WIDTH-1:0] reg12_pl_wr,
		input [C_S00_AXI_DATA_WIDTH-1:0] reg13_pl_wr,
		input [C_S00_AXI_DATA_WIDTH-1:0] reg14_pl_wr,
		input [C_S00_AXI_DATA_WIDTH-1:0] reg15_pl_wr
	);
// Instantiation of Axi Bus Interface S00_AXI
	Settings_Registers_v1_0_S00_AXI # ( 
		.C_S_AXI_DATA_WIDTH(C_S00_AXI_DATA_WIDTH),
		.C_S_AXI_ADDR_WIDTH(C_S00_AXI_ADDR_WIDTH)
	) Settings_Registers_v1_0_S00_AXI_inst (
		.S_AXI_ACLK(s00_axi_aclk),
		.S_AXI_ARESETN(s00_axi_aresetn),
		.S_AXI_AWADDR(s00_axi_awaddr),
		.S_AXI_AWPROT(s00_axi_awprot),
		.S_AXI_AWVALID(s00_axi_awvalid),
		.S_AXI_AWREADY(s00_axi_awready),
		.S_AXI_WDATA(s00_axi_wdata),
		.S_AXI_WSTRB(s00_axi_wstrb),
		.S_AXI_WVALID(s00_axi_wvalid),
		.S_AXI_WREADY(s00_axi_wready),
		.S_AXI_BRESP(s00_axi_bresp),
		.S_AXI_BVALID(s00_axi_bvalid),
		.S_AXI_BREADY(s00_axi_bready),
		.S_AXI_ARADDR(s00_axi_araddr),
		.S_AXI_ARPROT(s00_axi_arprot),
		.S_AXI_ARVALID(s00_axi_arvalid),
		.S_AXI_ARREADY(s00_axi_arready),
		.S_AXI_RDATA(s00_axi_rdata),
		.S_AXI_RRESP(s00_axi_rresp),
		.S_AXI_RVALID(s00_axi_rvalid),
		.S_AXI_RREADY(s00_axi_rready),
		// Add ouptuts for software writable registers
		.reg0_ps_wr(reg0_ps_wr),
		.reg1_ps_wr(reg1_ps_wr),
		.reg2_ps_wr(reg2_ps_wr),
		.reg3_ps_wr(reg3_ps_wr),
		.reg4_ps_wr(reg4_ps_wr),
		.reg5_ps_wr(reg5_ps_wr),
		.reg6_ps_wr(reg6_ps_wr),
		.reg7_ps_wr(reg7_ps_wr),

		// Add Inputs for software read only registers
		.reg8_pl_wr(reg8_pl_wr),
		.reg9_pl_wr(reg9_pl_wr),
		.reg10_pl_wr(reg10_pl_wr),
		.reg11_pl_wr(reg11_pl_wr),
		.reg12_pl_wr(reg12_pl_wr),
		.reg13_pl_wr(reg13_pl_wr),
		.reg14_pl_wr(reg14_pl_wr),
		.reg15_pl_wr(reg15_pl_wr)
	);

	// Add user logic here

	// User logic ends

	endmodule
