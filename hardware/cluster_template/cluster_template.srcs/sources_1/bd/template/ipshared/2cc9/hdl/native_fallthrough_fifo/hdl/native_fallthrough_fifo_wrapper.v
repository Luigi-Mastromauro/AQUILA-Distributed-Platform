//Copyright 1986-2018 Xilinx, Inc. All Rights Reserved.
//--------------------------------------------------------------------------------
//Tool Version: Vivado v.2018.3 (lin64) Build 2405991 Thu Dec  6 23:36:41 MST 2018
//Date        : Sat May 11 15:41:22 2019
//Host        : ascslab-fpga-cluster running 64-bit Ubuntu 18.04.2 LTS
//Command     : generate_target native_fallthrough_fifo_wrapper.bd
//Design      : native_fallthrough_fifo_wrapper
//Purpose     : IP block netlist
//--------------------------------------------------------------------------------
`timescale 1 ps / 1 ps

module native_fallthrough_fifo_wrapper
   (FIFO_READ_0_empty,
    FIFO_READ_0_rd_data,
    FIFO_READ_0_rd_en,
    FIFO_WRITE_0_full,
    FIFO_WRITE_0_wr_data,
    FIFO_WRITE_0_wr_en,
    rd_clk_0,
    rst_0,
    valid_0,
    wr_ack_0,
    wr_clk_0);
  output FIFO_READ_0_empty;
  output [31:0]FIFO_READ_0_rd_data;
  input FIFO_READ_0_rd_en;
  output FIFO_WRITE_0_full;
  input [31:0]FIFO_WRITE_0_wr_data;
  input FIFO_WRITE_0_wr_en;
  input rd_clk_0;
  input rst_0;
  output valid_0;
  output wr_ack_0;
  input wr_clk_0;

  wire FIFO_READ_0_empty;
  wire [31:0]FIFO_READ_0_rd_data;
  wire FIFO_READ_0_rd_en;
  wire FIFO_WRITE_0_full;
  wire [31:0]FIFO_WRITE_0_wr_data;
  wire FIFO_WRITE_0_wr_en;
  wire rd_clk_0;
  wire rst_0;
  wire valid_0;
  wire wr_ack_0;
  wire wr_clk_0;

  native_fallthrough_fifo native_fallthrough_fifo_i
       (.FIFO_READ_0_empty(FIFO_READ_0_empty),
        .FIFO_READ_0_rd_data(FIFO_READ_0_rd_data),
        .FIFO_READ_0_rd_en(FIFO_READ_0_rd_en),
        .FIFO_WRITE_0_full(FIFO_WRITE_0_full),
        .FIFO_WRITE_0_wr_data(FIFO_WRITE_0_wr_data),
        .FIFO_WRITE_0_wr_en(FIFO_WRITE_0_wr_en),
        .rd_clk_0(rd_clk_0),
        .rst_0(rst_0),
        .valid_0(valid_0),
        .wr_ack_0(wr_ack_0),
        .wr_clk_0(wr_clk_0));
endmodule
