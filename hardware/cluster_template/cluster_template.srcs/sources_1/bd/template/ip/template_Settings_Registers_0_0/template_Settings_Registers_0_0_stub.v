// Copyright 1986-2018 Xilinx, Inc. All Rights Reserved.
// --------------------------------------------------------------------------------
// Tool Version: Vivado v.2018.3 (lin64) Build 2405991 Thu Dec  6 23:36:41 MST 2018
// Date        : Tue May 14 18:33:37 2019
// Host        : ascslab-fpga-cluster running 64-bit Ubuntu 18.04.2 LTS
// Command     : write_verilog -force -mode synth_stub -rename_top template_Settings_Registers_0_0 -prefix
//               template_Settings_Registers_0_0_ template_Settings_Registers_0_0_stub.v
// Design      : template_Settings_Registers_0_0
// Purpose     : Stub declaration of top-level module interface
// Device      : xc7z020clg484-1
// --------------------------------------------------------------------------------

// This empty module with port declaration file causes synthesis tools to infer a black box for IP.
// The synthesis directives are for Synopsys Synplify support to prevent IO buffer insertion.
// Please paste the declaration into a Verilog source file or add the file as an additional source.
(* X_CORE_INFO = "Settings_Registers_v1_0,Vivado 2018.3" *)
module template_Settings_Registers_0_0(s00_axi_awaddr, s00_axi_awprot, 
  s00_axi_awvalid, s00_axi_awready, s00_axi_wdata, s00_axi_wstrb, s00_axi_wvalid, 
  s00_axi_wready, s00_axi_bresp, s00_axi_bvalid, s00_axi_bready, s00_axi_araddr, 
  s00_axi_arprot, s00_axi_arvalid, s00_axi_arready, s00_axi_rdata, s00_axi_rresp, 
  s00_axi_rvalid, s00_axi_rready, reg0_ps_wr, reg1_ps_wr, reg2_ps_wr, reg3_ps_wr, reg4_ps_wr, 
  reg5_ps_wr, reg6_ps_wr, reg7_ps_wr, reg8_pl_wr, reg9_pl_wr, reg10_pl_wr, reg11_pl_wr, 
  reg12_pl_wr, reg13_pl_wr, reg14_pl_wr, reg15_pl_wr, s00_axi_aclk, s00_axi_aresetn)
/* synthesis syn_black_box black_box_pad_pin="s00_axi_awaddr[5:0],s00_axi_awprot[2:0],s00_axi_awvalid,s00_axi_awready,s00_axi_wdata[31:0],s00_axi_wstrb[3:0],s00_axi_wvalid,s00_axi_wready,s00_axi_bresp[1:0],s00_axi_bvalid,s00_axi_bready,s00_axi_araddr[5:0],s00_axi_arprot[2:0],s00_axi_arvalid,s00_axi_arready,s00_axi_rdata[31:0],s00_axi_rresp[1:0],s00_axi_rvalid,s00_axi_rready,reg0_ps_wr[31:0],reg1_ps_wr[31:0],reg2_ps_wr[31:0],reg3_ps_wr[31:0],reg4_ps_wr[31:0],reg5_ps_wr[31:0],reg6_ps_wr[31:0],reg7_ps_wr[31:0],reg8_pl_wr[31:0],reg9_pl_wr[31:0],reg10_pl_wr[31:0],reg11_pl_wr[31:0],reg12_pl_wr[31:0],reg13_pl_wr[31:0],reg14_pl_wr[31:0],reg15_pl_wr[31:0],s00_axi_aclk,s00_axi_aresetn" */;
  input [5:0]s00_axi_awaddr;
  input [2:0]s00_axi_awprot;
  input s00_axi_awvalid;
  output s00_axi_awready;
  input [31:0]s00_axi_wdata;
  input [3:0]s00_axi_wstrb;
  input s00_axi_wvalid;
  output s00_axi_wready;
  output [1:0]s00_axi_bresp;
  output s00_axi_bvalid;
  input s00_axi_bready;
  input [5:0]s00_axi_araddr;
  input [2:0]s00_axi_arprot;
  input s00_axi_arvalid;
  output s00_axi_arready;
  output [31:0]s00_axi_rdata;
  output [1:0]s00_axi_rresp;
  output s00_axi_rvalid;
  input s00_axi_rready;
  output [31:0]reg0_ps_wr;
  output [31:0]reg1_ps_wr;
  output [31:0]reg2_ps_wr;
  output [31:0]reg3_ps_wr;
  output [31:0]reg4_ps_wr;
  output [31:0]reg5_ps_wr;
  output [31:0]reg6_ps_wr;
  output [31:0]reg7_ps_wr;
  input [31:0]reg8_pl_wr;
  input [31:0]reg9_pl_wr;
  input [31:0]reg10_pl_wr;
  input [31:0]reg11_pl_wr;
  input [31:0]reg12_pl_wr;
  input [31:0]reg13_pl_wr;
  input [31:0]reg14_pl_wr;
  input [31:0]reg15_pl_wr;
  input s00_axi_aclk;
  input s00_axi_aresetn;
endmodule
