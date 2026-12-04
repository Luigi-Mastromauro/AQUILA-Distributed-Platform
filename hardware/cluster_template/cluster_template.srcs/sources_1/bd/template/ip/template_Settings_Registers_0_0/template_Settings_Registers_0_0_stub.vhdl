-- Copyright 1986-2018 Xilinx, Inc. All Rights Reserved.
-- --------------------------------------------------------------------------------
-- Tool Version: Vivado v.2018.3 (lin64) Build 2405991 Thu Dec  6 23:36:41 MST 2018
-- Date        : Tue May 14 18:33:38 2019
-- Host        : ascslab-fpga-cluster running 64-bit Ubuntu 18.04.2 LTS
-- Command     : write_vhdl -force -mode synth_stub -rename_top template_Settings_Registers_0_0 -prefix
--               template_Settings_Registers_0_0_ template_Settings_Registers_0_0_stub.vhdl
-- Design      : template_Settings_Registers_0_0
-- Purpose     : Stub declaration of top-level module interface
-- Device      : xc7z020clg484-1
-- --------------------------------------------------------------------------------
library IEEE;
use IEEE.STD_LOGIC_1164.ALL;

entity template_Settings_Registers_0_0 is
  Port ( 
    s00_axi_awaddr : in STD_LOGIC_VECTOR ( 5 downto 0 );
    s00_axi_awprot : in STD_LOGIC_VECTOR ( 2 downto 0 );
    s00_axi_awvalid : in STD_LOGIC;
    s00_axi_awready : out STD_LOGIC;
    s00_axi_wdata : in STD_LOGIC_VECTOR ( 31 downto 0 );
    s00_axi_wstrb : in STD_LOGIC_VECTOR ( 3 downto 0 );
    s00_axi_wvalid : in STD_LOGIC;
    s00_axi_wready : out STD_LOGIC;
    s00_axi_bresp : out STD_LOGIC_VECTOR ( 1 downto 0 );
    s00_axi_bvalid : out STD_LOGIC;
    s00_axi_bready : in STD_LOGIC;
    s00_axi_araddr : in STD_LOGIC_VECTOR ( 5 downto 0 );
    s00_axi_arprot : in STD_LOGIC_VECTOR ( 2 downto 0 );
    s00_axi_arvalid : in STD_LOGIC;
    s00_axi_arready : out STD_LOGIC;
    s00_axi_rdata : out STD_LOGIC_VECTOR ( 31 downto 0 );
    s00_axi_rresp : out STD_LOGIC_VECTOR ( 1 downto 0 );
    s00_axi_rvalid : out STD_LOGIC;
    s00_axi_rready : in STD_LOGIC;
    reg0_ps_wr : out STD_LOGIC_VECTOR ( 31 downto 0 );
    reg1_ps_wr : out STD_LOGIC_VECTOR ( 31 downto 0 );
    reg2_ps_wr : out STD_LOGIC_VECTOR ( 31 downto 0 );
    reg3_ps_wr : out STD_LOGIC_VECTOR ( 31 downto 0 );
    reg4_ps_wr : out STD_LOGIC_VECTOR ( 31 downto 0 );
    reg5_ps_wr : out STD_LOGIC_VECTOR ( 31 downto 0 );
    reg6_ps_wr : out STD_LOGIC_VECTOR ( 31 downto 0 );
    reg7_ps_wr : out STD_LOGIC_VECTOR ( 31 downto 0 );
    reg8_pl_wr : in STD_LOGIC_VECTOR ( 31 downto 0 );
    reg9_pl_wr : in STD_LOGIC_VECTOR ( 31 downto 0 );
    reg10_pl_wr : in STD_LOGIC_VECTOR ( 31 downto 0 );
    reg11_pl_wr : in STD_LOGIC_VECTOR ( 31 downto 0 );
    reg12_pl_wr : in STD_LOGIC_VECTOR ( 31 downto 0 );
    reg13_pl_wr : in STD_LOGIC_VECTOR ( 31 downto 0 );
    reg14_pl_wr : in STD_LOGIC_VECTOR ( 31 downto 0 );
    reg15_pl_wr : in STD_LOGIC_VECTOR ( 31 downto 0 );
    s00_axi_aclk : in STD_LOGIC;
    s00_axi_aresetn : in STD_LOGIC
  );

end template_Settings_Registers_0_0;

architecture stub of template_Settings_Registers_0_0 is
attribute syn_black_box : boolean;
attribute black_box_pad_pin : string;
attribute syn_black_box of stub : architecture is true;
attribute black_box_pad_pin of stub : architecture is "s00_axi_awaddr[5:0],s00_axi_awprot[2:0],s00_axi_awvalid,s00_axi_awready,s00_axi_wdata[31:0],s00_axi_wstrb[3:0],s00_axi_wvalid,s00_axi_wready,s00_axi_bresp[1:0],s00_axi_bvalid,s00_axi_bready,s00_axi_araddr[5:0],s00_axi_arprot[2:0],s00_axi_arvalid,s00_axi_arready,s00_axi_rdata[31:0],s00_axi_rresp[1:0],s00_axi_rvalid,s00_axi_rready,reg0_ps_wr[31:0],reg1_ps_wr[31:0],reg2_ps_wr[31:0],reg3_ps_wr[31:0],reg4_ps_wr[31:0],reg5_ps_wr[31:0],reg6_ps_wr[31:0],reg7_ps_wr[31:0],reg8_pl_wr[31:0],reg9_pl_wr[31:0],reg10_pl_wr[31:0],reg11_pl_wr[31:0],reg12_pl_wr[31:0],reg13_pl_wr[31:0],reg14_pl_wr[31:0],reg15_pl_wr[31:0],s00_axi_aclk,s00_axi_aresetn";
attribute X_CORE_INFO : string;
attribute X_CORE_INFO of stub : architecture is "Settings_Registers_v1_0,Vivado 2018.3";
begin
end;
