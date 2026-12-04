`timescale 1ns / 1ps

module fifo_loopback #(
  parameter DATA_WIDTH = 32
) (
  input clock,
  input reset,

  output fifo_rd_rq,
  input [DATA_WIDTH-1:0] fifo_rd_data,
  input fifo_empty,
  input fifo_rd_valid,

  output fifo_wr_rq,
  output [DATA_WIDTH-1:0] fifo_wr_data,
  input fifo_full,
  input fifo_wr_ack

);

reg [31:0] checksum;
reg outstanding_wr_rq;

assign fifo_rd_rq = ~fifo_empty & ~fifo_full;

assign fifo_wr_data = fifo_rd_data;
assign fifo_wr_rq   = fifo_rd_valid;


endmodule
