`timescale 1 ns / 1 ps

module AXIS_to_native_fifo_v1_1 #(
	// Parameters of Axi Slave Bus Interface S00_AXIS
	parameter integer C_S00_AXIS_TDATA_WIDTH	= 32
) (
    output FIFO_READ_0_empty,
    output  [C_S00_AXIS_TDATA_WIDTH-1 : 0] FIFO_READ_0_rd_data,
    input FIFO_READ_0_rd_en,
    input fifo_rd_clk,
    output fifo_rd_valid,

	// Ports of Axi Slave Bus Interface S00_AXIS
	input wire  s00_axis_aclk,
	input wire  s00_axis_aresetn,
	output wire  s00_axis_tready,
	input wire [C_S00_AXIS_TDATA_WIDTH-1 : 0] s00_axis_tdata,
	input wire [(C_S00_AXIS_TDATA_WIDTH/8)-1 : 0] s00_axis_tstrb,
	input wire  s00_axis_tlast,
	input wire  s00_axis_tvalid
);

wire fifo_full;
wire fifo_wren;
wire [C_S00_AXIS_TDATA_WIDTH-1:0] fifo_write_data;

// Instantiation of Axi Bus Interface S00_AXIS
AXIS_to_native_fifo_v1_1_S00_AXIS # ( 
	.C_S_AXIS_TDATA_WIDTH(C_S00_AXIS_TDATA_WIDTH)
) AXIS_to_native_fifo_v1_0_S00_AXIS_inst (
    .fifo_full(fifo_full),
    .fifo_wren(fifo_wren),
    .fifo_write_data(fifo_write_data),
    .S_AXIS_ACLK(s00_axis_aclk),
    .S_AXIS_ARESETN(s00_axis_aresetn),
	.S_AXIS_TREADY(s00_axis_tready),
	.S_AXIS_TDATA(s00_axis_tdata),
	.S_AXIS_TSTRB(s00_axis_tstrb),
	.S_AXIS_TLAST(s00_axis_tlast),
	.S_AXIS_TVALID(s00_axis_tvalid)
);


/* FIFO without almost full flag */
native_fifo_wrapper fifo_wrapper(
    .FIFO_READ_0_empty(FIFO_READ_0_empty),
    .FIFO_READ_0_rd_data(FIFO_READ_0_rd_data),
    .FIFO_READ_0_rd_en(FIFO_READ_0_rd_en),
    .FIFO_WRITE_0_full(fifo_full),
    .FIFO_WRITE_0_wr_data(fifo_write_data),
    .FIFO_WRITE_0_wr_en(fifo_wren),
    .rd_clk_0(fifo_rd_clk),
    .rst_0(~s00_axis_aresetn),
    .wr_clk_0(s00_axis_aclk),
    .valid_0(fifo_rd_valid)
);

endmodule
